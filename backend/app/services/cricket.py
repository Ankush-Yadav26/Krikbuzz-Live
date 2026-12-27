from collections import defaultdict
from typing import Any

from app.models.models import Ball, Match

BUCKET_ORDER = ["0-5", "6-10", "11+"]

TEAM_SQUADS: dict[str, dict[str, list[str]]] = {
    "India XI": {
        "batters": [
            "R. Sharma", "V. Kohli", "S. Gill", "S. Yadav", "H. Pandya",
            "K. Rahul", "R. Jadeja", "A. Patel", "J. Bumrah", "M. Shami", "K. Yadav",
        ],
        "bowlers": ["J. Bumrah", "M. Shami", "A. Patel", "K. Yadav", "H. Pandya", "R. Jadeja"],
    },
    "Australia XI": {
        "batters": [
            "D. Warner", "T. Head", "M. Marsh", "S. Smith", "G. Maxwell",
            "M. Stoinis", "J. Inglis", "P. Cummins", "M. Starc", "A. Zampa", "J. Hazlewood",
        ],
        "bowlers": ["P. Cummins", "M. Starc", "J. Hazlewood", "A. Zampa", "M. Stoinis", "G. Maxwell"],
    },
}


def get_team_squad(team_name: str, fallback_key: str) -> dict[str, list[str]]:
    if team_name in TEAM_SQUADS:
        return TEAM_SQUADS[team_name]
    prefix = "".join(ch for ch in team_name if ch.isalnum())[:3].upper() or fallback_key
    batters = [f"{prefix} Batter {i}" for i in range(1, 12)]
    bowlers = [f"{prefix} Bowler {i}" for i in range(1, 7)]
    return {"batters": batters, "bowlers": bowlers}


def format_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def ball_over_notation(over_number: int, ball_number: int) -> str:
    """Convert 1-indexed over_number and ball_number (1-6) to cricket notation e.g. '4.2'."""
    completed_overs = max(0, over_number - 1)
    return f"{completed_overs}.{ball_number}"


def display_innings_number(innings: int) -> int:
    return ((innings - 1) % 2) + 1


def classify_bucket(runs: int) -> str:
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


def score_prediction_bucket(predicted_bucket: str, actual_runs: int) -> tuple[int, str]:
    actual_bucket = classify_bucket(actual_runs)
    if predicted_bucket == actual_bucket:
        return 10, actual_bucket
    try:
        diff = abs(BUCKET_ORDER.index(predicted_bucket) - BUCKET_ORDER.index(actual_bucket))
    except ValueError:
        return 0, actual_bucket
    if diff == 1:
        return 3, actual_bucket
    return 0, actual_bucket


def compute_run_rate(runs: int, legal_balls: int) -> float:
    if legal_balls <= 0:
        return 0.0
    return round(runs / (legal_balls / 6.0), 2)


def ball_event_label(ball: Ball) -> str:
    if ball.is_wicket:
        return "W"
    if ball.extra_type == "wide":
        return f"{ball.extras}Wd" if ball.extras > 1 else "Wd"
    if ball.extra_type == "no_ball":
        return f"{ball.runs}Nb" if ball.runs > 0 else "Nb"
    if ball.extra_type == "bye":
        return f"{ball.extras}B"
    if ball.extra_type == "leg_bye":
        return f"{ball.extras}Lb"
    return str(ball.runs)


def serialize_ball(ball: Ball) -> dict[str, Any]:
    return {
        "id": ball.id,
        "match_id": ball.match_id,
        "seq": ball.seq,
        "innings": ball.innings,
        "display_innings": display_innings_number(ball.innings),
        "over_number": ball.over_number,
        "ball_number": ball.ball_number,
        "over_notation": ball_over_notation(ball.over_number, ball.ball_number),
        "batsman": ball.batsman,
        "bowler": ball.bowler,
        "runs": ball.runs,
        "extras": ball.extras,
        "extra_type": ball.extra_type,
        "is_wicket": ball.is_wicket,
        "dismissal_type": ball.dismissal_type,
        "dismissed_batsman": ball.dismissed_batsman,
        "is_legal_delivery": ball.is_legal_delivery,
        "total_runs": ball.total_runs,
        "commentary": ball.commentary,
        "commentary_status": ball.commentary_status,
        "event_label": ball_event_label(ball),
        "created_at": ball.created_at.isoformat() if ball.created_at else None,
    }


def compute_innings_stats(balls: list[Ball]) -> dict[str, Any]:
    """Derive exact cricket scoreboard & player statistics strictly from ball records."""
    total_runs = 0
    wickets = 0
    legal_balls = 0
    extras_total = 0
    extras_breakdown = {"wide": 0, "no_ball": 0, "bye": 0, "leg_bye": 0}

    batters: dict[str, dict[str, Any]] = {}
    batter_order: list[str] = []
    bowlers: dict[str, dict[str, Any]] = {}
    bowler_order: list[str] = []
    fall_of_wickets: list[dict[str, Any]] = []
    over_runs: dict[int, int] = defaultdict(int)
    over_legal: dict[int, int] = defaultdict(int)
    over_events: dict[int, list[str]] = defaultdict(list)

    def ensure_batter(name: str) -> dict[str, Any]:
        if name not in batters:
            batters[name] = {
                "name": name,
                "runs": 0,
                "balls": 0,
                "fours": 0,
                "sixes": 0,
                "strike_rate": 0.0,
                "is_out": False,
                "dismissal": "not out",
            }
            batter_order.append(name)
        return batters[name]

    def ensure_bowler(name: str) -> dict[str, Any]:
        if name not in bowlers:
            bowlers[name] = {
                "name": name,
                "legal_balls": 0,
                "overs": "0.0",
                "maidens": 0,
                "runs": 0,
                "wickets": 0,
                "economy": 0.0,
                "wides": 0,
                "no_balls": 0,
            }
            bowler_order.append(name)
        return bowlers[name]

    bowler_over_runs: dict[tuple[str, int], int] = defaultdict(int)
    bowler_over_legal: dict[tuple[str, int], int] = defaultdict(int)

    for b in balls:
        total_runs += b.total_runs
        extras_total += b.extras
        if b.extra_type in extras_breakdown:
            extras_breakdown[b.extra_type] += b.extras
        if b.is_legal_delivery:
            legal_balls += 1
            over_legal[b.over_number] += 1

        over_runs[b.over_number] += b.total_runs
        over_events[b.over_number].append(ball_event_label(b))

        bat = ensure_batter(b.batsman)
        if b.extra_type != "wide":
            bat["balls"] += 1
        bat["runs"] += b.runs
        if b.runs == 4:
            bat["fours"] += 1
        elif b.runs == 6:
            bat["sixes"] += 1

        bwl = ensure_bowler(b.bowler)
        # Byes and leg-byes are not debited to the bowler
        conceded = b.runs + (b.extras if b.extra_type in ("wide", "no_ball") else 0)
        bwl["runs"] += conceded
        if b.extra_type == "wide":
            bwl["wides"] += 1
        elif b.extra_type == "no_ball":
            bwl["no_balls"] += 1
        if b.is_legal_delivery:
            bwl["legal_balls"] += 1
            bowler_over_legal[(b.bowler, b.over_number)] += 1
        bowler_over_runs[(b.bowler, b.over_number)] += conceded

        if b.is_wicket:
            wickets += 1
            out_name = b.dismissed_batsman or b.batsman
            out_bat = ensure_batter(out_name)
            out_bat["is_out"] = True
            d_type = (b.dismissal_type or "out").replace("_", " ")
            if d_type == "run out":
                out_bat["dismissal"] = "run out"
            else:
                out_bat["dismissal"] = f"{d_type} b {b.bowler}"
                bwl["wickets"] += 1
            fall_of_wickets.append(
                {
                    "wicket": wickets,
                    "score": f"{total_runs}/{wickets}",
                    "batsman": out_name,
                    "over": ball_over_notation(b.over_number, b.ball_number),
                }
            )

    for (bname, ov), legal_cnt in bowler_over_legal.items():
        if legal_cnt == 6 and bowler_over_runs[(bname, ov)] == 0:
            bowlers[bname]["maidens"] += 1

    batting_list = []
    for name in batter_order:
        entry = batters[name]
        entry["strike_rate"] = round((entry["runs"] / entry["balls"]) * 100, 1) if entry["balls"] > 0 else 0.0
        batting_list.append(entry)

    bowling_list = []
    for name in bowler_order:
        entry = bowlers[name]
        entry["overs"] = format_overs(entry["legal_balls"])
        entry["economy"] = compute_run_rate(entry["runs"], entry["legal_balls"])
        bowling_list.append(entry)

    over_summaries = []
    for ov in sorted(over_runs.keys()):
        over_summaries.append(
            {
                "over": ov,
                "runs": over_runs[ov],
                "legal_balls": over_legal[ov],
                "complete": over_legal[ov] >= 6,
                "events": over_events[ov],
                "bucket": classify_bucket(over_runs[ov]),
            }
        )

    last_ball = balls[-1] if balls else None
    current_over = max(over_runs.keys()) if over_runs else 0
    if current_over == 0:
        next_open_over = 1
    elif over_legal[current_over] >= 6:
        next_open_over = current_over + 2  # +1 starts now, +2 safely before it begins
    else:
        next_open_over = current_over + 1

    return {
        "runs": total_runs,
        "wickets": wickets,
        "legal_balls": legal_balls,
        "overs": format_overs(legal_balls),
        "run_rate": compute_run_rate(total_runs, legal_balls),
        "extras": extras_total,
        "extras_breakdown": extras_breakdown,
        "batting": batting_list,
        "bowling": bowling_list,
        "fall_of_wickets": fall_of_wickets,
        "over_summaries": over_summaries,
        "recent_balls": [serialize_ball(b) for b in balls[-12:]],
        "last_seq": last_ball.seq if last_ball else 0,
        "current_over": current_over,
        "next_open_over": next_open_over,
    }


def build_score_summary(
    match: Match,
    innings_balls: list[Ball],
    last_match_seq: int,
) -> dict[str, Any]:
    stats = compute_innings_stats(innings_balls)
    total_balls = match.total_overs * 6
    balls_remaining = max(0, total_balls - stats["legal_balls"])
    runs_needed = None
    rrr = None
    if match.target is not None:
        runs_needed = max(0, match.target - stats["runs"])
        rrr = compute_run_rate(runs_needed, balls_remaining) if balls_remaining > 0 else None

    next_open = stats["next_open_over"]
    if next_open > match.total_overs:
        next_open = match.total_overs

    return {
        "match_id": match.id,
        "innings": match.current_innings,
        "display_innings": display_innings_number(match.current_innings),
        "batting_team": match.batting_team,
        "bowling_team": match.bowling_team,
        "runs": stats["runs"],
        "wickets": stats["wickets"],
        "legal_balls": stats["legal_balls"],
        "overs": stats["overs"],
        "run_rate": stats["run_rate"],
        "required_run_rate": rrr,
        "target": match.target,
        "runs_needed": runs_needed,
        "balls_remaining": balls_remaining if match.target is not None else None,
        "extras": stats["extras"],
        "last_seq": last_match_seq,
        "current_over": stats["current_over"],
        "next_open_over": next_open,
        "status": match.status,
        "result_text": match.result_text,
    }


def build_verified_match_facts(
    match: Match,
    all_cycle_balls: list[Ball],
) -> dict[str, Any]:
    """Build a strictly grounded factual snapshot from PostgreSQL for Ask the Match."""
    by_innings: dict[int, list[Ball]] = defaultdict(list)
    for b in all_cycle_balls:
        by_innings[b.innings].append(b)

    innings_facts = []
    all_batters: dict[str, dict[str, Any]] = {}
    all_bowlers: dict[str, dict[str, Any]] = {}
    total_match_wickets = 0
    total_match_runs = 0
    total_fours = 0
    total_sixes = 0

    for inn in sorted(by_innings.keys()):
        iballs = by_innings[inn]
        stats = compute_innings_stats(iballs)
        batting_team = match.batting_team if inn == match.current_innings else match.bowling_team
        bowling_team = match.bowling_team if inn == match.current_innings else match.batting_team
        total_match_wickets += stats["wickets"]
        total_match_runs += stats["runs"]
        for bt in stats["batting"]:
            total_fours += bt["fours"]
            total_sixes += bt["sixes"]
            key = f"{bt['name']} ({batting_team})"
            all_batters[key] = {**bt, "team": batting_team, "innings": inn}
        for bw in stats["bowling"]:
            key = f"{bw['name']} ({bowling_team})"
            all_bowlers[key] = {**bw, "team": bowling_team, "innings": inn}

        innings_facts.append(
            {
                "innings": inn,
                "display_innings": display_innings_number(inn),
                "batting_team": batting_team,
                "bowling_team": bowling_team,
                "runs": stats["runs"],
                "wickets": stats["wickets"],
                "overs": stats["overs"],
                "run_rate": stats["run_rate"],
                "extras": stats["extras"],
                "last_completed_over": next(
                    (o for o in reversed(stats["over_summaries"]) if o["complete"]), None
                ),
                "current_over_summary": stats["over_summaries"][-1] if stats["over_summaries"] else None,
                "batting": stats["batting"],
                "bowling": stats["bowling"],
                "fall_of_wickets": stats["fall_of_wickets"],
            }
        )

    top_scorer = max(all_batters.values(), key=lambda x: (x["runs"], -x["balls"]), default=None)
    top_bowler = max(all_bowlers.values(), key=lambda x: (x["wickets"], -x["runs"]), default=None)

    return {
        "match_id": match.id,
        "match_name": match.match_name,
        "teams": [match.team_a, match.team_b],
        "venue": match.venue,
        "status": match.status,
        "total_overs_per_innings": match.total_overs,
        "current_innings": match.current_innings,
        "display_innings": display_innings_number(match.current_innings),
        "batting_team": match.batting_team,
        "bowling_team": match.bowling_team,
        "target": match.target,
        "result_text": match.result_text,
        "total_deliveries_recorded": len(all_cycle_balls),
        "total_match_runs": total_match_runs,
        "total_match_wickets": total_match_wickets,
        "total_fours": total_fours,
        "total_sixes": total_sixes,
        "top_scorer": top_scorer,
        "top_bowler": top_bowler,
        "innings_details": innings_facts,
        "last_ball": serialize_ball(all_cycle_balls[-1]) if all_cycle_balls else None,
    }

