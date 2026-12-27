import React from 'react';
import { getTeamAccent, getTeamInitials } from '../utils/format';

export default function TeamBadge({ name, size = 'md' }) {
  const sizes = {
    sm: 'h-8 w-8 text-xs',
    md: 'h-10 w-10 text-sm',
    lg: 'h-12 w-12 text-base',
  };
  return (
    <div
      className={`inline-flex shrink-0 items-center justify-center rounded-lg border bg-gradient-to-br font-bold tracking-tight ${sizes[size] || sizes.md} ${getTeamAccent(name)}`}
      aria-hidden="true"
    >
      {getTeamInitials(name)}
    </div>
  );
}

