import React from 'react';
import { Trophy } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function LeaderboardPanel({ entries = [] }) {
  const { user } = useAuth();

  return (
    <div className="card overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h3 className="flex items-center gap-2 text-sm font-bold text-white">
          <Trophy className="h-4 w-4 text-amber-400" />
          Live Leaderboard
        </h3>
        <span className="text-xs text-slate-400">{entries.length} fans</span>
      </div>

      {entries.length === 0 ? (
        <div className="p-8 text-center">
          <p className="text-sm font-medium text-slate-300">No predictions scored yet</p>
          <p className="mt-1 text-xs text-slate-500">
            Predict runs for upcoming overs to take #1 on the board.
          </p>
        </div>
      ) : (
        <div className="divide-y divide-line">
          {entries.map((entry) => {
            const isMe = user && entry.user_id === user.id;
            const rankBadge =
              entry.rank === 1
                ? 'bg-amber-400/20 text-amber-300 border-amber-400/40'
                : entry.rank === 2
                ? 'bg-slate-300/15 text-slate-200 border-slate-300/30'
                : entry.rank === 3
                ? 'bg-orange-400/15 text-orange-300 border-orange-400/30'
                : 'bg-surface-elevated text-slate-400 border-line';

            return (
              <div
                key={entry.user_id}
                className={`flex items-center justify-between px-4 py-3 ${
                  isMe ? 'bg-pitch/10' : 'hover:bg-surface-elevated/40'
                }`}
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span
                    className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-md border font-mono text-xs font-bold tabular-nums ${rankBadge}`}
                  >
                    {entry.rank}
                  </span>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-white">
                      {entry.name}
                      {isMe && (
                        <span className="ml-1.5 rounded bg-pitch/20 px-1.5 py-0.5 text-[10px] font-bold uppercase text-pitch-light">
                          You
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-slate-400">
                      {entry.scored_predictions}/{entry.total_predictions} scored · {entry.exact_hits}{' '}
                      exact
                    </div>
                  </div>
                </div>
                <div className="text-right font-mono tabular-nums">
                  <span className="text-base font-extrabold text-pitch-light">{entry.points}</span>
                  <span className="ml-1 text-[10px] uppercase text-slate-400">pts</span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

