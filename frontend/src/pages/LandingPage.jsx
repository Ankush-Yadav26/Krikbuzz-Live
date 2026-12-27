import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  MessageSquare,
  Radio,
  ShieldCheck,
  Target,
  Trophy,
  Zap,
} from 'lucide-react';
import LiveBadge from '../components/LiveBadge';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: Zap,
    title: 'Sub-Second Native WebSockets',
    desc: 'Every delivery streams live every 3 seconds with sequence-based replay so reconnecting fans never miss a ball.',
  },
  {
    icon: Target,
    title: 'Over Run Predictions',
    desc: 'Call 0–5, 6–10, or 11+ runs before each over begins. Automatic backend locking and real-time leaderboard scoring.',
  },
  {
    icon: MessageSquare,
    title: 'AI-Moderated Fan Chat',
    desc: 'Join real-time banter with built-in rate limiting and Groq AI moderation that blocks abusive messages before publish.',
  },
  {
    icon: Bot,
    title: 'Ask the Match AI',
    desc: 'Query live scores, top scorers, bowlers, and run rates answered strictly from verified PostgreSQL match records.',
  },
  {
    icon: Trophy,
    title: 'Live Fan Leaderboard',
    desc: 'Compete across overs with exact bucket bonuses (10 pts) and adjacent bucket rewards (3 pts).',
  },
  {
    icon: ShieldCheck,
    title: 'Role-Secured Admin Console',
    desc: 'Monitor active WebSockets, simulator health, moderation logs, predictions, and registered fans from one command view.',
  },
];

export default function LandingPage() {
  const { isAuthenticated, isAdmin } = useAuth();

  return (
    <div className="space-y-12 py-4 sm:py-8">
      {/* Hero */}
      <section className="card relative overflow-hidden p-6 sm:p-10 lg:p-12">
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-pitch/10 blur-3xl" />
        <div className="relative max-w-3xl">
          <LiveBadge label="Always-Live Demo Match Running" />
          <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-white sm:text-5xl">
            Every ball. Every run.{' '}
            <span className="text-pitch">Real-time cricket</span> built for fans.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
            Follow live scores with native WebSockets, read asynchronous Groq AI ball-by-ball
            commentary, predict upcoming overs, climb the leaderboard, and ask grounded questions
            straight from PostgreSQL match data.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link to="/matches/demo" className="btn-primary px-6 py-3 text-sm sm:text-base">
              <Radio className="h-4 w-4" />
              Watch Live Demo Match
              <ArrowRight className="h-4 w-4" />
            </Link>
            {isAuthenticated ? (
              <Link
                to={isAdmin ? '/admin' : '/dashboard'}
                className="btn-secondary px-6 py-3 text-sm sm:text-base"
              >
                {isAdmin ? 'Open Admin Console' : 'Go to Fan Dashboard'}
              </Link>
            ) : (
              <Link to="/signup" className="btn-secondary px-6 py-3 text-sm sm:text-base">
                Create Free Fan Account
              </Link>
            )}
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section>
        <div className="mb-6">
          <h2 className="text-xl font-bold text-white sm:text-2xl">
            Broadcast-grade live cricket architecture
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Zero mock data, zero dummy buttons — every score, prediction, and chat message is backed by PostgreSQL.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card p-5 transition hover:border-line-strong">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-pitch/30 bg-pitch/10 text-pitch-light">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-white">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

