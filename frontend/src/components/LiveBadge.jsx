import React from 'react';

export default function LiveBadge({ label = 'LIVE', subtle = false }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider ${
        subtle
          ? 'border-red-500/30 bg-red-500/10 text-red-300'
          : 'border-red-500/40 bg-red-500/20 text-red-200'
      }`}
    >
      <span className="relative flex h-2 w-2" aria-hidden="true">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-red-400 opacity-75" />
        <span className="relative inline-flex h-2 w-2 rounded-full bg-red-500" />
      </span>
      {label}
    </span>
  );
}

