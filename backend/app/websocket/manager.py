import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass(eq=False)
class ClientSubscription:
    websocket: WebSocket
    match_id: str
    replaying: bool = True
    last_ball_seq: int = 0
    pending_messages: list[dict[str, Any]] = field(default_factory=list)


class ConnectionManager:
    """Native FastAPI WebSocket manager with race-condition-free replay-to-live handoff.

    Scaling note:
    To scale horizontally across multiple FastAPI workers/instances, attach a Redis Pub/Sub
    publisher/subscriber inside `publish()` that fans out events to each worker's local
    `_connections` dictionary.
    """

    def __init__(self) -> None:
        self._connections: dict[str, set[ClientSubscription]] = {}
        self._lock = asyncio.Lock()

    async def register_for_replay(
        self,
        websocket: WebSocket,
        match_id: str,
        since: int,
    ) -> ClientSubscription:
        sub = ClientSubscription(
            websocket=websocket,
            match_id=match_id,
            replaying=True,
            last_ball_seq=max(0, since),
        )
        async with self._lock:
            self._connections.setdefault(match_id, set()).add(sub)
        return sub

    async def replay_and_go_live(
        self,
        sub: ClientSubscription,
        fetch_missed_balls: Callable[[], list[dict[str, Any]]],
    ) -> None:
        """Send all missed balls in ascending seq order, then drain buffered live messages
        without losing or duplicating any ball delivery.
        """
        missed = await asyncio.to_thread(fetch_missed_balls)
        for ball_data in missed:
            seq = int(ball_data["seq"])
            if seq > sub.last_ball_seq:
                await sub.websocket.send_text(
                    json.dumps({"type": "ball", "seq": seq, **ball_data})
                )
                sub.last_ball_seq = seq

        # Drain any live messages queued while replay was running.
        # Loop until queue is empty under lock, then flip replaying=False atomically.
        while True:
            async with self._lock:
                if not sub.pending_messages:
                    sub.replaying = False
                    return
                to_flush = sub.pending_messages[:]
                sub.pending_messages.clear()

            for msg in to_flush:
                if msg.get("type") == "ball":
                    seq = int(msg.get("seq", 0))
                    if seq <= sub.last_ball_seq:
                        continue
                    sub.last_ball_seq = seq
                await sub.websocket.send_text(json.dumps(msg))

    async def disconnect(self, sub: ClientSubscription) -> None:
        async with self._lock:
            subs = self._connections.get(sub.match_id)
            if subs:
                subs.discard(sub)
                if not subs:
                    self._connections.pop(sub.match_id, None)

    async def broadcast(self, match_id: str, message: dict[str, Any]) -> None:
        """Deliver JSON message concurrently to all live clients; buffer for replaying clients."""
        payload = json.dumps(message)
        live_targets: list[ClientSubscription] = []

        async with self._lock:
            subs = list(self._connections.get(match_id, ()))
            for sub in subs:
                if sub.replaying:
                    sub.pending_messages.append(message)
                else:
                    live_targets.append(sub)

        if not live_targets:
            return

        async def _send(target: ClientSubscription) -> ClientSubscription | None:
            try:
                await asyncio.wait_for(target.websocket.send_text(payload), timeout=2.0)
                if message.get("type") == "ball":
                    seq = int(message.get("seq", 0))
                    if seq > target.last_ball_seq:
                        target.last_ball_seq = seq
                return None
            except Exception as exc:
                logger.debug("WebSocket send failed for match=%s: %s", match_id, exc)
                return target

        results = await asyncio.gather(*(_send(t) for t in live_targets), return_exceptions=False)
        dead = [t for t in results if t is not None]
        if dead:
            async with self._lock:
                subs = self._connections.get(match_id)
                if subs:
                    for t in dead:
                        subs.discard(t)
                    if not subs:
                        self._connections.pop(match_id, None)

    async def get_client_counts(self) -> dict[str, int]:
        async with self._lock:
            return {mid: len(subs) for mid, subs in self._connections.items()}

    async def get_total_clients(self) -> int:
        async with self._lock:
            return sum(len(subs) for subs in self._connections.values())


ws_manager = ConnectionManager()
