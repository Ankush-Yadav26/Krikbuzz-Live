import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bot, MessageSquare, Radio, Target, Trophy } from 'lucide-react';
import LiveBadge from '../components/LiveBadge';
import TeamBadge from '../components/TeamBadge';
import { useAuth } from '../context/AuthContext';
import { getApiErrorMessage, matchApi } from '../services/api';

export default function DashboardPage() {
  const { user } = useAuth();
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const data = await matchApi.list();
        if (active) {
          setMatches(data.matches || []);
          setError(null);
        }
      } catch (err) {
        if (active) setError(getApiErrorMessage(err, 'Failed to load matches.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    const timer = setInterval(load, 8000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-pitch-light">
            Fan Hub
          </p>
          <h1 className="mt-1 text-2xl font-extrabold text-white sm:text-3xl">
            Welcome, {user?.name || 'Fan'}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Jump into the live match centre, predict upcoming overs, or chat with fans.
          </p>
        </div>
        <Link to="/matches/demo" className="btn-primary">
          <Radio className="h-4 w-4" />
          Open Live Demo
        </Link>
      </div>

      {/* Quick actions */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { to: '/matches/demo/commentary', icon: Radio, label: 'Ball-by-Ball', sub: 'Live AI feed' },
          { to: '/matches/demo/predictions', icon: Target, label: 'Predictions', sub: 'Call next over' },
          { to: '/matches/demo/leaderboard', icon: Trophy, label: 'Leaderboard', sub: 'Live fan ranks' },
          { to: '/matches/demo/ask', icon: Bot, label: 'Ask the Match', sub: 'Grounded AI Q&A' },
        ].map(({ to, icon: Icon, label, sub }) => (
          <Link
            key={to}
            to={to}
            className="card flex items-center gap-3.5 p-4 transition hover:border-pitch/40 hover:bg-surface-elevated"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-pitch/30 bg-pitch/10 text-pitch-light">
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-bold text-white">{label}</p>
              <p className="text-xs text-slate-400">{sub}</p>
            </div>
          </Link>
        ))}
      </div>

      {/* Live Matches */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white">Available Matches</h2>
          <span className="text-xs text-slate-400">{matches.length} active</span>
        </div>

        {loading ? (
          <div className="card p-8 text-center text-sm text-slate-400">Loading matches...</div>
        ) : error ? (
          <div className="card border-red-500/30 bg-red-500/10 p-6 text-sm text-red-200">{error}</div>
        ) : matches.length === 0 ? (
          <div className="card p-8 text-center text-sm text-slate-400">No matches available right now.</div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {matches.map((m) => (
              <div key={m.id} className="card flex flex-col justify-between p-5 transition hover:border-line-strong">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    {m.status === 'live' ? (
                      <LiveBadge label="LIVE" subtle />
                    ) : (
                      <span className="rounded-full border border-line px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-300">
                        {m.status}
                      </span>
                    )}
                    <span className="font-mono text-xs text-slate-400">
                      {m.total_overs} overs · ID: {m.id}
                    </span>
                  </div>

                  <h3 className="mt-3 text-base font-bold text-white">{m.match_name}</h3>
                  <p className="text-xs text-slate-400">{m.venue}</p>

                  <div className="mt-5 space-y-3 rounded-lg border border-line bg-canvas/50 p-3.5">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <TeamBadge name={m.batting_team} size="sm" />
                        <span className="text-sm font-semibold text-white">{m.batting_team}</span>
                      </div>
                      <span className="font-mono text-base font-bold text-white tabular-nums">
                        {m.score ? `${m.score.runs}/${m.score.wickets}` : '0/0'}{' '}
                        <span className="text-xs font-medium text-slate-400">
                          ({m.score?.overs || '0.0'})
                        </span>
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2.5">
                        <TeamBadge name={m.bowling_team} size="sm" />
                        <span className="text-sm font-medium text-slate-300">{m.bowling_team}</span>
                      </div>
                      <span className="text-xs font-mono text-slate-400 tabular-nums">
                        CRR {Number(m.score?.run_rate || 0).toFixed(2)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="mt-5 flex flex-wrap items-center gap-2">
                  <Link to={`/matches/${m.id}`} className="btn-primary flex-1 text-xs">
                    Enter Match Centre
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Link to={`/matches/${m.id}/chat`} className="btn-secondary px-3 text-xs">
                    <MessageSquare className="h-3.5 w-3.5" />
                    Chat
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

