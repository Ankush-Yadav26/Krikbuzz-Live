import React, { useState } from 'react';

export default function ScorecardTables({ inningsCards = [] }) {
  const [selectedIdx, setSelectedIdx] = useState(null);

  if (inningsCards.length === 0) {
    return (
      <div className="card p-6 text-center text-sm text-slate-400">
        Scorecard will populate as deliveries are bowled.
      </div>
    );
  }

  const activeIdx =
    selectedIdx !== null && selectedIdx < inningsCards.length
      ? selectedIdx
      : inningsCards.length - 1;
  const inn = inningsCards[activeIdx];

  return (
    <div className="space-y-4">
      {inningsCards.length > 1 && (
        <div className="flex flex-wrap gap-2">
          {inningsCards.map((card, idx) => (
            <button
              key={card.innings}
              type="button"
              onClick={() => setSelectedIdx(idx)}
              className={`rounded-lg border px-3.5 py-1.5 text-xs font-semibold transition ${
                idx === activeIdx
                  ? 'border-pitch/50 bg-pitch/15 text-pitch-light'
                  : 'border-line bg-surface text-slate-300 hover:bg-surface-elevated'
              }`}
            >
              Innings {card.display_innings}: {card.batting_team} ({card.runs}/{card.wickets})
            </button>
          ))}
        </div>
      )}

      {/* Batting Table */}
      <div className="card overflow-hidden">
        <div className="flex items-center justify-between border-b border-line px-4 py-3 sm:px-5">
          <h3 className="text-sm font-bold text-white">
            Batting — {inn.batting_team}
          </h3>
          <span className="font-mono text-xs text-slate-300 tabular-nums">
            {inn.runs}/{inn.wickets} ({inn.overs} ov) · Extras {inn.extras}
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-line bg-surface-elevated/50 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="px-4 py-2.5 font-semibold sm:px-5">Batter</th>
                <th className="px-3 py-2.5 text-right font-semibold">R</th>
                <th className="px-3 py-2.5 text-right font-semibold">B</th>
                <th className="px-3 py-2.5 text-right font-semibold">4s</th>
                <th className="px-3 py-2.5 text-right font-semibold">6s</th>
                <th className="px-4 py-2.5 text-right font-semibold sm:px-5">SR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {inn.batting.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-6 text-center text-xs text-slate-500">
                    No batters have faced a ball yet.
                  </td>
                </tr>
              ) : (
                inn.batting.map((bt) => (
                  <tr key={bt.name} className="transition hover:bg-surface-elevated/40">
                    <td className="px-4 py-2.5 sm:px-5">
                      <div className="font-medium text-slate-100">{bt.name}</div>
                      <div className={`text-xs ${bt.is_out ? 'text-slate-400' : 'text-pitch-light'}`}>
                        {bt.dismissal}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-bold text-white tabular-nums">
                      {bt.runs}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bt.balls}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bt.fours}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bt.sixes}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-slate-300 tabular-nums sm:px-5">
                      {Number(bt.strike_rate || 0).toFixed(1)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {inn.extras > 0 && (
          <div className="border-t border-line bg-canvas/40 px-4 py-2.5 text-xs text-slate-400 sm:px-5">
            Extras: <strong className="text-slate-200">{inn.extras}</strong> (Wd{' '}
            {inn.extras_breakdown?.wide || 0}, Nb {inn.extras_breakdown?.no_ball || 0}, B{' '}
            {inn.extras_breakdown?.bye || 0}, Lb {inn.extras_breakdown?.leg_bye || 0})
          </div>
        )}
      </div>

      {/* Bowling Table */}
      <div className="card overflow-hidden">
        <div className="border-b border-line px-4 py-3 sm:px-5">
          <h3 className="text-sm font-bold text-white">Bowling — {inn.bowling_team}</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-line bg-surface-elevated/50 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="px-4 py-2.5 font-semibold sm:px-5">Bowler</th>
                <th className="px-3 py-2.5 text-right font-semibold">O</th>
                <th className="px-3 py-2.5 text-right font-semibold">M</th>
                <th className="px-3 py-2.5 text-right font-semibold">R</th>
                <th className="px-3 py-2.5 text-right font-semibold">W</th>
                <th className="px-4 py-2.5 text-right font-semibold sm:px-5">Econ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {inn.bowling.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-6 text-center text-xs text-slate-500">
                    No overs bowled yet.
                  </td>
                </tr>
              ) : (
                inn.bowling.map((bw) => (
                  <tr key={bw.name} className="transition hover:bg-surface-elevated/40">
                    <td className="px-4 py-2.5 font-medium text-slate-100 sm:px-5">{bw.name}</td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bw.overs}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bw.maidens}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-slate-300 tabular-nums">
                      {bw.runs}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-bold text-pitch-light tabular-nums">
                      {bw.wickets}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-slate-300 tabular-nums sm:px-5">
                      {Number(bw.economy || 0).toFixed(2)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Fall of Wickets */}
      {inn.fall_of_wickets?.length > 0 && (
        <div className="card p-4 sm:p-5">
          <h4 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-400">
            Fall of Wickets
          </h4>
          <div className="flex flex-wrap gap-2">
            {inn.fall_of_wickets.map((fow) => (
              <span
                key={`${fow.wicket}-${fow.over}`}
                className="rounded-md border border-line bg-surface-elevated px-2.5 py-1 text-xs text-slate-300"
              >
                <strong className="font-mono text-red-300">{fow.score}</strong> {fow.batsman} ({fow.over})
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

