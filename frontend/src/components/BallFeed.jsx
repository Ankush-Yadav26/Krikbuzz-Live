import React from 'react';
import { Sparkles } from 'lucide-react';
import BallPill from './BallPill';
import { describeBallEvent } from '../utils/format';

export default function BallFeed({ balls = [], maxHeightClass = 'max-h-[600px]' }) {
  if (balls.length === 0) {
    return (
      <div className="card p-8 text-center">
        <p className="text-sm font-medium text-slate-300">Waiting for live deliveries</p>
        <p className="mt-1 text-xs text-slate-500">
          Balls arrive automatically every 3 seconds over native WebSocket.
        </p>
      </div>
    );
  }

  return (
    <div className={`card overflow-hidden`}>
      <div className="flex items-center justify-between border-b border-line px-4 py-3 sm:px-5">
        <h3 className="text-sm font-bold text-white">Ball-by-Ball Commentary</h3>
        <span className="text-xs text-slate-400">{balls.length} recent balls</span>
      </div>
      <div className={`divide-y divide-line overflow-y-auto ${maxHeightClass}`}>
        {balls.map((ball) => (
          <article key={ball.seq} className="flex gap-3.5 px-4 py-3.5 transition hover:bg-surface-elevated/35 sm:px-5">
            <div className="flex shrink-0 flex-col items-center gap-1.5 pt-0.5">
              <span className="font-mono text-xs font-semibold text-slate-400 tabular-nums">
                {ball.over_notation}
              </span>
              <BallPill ball={ball} size="sm" />
            </div>

            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold text-slate-200">
                  {ball.bowler} to {ball.batsman}
                </p>
                <span className="font-mono text-[10px] text-slate-500 tabular-nums">
                  #{ball.seq}
                </span>
              </div>

              <p
                className={`mt-1 text-sm font-medium ${
                  ball.is_wicket
                    ? 'text-red-300'
                    : ball.runs === 6
                    ? 'text-emerald-300'
                    : ball.runs === 4
                    ? 'text-sky-300'
                    : 'text-slate-100'
                }`}
              >
                {describeBallEvent(ball)}
              </p>

              {ball.commentary && (
                <div className="mt-1.5 flex items-start gap-1.5 rounded-lg border border-pitch/20 bg-pitch/5 px-2.5 py-1.5 text-xs leading-relaxed text-slate-200">
                  <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-pitch" />
                  <span>{ball.commentary}</span>
                </div>
              )}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

