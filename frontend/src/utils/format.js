export function getTeamInitials(name = '') {
  const cleaned = name.replace(/\bXI\b/gi, '').trim();
  const words = cleaned.split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    return `${words[0][0]}${words[1][0]}`.toUpperCase();
  }
  return cleaned.slice(0, 3).toUpperCase() || 'KB';
}

export function getTeamAccent(name = '') {
  const lower = name.toLowerCase();
  if (lower.includes('india')) return 'from-sky-500/25 to-blue-600/20 text-sky-300 border-sky-400/35';
  if (lower.includes('australia')) return 'from-amber-400/25 to-emerald-600/20 text-amber-200 border-amber-400/35';
  if (lower.includes('england')) return 'from-rose-500/25 to-blue-600/20 text-rose-200 border-rose-400/35';
  return 'from-pitch/25 to-emerald-700/20 text-pitch-light border-pitch/35';
}

export function formatTime(iso) {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch {
    return '';
  }
}

export function formatDateTime(iso) {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleString([], {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return '';
  }
}

export function describeBallEvent(ball) {
  if (!ball) return '';
  if (ball.is_wicket) {
    const kind = (ball.dismissal_type || 'out').replace('_', ' ');
    return `WICKET! ${ball.dismissed_batsman || ball.batsman} (${kind}) b ${ball.bowler}`;
  }
  if (ball.extra_type === 'wide') return `Wide ball (+${ball.extras})`;
  if (ball.extra_type === 'no_ball') {
    return ball.runs > 0
      ? `No ball! ${ball.runs} run${ball.runs > 1 ? 's' : ''} off the bat (+1 extra)`
      : 'No ball (+1 extra)';
  }
  if (ball.extra_type === 'bye') return `${ball.extras} bye${ball.extras > 1 ? 's' : ''}`;
  if (ball.extra_type === 'leg_bye') return `${ball.extras} leg bye${ball.extras > 1 ? 's' : ''}`;
  if (ball.runs === 6) return 'SIX! Maximum over the boundary';
  if (ball.runs === 4) return 'FOUR! Races to the rope';
  if (ball.runs === 0) return 'Dot ball, no run';
  return `${ball.runs} run${ball.runs > 1 ? 's' : ''}`;
}

