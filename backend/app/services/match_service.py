from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import Ball, InningsSummary, Match
from app.services.cricket import (
    build_score_summary,
    compute_innings_stats,
    display_innings_number,
    serialize_ball,
)


def get_last_seq(db: Session, match_id: str) -> int:
    val = db.query(func.max(Ball.seq)).filter(Ball.match_id == match_id).scalar()
    return int(val or 0)


def get_balls_since(db: Session, match_id: str, since: int = 0) -> list[Ball]:
    return (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .all()
    )


def get_innings_balls(db: Session, match_id: str, innings: int) -> list[Ball]:
    return (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.innings == innings)
        .order_by(Ball.seq.asc())
        .all()
    )


def get_cycle_balls(db: Session, match: Match) -> list[Ball]:
    return (
        db.query(Ball)
        .filter(Ball.match_id == match.id, Ball.innings >= match.cycle_start_innings)
        .order_by(Ball.seq.asc())
        .all()
    )


def serialize_match(db: Session, match: Match, simulator_running: bool = False) -> dict:
    innings_balls = get_innings_balls(db, match.id, match.current_innings)
    last_seq = get_last_seq(db, match.id)
    summary = build_score_summary(match, innings_balls, last_seq)
    return {
        "id": match.id,
        "match_name": match.match_name,
        "team_a": match.team_a,
        "team_b": match.team_b,
        "total_overs": match.total_overs,
        "status": match.status,
        "current_innings": match.current_innings,
        "display_innings": display_innings_number(match.current_innings),
        "cycle_start_innings": match.cycle_start_innings,
        "batting_team": match.batting_team,
        "bowling_team": match.bowling_team,
        "target": match.target,
        "result_text": match.result_text,
        "venue": match.venue,
        "created_at": match.created_at,
        "updated_at": match.updated_at,
        "score": summary,
        "simulator_running": simulator_running,
    }


def build_full_scorecard(db: Session, match: Match, simulator_running: bool = False) -> dict:
    cycle_balls = get_cycle_balls(db, match)
    by_innings: dict[int, list[Ball]] = {}
    for b in cycle_balls:
        by_innings.setdefault(b.innings, []).append(b)

    current_balls = by_innings.get(match.current_innings, [])
    last_seq = get_last_seq(db, match.id)
    score_summary = build_score_summary(match, current_balls, last_seq)
    current_stats = compute_innings_stats(current_balls)

    summaries = (
        db.query(InningsSummary)
        .filter(
            InningsSummary.match_id == match.id,
            InningsSummary.innings >= match.cycle_start_innings,
        )
        .order_by(InningsSummary.innings.asc())
        .all()
    )

    innings_cards = []
    for inn_num in sorted(set(list(by_innings.keys()) + [match.current_innings])):
        iballs = by_innings.get(inn_num, [])
        istats = compute_innings_stats(iballs)
        sum_row = next((s for s in summaries if s.innings == inn_num), None)
        bat_team = sum_row.batting_team if sum_row else (
            match.batting_team if inn_num == match.current_innings else match.bowling_team
        )
        bowl_team = sum_row.bowling_team if sum_row else (
            match.bowling_team if inn_num == match.current_innings else match.batting_team
        )
        innings_cards.append(
            {
                "innings": inn_num,
                "display_innings": display_innings_number(inn_num),
                "batting_team": bat_team,
                "bowling_team": bowl_team,
                "status": sum_row.status if sum_row else ("live" if inn_num == match.current_innings else "completed"),
                **istats,
            }
        )

    # Current crease pair: last 2 non-out batters or current striker
    active_batters = [b for b in current_stats["batting"] if not b["is_out"]][-2:]
    current_bowler = current_stats["bowling"][-1] if current_stats["bowling"] else None
    if current_balls:
        last_b = current_balls[-1]
        current_bowler = next(
            (bw for bw in current_stats["bowling"] if bw["name"] == last_b.bowler),
            current_bowler,
        )

    return {
        "match": serialize_match(db, match, simulator_running=simulator_running),
        "score": score_summary,
        "current_batters": active_batters,
        "current_bowler": current_bowler,
        "innings_cards": innings_cards,
        "recent_balls": [serialize_ball(b) for b in cycle_balls[-18:]],
        "ball_feed": [serialize_ball(b) for b in reversed(cycle_balls[-60:])],
    }

