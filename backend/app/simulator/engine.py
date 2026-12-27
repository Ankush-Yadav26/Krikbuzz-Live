import asyncio
import logging
import random
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.commentary import generate_ball_commentary
from app.core.config import settings
from app.database.session import SessionLocal
from app.models.models import Ball, InningsSummary, Match
from app.services.cricket import (
    build_score_summary,
    compute_innings_stats,
    display_innings_number,
    get_team_squad,
    serialize_ball,
)
from app.services.prediction_service import get_leaderboard, score_predictions_for_over
from app.websocket.manager import ws_manager

logger = logging.getLogger(__name__)


@dataclass
class InningsRuntimeState:
    match_id: str
    innings: int
    striker: str
    non_striker: str
    next_batter_idx: int
    current_bowler: str
    last_bowler: str | None


class BallSimulatorEngine:
    """Asyncio-based cricket ball simulator with DB transactions and duplicate protection."""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}
        self._stop_events: dict[str, asyncio.Event] = {}
        self._lock = asyncio.Lock()
        self._bg_tasks: set[asyncio.Task] = set()
        self._state: dict[str, InningsRuntimeState] = {}

    def is_running(self, match_id: str) -> bool:
        task = self._tasks.get(match_id)
        return task is not None and not task.done()

    def status_snapshot(self, match_id: str) -> dict[str, Any]:
        return {
            "match_id": match_id,
            "running": self.is_running(match_id),
            "interval_seconds": settings.SIMULATOR_INTERVAL_SECONDS,
            "active_simulators": [mid for mid, t in self._tasks.items() if not t.done()],
        }

    def all_running_ids(self) -> list[str]:
        return [mid for mid, t in self._tasks.items() if not t.done()]

    async def start(self, match_id: str, interval_seconds: float | None = None) -> bool:
        """Start background simulator for match_id. Returns True if newly started, False if already running."""
        async with self._lock:
            existing = self._tasks.get(match_id)
            if existing is not None and not existing.done():
                return False

            stop_event = asyncio.Event()
            self._stop_events[match_id] = stop_event
            delay = interval_seconds if interval_seconds is not None else settings.SIMULATOR_INTERVAL_SECONDS
            task = asyncio.create_task(
                self._run_loop(match_id, delay, stop_event),
                name=f"ball-sim-{match_id}",
            )
            self._tasks[match_id] = task
            logger.info("Started ball simulator for match '%s' (interval=%.2fs).", match_id, delay)
            return True

    async def stop(self, match_id: str) -> bool:
        """Stop background simulator for match_id. Returns True if it was running."""
        async with self._lock:
            stop_event = self._stop_events.get(match_id)
            task = self._tasks.get(match_id)
            if task is None or task.done():
                self._tasks.pop(match_id, None)
                self._stop_events.pop(match_id, None)
                return False
            if stop_event is not None:
                stop_event.set()
            task.cancel()

        try:
            await task
        except asyncio.CancelledError:
            pass
        finally:
            async with self._lock:
                self._tasks.pop(match_id, None)
                self._stop_events.pop(match_id, None)
        logger.info("Stopped ball simulator for match '%s'.", match_id)
        return True

    async def stop_all(self) -> None:
        ids = list(self._tasks.keys())
        for mid in ids:
            await self.stop(mid)

        for t in list(self._bg_tasks):
            t.cancel()
        self._bg_tasks.clear()

    async def _run_loop(self, match_id: str, interval: float, stop_event: asyncio.Event) -> None:
        try:
            while not stop_event.is_set():
                try:
                    await self.generate_next_ball(match_id)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.exception("Error generating ball for match '%s': %s", match_id, exc)

                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=max(0.2, interval))
                except asyncio.TimeoutError:
                    continue
        except asyncio.CancelledError:
            logger.debug("Simulator loop cancelled for match '%s'.", match_id)
            raise

    def _choose_delivery_outcome(self, wickets_so_far: int) -> dict[str, Any]:
        """Generate realistic T20 cricket ball outcome covering all event types."""
        roll = random.random()
        if roll < 0.27:
            return {"runs": 0, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.57:
            return {"runs": 1, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.67:
            return {"runs": 2, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.70:
            return {"runs": 3, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.82:
            return {"runs": 4, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.88:
            return {"runs": 6, "extras": 0, "extra_type": None, "is_wicket": False, "dismissal_type": None, "is_legal": True}
        if roll < 0.93 and wickets_so_far < 10:
            d_type = random.choice(["bowled", "caught", "lbw", "run_out", "stumped"])
            return {"runs": 0, "extras": 0, "extra_type": None, "is_wicket": True, "dismissal_type": d_type, "is_legal": True}
        if roll < 0.955:
            extra_runs = random.choices([1, 2, 5], weights=[85, 10, 5])[0]
            return {"runs": 0, "extras": extra_runs, "extra_type": "wide", "is_wicket": False, "dismissal_type": None, "is_legal": False}
        if roll < 0.975:
            bat_runs = random.choices([0, 1, 4, 6], weights=[40, 35, 20, 5])[0]
            return {"runs": bat_runs, "extras": 1, "extra_type": "no_ball", "is_wicket": False, "dismissal_type": None, "is_legal": False}
        if roll < 0.988:
            extra_runs = random.choices([1, 2, 4], weights=[65, 20, 15])[0]
            return {"runs": 0, "extras": extra_runs, "extra_type": "bye", "is_wicket": False, "dismissal_type": None, "is_legal": True}
        extra_runs = random.choices([1, 2, 4], weights=[70, 20, 10])[0]
        return {"runs": 0, "extras": extra_runs, "extra_type": "leg_bye", "is_wicket": False, "dismissal_type": None, "is_legal": True}

    def _hydrate_state(
        self,
        match: Match,
        innings_balls: list[Ball],
        bat_squad: list[str],
        bowl_squad: list[str],
    ) -> InningsRuntimeState:
        cached = self._state.get(match.id)
        if cached and cached.innings == match.current_innings:
            return cached

        # Reconstruct cleanly from persisted balls after backend restart
        if not innings_balls:
            state = InningsRuntimeState(
                match_id=match.id,
                innings=match.current_innings,
                striker=bat_squad[0],
                non_striker=bat_squad[1],
                next_batter_idx=2,
                current_bowler=bowl_squad[0],
                last_bowler=None,
            )
            self._state[match.id] = state
            return state

        stats = compute_innings_stats(innings_balls)
        seen_batters = [b["name"] for b in stats["batting"]]
        not_out = [b["name"] for b in stats["batting"] if not b["is_out"]]
        next_idx = len(seen_batters)

        striker = not_out[-1] if not_out else bat_squad[0]
        non_striker = not_out[-2] if len(not_out) >= 2 else (
            bat_squad[next_idx] if next_idx < len(bat_squad) else bat_squad[1]
        )
        if len(not_out) < 2 and next_idx < len(bat_squad) and non_striker == bat_squad[next_idx]:
            next_idx += 1

        last_ball = innings_balls[-1]
        over_legal = sum(
            1 for b in innings_balls if b.over_number == last_ball.over_number and b.is_legal_delivery
        )
        if over_legal >= 6:
            last_bowler = last_ball.bowler
            candidates = [bw for bw in bowl_squad if bw != last_bowler]
            current_bowler = candidates[(last_ball.over_number) % len(candidates)]
        else:
            last_bowler = None
            current_bowler = last_ball.bowler

        state = InningsRuntimeState(
            match_id=match.id,
            innings=match.current_innings,
            striker=striker,
            non_striker=non_striker,
            next_batter_idx=min(next_idx, len(bat_squad)),
            current_bowler=current_bowler,
            last_bowler=last_bowler,
        )
        self._state[match.id] = state
        return state

    def _step_ball_sync(self, match_id: str) -> dict[str, Any] | None:
        db: Session = SessionLocal()
        try:
            query = db.query(Match).filter(Match.id == match_id)
            if db.bind and db.bind.dialect.name != "sqlite":
                query = query.with_for_update()
            match = query.first()
            if match is None:
                return None

            bat_squad_data = get_team_squad(match.batting_team, "A")
            bowl_squad_data = get_team_squad(match.bowling_team, "B")
            batters = bat_squad_data["batters"]
            bowlers = bowl_squad_data["bowlers"]

            innings_balls = (
                db.query(Ball)
                .filter(Ball.match_id == match.id, Ball.innings == match.current_innings)
                .order_by(Ball.seq.asc())
                .all()
            )
            state = self._hydrate_state(match, innings_balls, batters, bowlers)

            legal_balls_so_far = sum(1 for b in innings_balls if b.is_legal_delivery)
            wickets_so_far = sum(1 for b in innings_balls if b.is_wicket)
            runs_so_far = sum(b.total_runs for b in innings_balls)

            over_number = (legal_balls_so_far // 6) + 1
            ball_in_over_legal = legal_balls_so_far % 6
            ball_number = ball_in_over_legal + 1  # 1..6 (extras re-bowled at same ball_number)

            outcome = self._choose_delivery_outcome(wickets_so_far)
            total_runs = outcome["runs"] + outcome["extras"]

            next_seq = int(
                db.query(func.coalesce(func.max(Ball.seq), 0))
                .filter(Ball.match_id == match.id)
                .scalar()
                or 0
            ) + 1

            dismissed_batsman = state.striker if outcome["is_wicket"] else None

            ball = Ball(
                match_id=match.id,
                seq=next_seq,
                innings=match.current_innings,
                over_number=over_number,
                ball_number=ball_number,
                batsman=state.striker,
                bowler=state.current_bowler,
                runs=outcome["runs"],
                extras=outcome["extras"],
                extra_type=outcome["extra_type"],
                is_wicket=outcome["is_wicket"],
                dismissal_type=outcome["dismissal_type"],
                dismissed_batsman=dismissed_batsman,
                is_legal_delivery=outcome["is_legal"],
                total_runs=total_runs,
                commentary=None,
                commentary_status="pending",
            )
            db.add(ball)
            db.flush()

            # Rotate strike / replace batter / rotate bowler
            if outcome["is_wicket"]:
                if state.next_batter_idx < len(batters):
                    state.striker = batters[state.next_batter_idx]
                    state.next_batter_idx += 1
            else:
                runs_for_strike = outcome["runs"] if outcome["extra_type"] not in ("bye", "leg_bye") else outcome["extras"]
                if runs_for_strike % 2 == 1:
                    state.striker, state.non_striker = state.non_striker, state.striker

            new_legal = legal_balls_so_far + (1 if outcome["is_legal"] else 0)
            new_wickets = wickets_so_far + (1 if outcome["is_wicket"] else 0)
            new_runs = runs_so_far + total_runs
            over_completed = outcome["is_legal"] and (new_legal % 6 == 0)

            if over_completed:
                state.striker, state.non_striker = state.non_striker, state.striker
                state.last_bowler = state.current_bowler
                next_bowlers = [bw for bw in bowlers if bw != state.last_bowler]
                state.current_bowler = next_bowlers[over_number % len(next_bowlers)]

            # Update InningsSummary
            summary = (
                db.query(InningsSummary)
                .filter(
                    InningsSummary.match_id == match.id,
                    InningsSummary.innings == match.current_innings,
                )
                .first()
            )
            if summary is None:
                summary = InningsSummary(
                    match_id=match.id,
                    innings=match.current_innings,
                    batting_team=match.batting_team,
                    bowling_team=match.bowling_team,
                    runs=0,
                    wickets=0,
                    legal_balls=0,
                    extras=0,
                    status="live",
                )
                db.add(summary)
                db.flush()

            summary.runs = new_runs
            summary.wickets = new_wickets
            summary.legal_balls = new_legal
            summary.extras = int(summary.extras or 0) + outcome["extras"]

            # Check innings completion
            max_legal_balls = match.total_overs * 6
            is_second_innings = display_innings_number(match.current_innings) == 2
            chased = is_second_innings and match.target is not None and new_runs >= match.target
            innings_over = new_wickets >= 10 or new_legal >= max_legal_balls or chased

            scored_over_number: int | None = over_number if (over_completed or innings_over) else None
            scored_innings_number: int = match.current_innings
            match_transition_event: dict[str, Any] | None = None

            updated_balls = innings_balls + [ball]
            score_snapshot = build_score_summary(match, updated_balls, next_seq)

            if innings_over:
                summary.status = "completed"
                if not is_second_innings:
                    # Transition to 2nd innings
                    target = new_runs + 1
                    next_innings = match.current_innings + 1
                    old_batting, old_bowling = match.batting_team, match.bowling_team
                    match.current_innings = next_innings
                    match.batting_team = old_bowling
                    match.bowling_team = old_batting
                    match.target = target
                    match.result_text = f"{old_bowling} need {target} runs to win"
                    match.status = "live"

                    db.add(
                        InningsSummary(
                            match_id=match.id,
                            innings=next_innings,
                            batting_team=match.batting_team,
                            bowling_team=match.bowling_team,
                            runs=0,
                            wickets=0,
                            legal_balls=0,
                            extras=0,
                            status="live",
                        )
                    )
                    self._state.pop(match.id, None)
                    match_transition_event = {
                        "type": "innings_change",
                        "innings": next_innings,
                        "display_innings": 2,
                        "target": target,
                        "message": f"Innings break! {old_bowling} need {target} runs to win.",
                    }
                else:
                    # End of 2nd innings — calculate result and loop demo forever
                    if match.target is not None and new_runs >= match.target:
                        wkts_left = max(1, 10 - new_wickets)
                        result_msg = f"{match.batting_team} won by {wkts_left} wickets"
                    elif match.target is not None and new_runs == match.target - 1:
                        result_msg = "Match tied!"
                    else:
                        margin = max(1, (match.target or (new_runs + 1)) - 1 - new_runs)
                        result_msg = f"{match.bowling_team} won by {margin} runs"

                    match.result_text = result_msg
                    # Loop seamlessly into a new game cycle while keeping strictly increasing seq & innings
                    if match.id == settings.DEMO_MATCH_ID:
                        next_innings = match.current_innings + 1
                        match.current_innings = next_innings
                        match.cycle_start_innings = next_innings
                        match.batting_team = match.team_a
                        match.bowling_team = match.team_b
                        match.target = None
                        match.status = "live"
                        db.add(
                            InningsSummary(
                                match_id=match.id,
                                innings=next_innings,
                                batting_team=match.batting_team,
                                bowling_team=match.bowling_team,
                                runs=0,
                                wickets=0,
                                legal_balls=0,
                                extras=0,
                                status="live",
                            )
                        )
                        self._state.pop(match.id, None)
                        match_transition_event = {
                            "type": "match_loop",
                            "result_text": result_msg,
                            "innings": next_innings,
                            "display_innings": 1,
                            "message": f"{result_msg}. Starting a fresh live demo match!",
                        }
                    else:
                        match.status = "completed"
                        match_transition_event = {
                            "type": "match_completed",
                            "result_text": result_msg,
                            "message": result_msg,
                        }

            db.commit()
            db.refresh(ball)

            scored_count = 0
            leaderboard_data = None
            if scored_over_number is not None:
                scored_count = score_predictions_for_over(
                    db, match.id, scored_innings_number, scored_over_number
                )
                if scored_count > 0:
                    leaderboard_data = get_leaderboard(db, match.id)

            return {
                "ball_id": ball.id,
                "ball_payload": serialize_ball(ball),
                "score": score_snapshot,
                "leaderboard": leaderboard_data,
                "transition": match_transition_event,
                "match_completed": match.status == "completed",
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    async def generate_next_ball(self, match_id: str) -> dict[str, Any] | None:
        result = await asyncio.to_thread(self._step_ball_sync, match_id)
        if not result:
            return None

        ball_payload = result["ball_payload"]
        ws_msg = {
            "type": "ball",
            "seq": ball_payload["seq"],
            **ball_payload,
            "score": result["score"],
        }
        # Critical: broadcast immediately BEFORE calling Groq AI commentary
        await ws_manager.broadcast(match_id, ws_msg)

        if result["leaderboard"] is not None:
            await ws_manager.broadcast(
                match_id,
                {
                    "type": "leaderboard",
                    "match_id": match_id,
                    "leaderboard": result["leaderboard"],
                },
            )

        if result["transition"] is not None:
            await ws_manager.broadcast(match_id, result["transition"])

        # Fire-and-forget async Groq AI commentary (never blocks ball delivery)
        task = asyncio.create_task(
            generate_ball_commentary(result["ball_id"]),
            name=f"commentary-{result['ball_id']}",
        )
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

        return ball_payload


simulator_engine = BallSimulatorEngine()

