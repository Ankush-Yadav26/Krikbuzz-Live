import React from 'react';
import { MapPin, RefreshCw, Wifi, WifiOff } from 'lucide-react';
import BallPill from './BallPill';
import LiveBadge from './LiveBadge';
import TeamBadge from './TeamBadge';

export default function ScoreboardHeader({
  scorecard,
  wsStatus,
  bannerNotice,
  onRefresh,
}) {
  const match = scorecard?.match;
  const score = scorecard?.score;
  const currentBatters = scorecard?.current_batters || [];
  const currentBowler = scorecard?.current_bowler;
  const recentBalls = scorecard?.recent_balls || [];

  if (!match || !score) return null;

  const wsBadge = {
    live: { label: 'Live WS', cls: 'text-emerald-300 border-emerald-500/30 bg-emerald-500/10', Icon: Wifi },
    connecting: { label: 'Connecting', cls: 'text-amber-300 border-amber-500/30 bg-amber-500/10', Icon: Wifi },
    reconnecting: { label: 'Reconnecting', cls: 'text-amber-300 border-amber-500/30 bg-amber-500/10', Icon: WifiOff },
  }[wsStatus] || { label: 'Offline', cls: 'text-red-300 border-red-500/30 bg-red-500/10', Icon: WifiOff };

  const WsIcon = wsBadge.Icon;

  return (
    <section className="card overflow-hidden">
      {/* Top metadata strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-surface-elevated/60 px-4 py-2.5 sm:px-6">
        <div className="flex flex-wrap items-center gap-2.5 text-xs text-slate-300">
          {match.status === 'live' ? (
            <LiveBadge label="LIVE" />
          ) : (
            <span className="rounded-full border border-slate-600 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-slate-300">
              {match.status}
            </span>
          )}
          <span className="font-medium text-slate-100">{match.match_name}</span>
          <span className="hidden items-center gap-1 text-slate-400 sm:inline-flex">
            <MapPin className="h-3.5 w-3.5" />
            {match.venue}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${wsBadge.cls}`}
            aria-label={`WebSocket status: ${wsBadge.label}`}
          >
            <WsIcon className="h-3 w-3" />
            {wsBadge.label}
          </span>
          {onRefresh && (
            <button
              type="button"
              onClick={onRefresh}
              className="rounded-lg border border-line bg-surface p-1.5 text-slate-300 transition hover:bg-surface-hover hover:text-white"
              title="Refresh scorecard"
              aria-label="Refresh scorecard"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {bannerNotice && (
        <div className="border-b border-pitch/30 bg-pitch/15 px-4 py-2 text-center text-xs font-semibold text-pitch-light sm:px-6">
          {bannerNotice}
        </div>
      )}

      {/* Main score area */}
      <div className="grid gap-6 p-4 sm:p-6 lg:grid-cols-12 lg:items-center">
        <div className="lg:col-span-7">
          <div className="flex items-center gap-4">
            <TeamBadge name={score.batting_team} size="lg" />
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="truncate text-lg font-bold text-white sm:text-xl">
                  {score.batting_team}
                </h1>
                <span className="rounded bg-surface-elevated px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-pitch-light">
                  Innings {score.display_innings}
                </span>
              </div>
              <p className="text-xs text-slate-400">
                vs <span className="font-medium text-slate-200">{score.bowling_team}</span>
                {' · '}
                {match.total_overs} Overs
              </p>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-baseline gap-x-5 gap-y-2">
            <div
              className="font-mono text-4xl font-extrabold tracking-tight text-white tabular-nums sm:text-5xl"
              data-testid="live-score"
            >
              {score.runs}/{score.wickets}
            </div>
            <div className="font-mono text-lg font-semibold text-slate-300 tabular-nums sm:text-xl">
              ({score.overs} ov)
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs sm:text-sm">
              <span className="rounded-md border border-line bg-surface-elevated px-2.5 py-1 font-mono text-slate-200 tabular-nums">
                CRR <strong className="text-white">{Number(score.run_rate || 0).toFixed(2)}</strong>
              </span>
              {score.target != null && (
                <span className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 font-mono text-amber-200 tabular-nums">
                  Target <strong>{score.target}</strong>
                </span>
              )}
              {score.required_run_rate != null && (
                <span className="rounded-md border border-sky-500/30 bg-sky-500/10 px-2.5 py-1 font-mono text-sky-200 tabular-nums">
                  RRR <strong>{Number(score.required_run_rate).toFixed(2)}</strong>
                </span>
              )}
            </div>
          </div>

          {score.result_text && (
            <p className="mt-3 text-sm font-medium text-pitch-light">{score.result_text}</p>
          )}
        </div>

        {/* Active crease snapshot */}
        <div className="grid gap-3 sm:grid-cols-2 lg:col-span-5 lg:grid-cols-1">
          <div className="rounded-lg border border-line bg-canvas/50 p-3">
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              At the Crease
            </div>
            {currentBatters.length === 0 ? (
              <p className="text-xs text-slate-500">Waiting for first delivery...</p>
            ) : (
              <div className="space-y-1.5">
                {currentBatters.map((b, i) => (
                  <div key={b.name} className="flex items-center justify-between text-sm">
                    <span className="truncate font-medium text-slate-100">
                      {b.name}
                      {i === currentBatters.length - 1 && (
                        <span className="ml-1 text-pitch" aria-label="striker">*</span>
                      )}
                    </span>
                    <span className="ml-2 font-mono text-xs text-slate-300 tabular-nums">
                      <strong className="text-white">{b.runs}</strong> ({b.balls})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-lg border border-line bg-canvas/50 p-3">
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Current Bowler
            </div>
            {!currentBowler ? (
              <p className="text-xs text-slate-500">No deliveries bowled yet</p>
            ) : (
              <div className="flex items-center justify-between text-sm">
                <span className="truncate font-medium text-slate-100">{currentBowler.name}</span>
                <span className="ml-2 font-mono text-xs text-slate-300 tabular-nums">
                  <strong className="text-white">
                    {currentBowler.wickets}/{currentBowler.runs}
                  </strong>{' '}
                  ({currentBowler.overs})
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent balls horizontal strip */}
      <div className="flex items-center gap-3 overflow-x-auto border-t border-line bg-canvas/40 px-4 py-2.5 sm:px-6">
        <span className="shrink-0 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Recent
        </span>
        <div className="flex items-center gap-1.5">
          {recentBalls.length === 0 ? (
            <span className="text-xs text-slate-500">Waiting for live deliveries...</span>
          ) : (
            recentBalls.slice(-12).map((ball) => <BallPill key={ball.seq} ball={ball} size="sm" />)
          )}
        </div>
      </div>
    </section>
  );
}

