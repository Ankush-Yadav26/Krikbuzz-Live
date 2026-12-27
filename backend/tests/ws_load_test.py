"""Multi-client WebSocket stress & latency test for Krikbuzz Live.

Usage:
    # Ensure backend is running on http://127.0.0.1:8000
    python tests/ws_load_test.py --clients 50 --wait-balls 3
"""
import argparse
import asyncio
import json
import time

import websockets


async def run_client(client_id: int, ws_url: str, expected_balls: int, results: list[dict]) -> None:
    received: list[tuple[int, float]] = []
    start = time.monotonic()
    try:
        async with websockets.connect(ws_url, open_timeout=10) as ws:
            while len(received) < expected_balls:
                raw = await asyncio.wait_for(ws.recv(), timeout=15)
                msg = json.loads(raw)
                if msg.get("type") == "ball":
                    received.append((int(msg["seq"]), time.monotonic()))
        results.append({"id": client_id, "ok": True, "received": received, "elapsed": time.monotonic() - start})
    except Exception as exc:
        results.append({"id": client_id, "ok": False, "error": str(exc), "received": received})


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="ws://127.0.0.1:8000/ws?matchId=demo&since=0")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--wait-balls", type=int, default=3)
    args = parser.parse_args()

    print(f"Connecting {args.clients} simultaneous WebSocket clients to {args.url}...")
    results: list[dict] = []
    await asyncio.gather(
        *(run_client(i, args.url, args.wait_balls, results) for i in range(args.clients))
    )

    ok_clients = [r for r in results if r["ok"]]
    failed_clients = [r for r in results if not r["ok"]]
    print(f"Connected & completed: {len(ok_clients)}/{args.clients}")
    if failed_clients:
        print(f"Failures ({len(failed_clients)}): {failed_clients[:3]}")

    # Compute delivery spread per sequence number across all clients
    by_seq: dict[int, list[float]] = {}
    for r in ok_clients:
        for seq, ts in r["received"]:
            by_seq.setdefault(seq, []).append(ts)

    for seq in sorted(by_seq.keys()):
        times = by_seq[seq]
        spread_ms = (max(times) - min(times)) * 1000
        status = "PASS (<1s)" if spread_ms < 1000 else "SLOW (>=1s)"
        print(f"  seq={seq}: {len(times)}/{len(ok_clients)} clients, spread={spread_ms:.1f}ms [{status}]")


if __name__ == "__main__":
    asyncio.run(main())

