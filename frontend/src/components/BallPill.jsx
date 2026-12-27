import React from 'react';

export default function BallPill({ ball, size = 'md' }) {
  const label = ball?.event_label ?? String(ball?.runs ?? '0');

  let tone = 'border-slate-700/80 bg-slate-800/80 text-slate-300';
  if (ball?.is_wicket || label === 'W') {
    tone = 'border-red-500/50 bg-red-500/20 text-red-200 font-bold';
  } else if (ball?.runs === 6 && !ball?.extra_type) {
    tone = 'border-emerald-400/60 bg-emerald-500/25 text-emerald-200 font-bold';
  } else if (ball?.runs === 4 && !ball?.extra_type) {
    tone = 'border-sky-400/50 bg-sky-500/20 text-sky-200 font-bold';
  } else if (ball?.extra_type) {
    tone = 'border-amber-400/50 bg-amber-500/15 text-amber-200 font-semibold';
  } else if (ball?.runs > 0) {
    tone = 'border-slate-600/80 bg-slate-700/60 text-slate-100 font-semibold';
  }

  const sizeClass =
    size === 'sm'
      ? 'h-7 min-w-[1.75rem] px-1.5 text-[11px]'
      : 'h-8 min-w-[2rem] px-2 text-xs';

  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-md border font-mono tabular-nums ${sizeClass} ${tone}`}
      title={ball?.over_notation ? `Over ${ball.over_notation}: ${label}` : label}
    >
      {label}
    </span>
  );
}

