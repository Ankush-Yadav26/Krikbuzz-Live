import React, { useCallback, useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bot,
  LogOut,
  MessageSquareWarning,
  Play,
  Radio,
  RefreshCw,
  Settings,
  ShieldCheck,
  Square,
  StepForward,
  Target,
  Users,
} from 'lucide-react';
import ConfirmModal from '../components/ConfirmModal';
import LiveBadge from '../components/LiveBadge';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { adminApi, getApiErrorMessage, matchApi } from '../services/api';
import { formatDateTime } from '../utils/format';

const TABS = [
  { id: 'overview', label: 'Overview', Icon: BarChart3 },
  { id: 'simulator', label: 'Simulator', Icon: Radio },
  { id: 'matches', label: 'Matches', Icon: Settings },
  { id: 'users', label: 'Users', Icon: Users },
  { id: 'chats', label: 'Chat & Mod', Icon: MessageSquareWarning },
  { id: 'predictions', label: 'Predictions', Icon: Target },
];

export default function AdminDashboardPage({ defaultTab = 'overview' }) {
  const { user, logout } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [tab, setTab] = useState(defaultTab);
  const [stats, setStats] = useState(null);
  const [usersList, setUsersList] = useState([]);
  const [chatsList, setChatsList] = useState([]);
  const [chatFilter, setChatFilter] = useState('');
  const [predictionsList, setPredictionsList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [simBusy, setSimBusy] = useState(false);
  const [confirmAction, setConfirmAction] = useState(null);

  // Match metadata edit state (NO scores/wickets editing!)
  const [matchForm, setMatchForm] = useState({
    match_name: '',
    team_a: '',
    team_b: '',
    venue: '',
    total_overs: 20,
  });
  const [savingMatch, setSavingMatch] = useState(false);

  useEffect(() => {
    setTab(defaultTab);
  }, [defaultTab]);

  const loadStats = useCallback(async () => {
    try {
      const data = await adminApi.stats();
      setStats(data);
      const demo = (data.matches || []).find((m) => m.id === 'demo') || data.matches?.[0];
      if (demo) {
        setMatchForm((prev) =>
          prev.match_name
            ? prev
            : {
                match_name: demo.match_name,
                team_a: demo.team_a,
                team_b: demo.team_b,
                venue: demo.venue,
                total_overs: demo.total_overs,
              }
        );
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to load admin stats.'));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  const loadTabData = useCallback(async () => {
    try {
      if (tab === 'users') {
        const d = await adminApi.users();
        setUsersList(d.users || []);
      } else if (tab === 'chats') {
        const d = await adminApi.chats(chatFilter || undefined);
        setChatsList(d.chats || []);
      } else if (tab === 'predictions') {
        const d = await adminApi.predictions();
        setPredictionsList(d.predictions || []);
      }
    } catch (err) {
      toast.error(getApiErrorMessage(err, `Failed to load ${tab} data.`));
    }
  }, [tab, chatFilter, toast]);

  useEffect(() => {
    loadStats();
    const t = setInterval(loadStats, 5000);
    return () => clearInterval(t);
  }, [loadStats]);

  useEffect(() => {
    loadTabData();
  }, [loadTabData]);

  const executeSimulatorAction = async (action) => {
    setSimBusy(true);
    try {
      const res = await matchApi.simulate('demo', action);
      toast.success(res.message);
      await loadStats();
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Simulator operation failed.'));
    } finally {
      setSimBusy(false);
      setConfirmAction(null);
    }
  };

  const handleSaveMatchMeta = async (e) => {
    e.preventDefault();
    setSavingMatch(true);
    try {
      await adminApi.updateMatch('demo', {
        match_name: matchForm.match_name,
        team_a: matchForm.team_a,
        team_b: matchForm.team_b,
        venue: matchForm.venue,
        total_overs: Number(matchForm.total_overs),
      });
      toast.success('Match metadata updated. Scores remain strictly simulator-driven.');
      await loadStats();
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Failed to update match info.'));
    } finally {
      setSavingMatch(false);
    }
  };

  const demoMatch = (stats?.matches || []).find((m) => m.id === 'demo');
  const demoRunning = Boolean(stats?.simulator?.demo_running);

  return (
    <div className="min-h-screen bg-canvas">
      {/* Admin Top Bar */}
      <header className="sticky top-0 z-40 border-b border-line bg-canvas/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500/20 text-amber-300 border border-amber-500/30">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-sm font-extrabold tracking-tight text-white">
                Krikbuzz <span className="text-amber-300">Admin Console</span>
              </h1>
              <p className="text-[10px] uppercase tracking-widest text-slate-400">
                {user?.email}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link to="/matches/demo" className="btn-secondary px-3 py-1.5 text-xs">
              <Activity className="h-3.5 w-3.5 text-pitch" />
              View Live Match
            </Link>
            <button
              type="button"
              onClick={loadStats}
              className="btn-secondary px-2.5 py-1.5 text-xs"
              aria-label="Refresh admin stats"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                logout();
                navigate('/');
              }}
              className="btn-secondary px-3 py-1.5 text-xs"
            >
              <LogOut className="h-3.5 w-3.5" />
              Log out
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {/* Nav Tabs */}
        <nav className="mb-6 flex gap-1.5 overflow-x-auto pb-1" aria-label="Admin sections">
          {TABS.map(({ id, label, Icon }) => (
            <NavLink
              key={id}
              to={id === 'overview' ? '/admin' : `/admin/${id}`}
              end={id === 'overview'}
              className={({ isActive }) =>
                `inline-flex shrink-0 items-center gap-1.5 rounded-lg border px-3.5 py-2 text-xs font-semibold transition ${
                  isActive || tab === id
                    ? 'border-pitch/50 bg-pitch/15 text-pitch-light'
                    : 'border-line bg-surface text-slate-300 hover:bg-surface-elevated'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {loading && !stats ? (
          <div className="card p-10 text-center text-sm text-slate-400">
            Loading admin telemetry...
          </div>
        ) : (
          <>
            {/* OVERVIEW */}
            {tab === 'overview' && (
              <div className="space-y-6">
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="card p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Registered Users
                    </p>
                    <p className="mt-2 font-mono text-3xl font-extrabold text-white tabular-nums">
                      {stats?.users?.total ?? 0}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      {stats?.users?.fans ?? 0} fans · {stats?.users?.admins ?? 0} admins
                    </p>
                  </div>
                  <div className="card p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Live WebSocket Fans
                    </p>
                    <p className="mt-2 font-mono text-3xl font-extrabold text-pitch-light tabular-nums">
                      {stats?.active_ws_clients ?? 0}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">Connected in real time</p>
                  </div>
                  <div className="card p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Total Deliveries
                    </p>
                    <p className="mt-2 font-mono text-3xl font-extrabold text-white tabular-nums">
                      {stats?.total_deliveries ?? 0}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      Simulator: {demoRunning ? 'Running' : 'Stopped'}
                    </p>
                  </div>
                  <div className="card p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Predictions / Chats
                    </p>
                    <p className="mt-2 font-mono text-3xl font-extrabold text-white tabular-nums">
                      {stats?.predictions?.total ?? 0} / {stats?.chats?.total ?? 0}
                    </p>
                    <p className="mt-1 text-xs text-red-300">
                      {stats?.chats?.blocked ?? 0} blocked by AI mod
                    </p>
                  </div>
                </div>

                {/* Live Demo Status + Quick Controls */}
                <div className="grid gap-6 lg:grid-cols-2">
                  <div className="card p-5">
                    <div className="flex items-center justify-between">
                      <h2 className="text-base font-bold text-white">Demo Match Monitor</h2>
                      {demoRunning ? (
                        <LiveBadge label="SIMULATOR ON" />
                      ) : (
                        <span className="rounded-full border border-slate-600 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-300">
                          PAUSED
                        </span>
                      )}
                    </div>
                    {demoMatch && (
                      <div className="mt-4 rounded-lg border border-line bg-canvas/50 p-4">
                        <p className="text-sm font-semibold text-white">{demoMatch.match_name}</p>
                        <p className="mt-1 font-mono text-2xl font-extrabold text-pitch-light tabular-nums">
                          {demoMatch.batting_team} {demoMatch.score?.runs ?? 0}/
                          {demoMatch.score?.wickets ?? 0}{' '}
                          <span className="text-sm text-slate-400">
                            ({demoMatch.score?.overs ?? '0.0'} ov)
                          </span>
                        </p>
                        <p className="mt-1 text-xs text-slate-400">
                          Note: Admin cannot manually alter scores. All deliveries are generated by the ball simulator.
                        </p>
                      </div>
                    )}
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => executeSimulatorAction('start')}
                        disabled={simBusy || demoRunning}
                        className="btn-primary text-xs"
                      >
                        <Play className="h-3.5 w-3.5" />
                        Start Simulator
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          setConfirmAction({
                            action: 'stop',
                            title: 'Stop Demo Ball Simulator?',
                            description:
                              'Stopping the simulator pauses automatic 3-second delivery generation for connected fans until restarted.',
                            variant: 'danger',
                          })
                        }
                        disabled={simBusy || !demoRunning}
                        className="btn-danger text-xs"
                      >
                        <Square className="h-3.5 w-3.5" />
                        Stop Simulator
                      </button>
                    </div>
                  </div>

                  {/* Groq AI Status */}
                  <div className="card p-5">
                    <div className="flex items-center justify-between">
                      <h2 className="flex items-center gap-2 text-base font-bold text-white">
                        <Bot className="h-4 w-4 text-pitch" />
                        Groq AI Activity
                      </h2>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                          stats?.ai?.groq_configured
                            ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                            : 'border-amber-500/40 bg-amber-500/15 text-amber-300'
                        }`}
                      >
                        {stats?.ai?.groq_configured ? 'API Key Set' : 'Key Not Configured'}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      Model: <span className="font-mono text-slate-200">{stats?.ai?.model}</span>
                    </p>
                    <div className="mt-4 max-h-52 divide-y divide-line overflow-y-auto rounded-lg border border-line bg-canvas/40">
                      {(stats?.ai?.recent_logs || []).length === 0 ? (
                        <p className="p-4 text-center text-xs text-slate-500">
                          No AI activity logged yet.
                        </p>
                      ) : (
                        stats.ai.recent_logs.slice(0, 10).map((log) => (
                          <div key={log.id} className="flex items-center justify-between px-3 py-2 text-xs">
                            <div>
                              <span className="font-semibold uppercase text-slate-200">
                                {log.feature}
                              </span>
                              <span
                                className={`ml-2 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                                  log.status === 'success'
                                    ? 'bg-emerald-500/20 text-emerald-300'
                                    : log.status === 'error'
                                    ? 'bg-red-500/20 text-red-300'
                                    : 'bg-slate-700 text-slate-300'
                                }`}
                              >
                                {log.status}
                              </span>
                            </div>
                            <span className="font-mono text-[10px] text-slate-400">
                              {log.latency_ms}ms
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* SIMULATOR TAB */}
            {tab === 'simulator' && (
              <div className="card max-w-2xl p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold text-white">Ball Simulator Controls</h2>
                    <p className="mt-1 text-sm text-slate-400">
                      Controls <code className="font-mono text-slate-200">POST /api/matches/demo/simulate</code>{' '}
                      safely without creating duplicate tasks.
                    </p>
                  </div>
                  {demoRunning ? (
                    <LiveBadge label="RUNNING" />
                  ) : (
                    <span className="rounded-full border border-slate-600 px-3 py-1 text-xs font-bold uppercase text-slate-300">
                      STOPPED
                    </span>
                  )}
                </div>

                <div className="mt-6 grid grid-cols-3 gap-3 rounded-lg border border-line bg-canvas/50 p-4 text-center">
                  <div>
                    <p className="text-[11px] uppercase text-slate-400">Interval</p>
                    <p className="mt-1 font-mono text-lg font-bold text-white">
                      {stats?.simulator?.interval_seconds ?? 3}s
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase text-slate-400">Last Seq</p>
                    <p className="mt-1 font-mono text-lg font-bold text-pitch-light">
                      #{demoMatch?.score?.last_seq ?? 0}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase text-slate-400">WS Clients</p>
                    <p className="mt-1 font-mono text-lg font-bold text-white">
                      {stats?.active_ws_clients ?? 0}
                    </p>
                  </div>
                </div>

                <div className="mt-6 flex flex-wrap gap-3">
                  <button
                    type="button"
                    onClick={() => executeSimulatorAction('start')}
                    disabled={simBusy || demoRunning}
                    className="btn-primary"
                  >
                    <Play className="h-4 w-4" />
                    Start Demo Simulator
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setConfirmAction({
                        action: 'stop',
                        title: 'Stop Demo Ball Simulator?',
                        description:
                          'Are you sure you want to pause live delivery generation for match "demo"?',
                        variant: 'danger',
                      })
                    }
                    disabled={simBusy || !demoRunning}
                    className="btn-danger"
                  >
                    <Square className="h-4 w-4" />
                    Stop Simulator
                  </button>
                  <button
                    type="button"
                    onClick={() => executeSimulatorAction('step')}
                    disabled={simBusy}
                    className="btn-secondary"
                  >
                    <StepForward className="h-4 w-4" />
                    Trigger 1 Ball
                  </button>
                </div>
              </div>
            )}

            {/* MATCHES TAB */}
            {tab === 'matches' && (
              <div className="card max-w-2xl p-6">
                <h2 className="text-lg font-bold text-white">Manage Match Information</h2>
                <p className="mt-1 text-xs text-slate-400">
                  Update display metadata for <code className="font-mono">demo</code>. Runs, wickets, and balls are strictly calculated by the backend from simulator deliveries.
                </p>

                <form onSubmit={handleSaveMatchMeta} className="mt-5 space-y-4">
                  <div>
                    <label htmlFor="m-name" className="mb-1.5 block text-xs font-semibold text-slate-300">
                      Match Name
                    </label>
                    <input
                      id="m-name"
                      type="text"
                      value={matchForm.match_name}
                      onChange={(e) => setMatchForm({ ...matchForm, match_name: e.target.value })}
                      className="input-field"
                      required
                    />
                  </div>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label htmlFor="m-teama" className="mb-1.5 block text-xs font-semibold text-slate-300">
                        Team A
                      </label>
                      <input
                        id="m-teama"
                        type="text"
                        value={matchForm.team_a}
                        onChange={(e) => setMatchForm({ ...matchForm, team_a: e.target.value })}
                        className="input-field"
                        required
                      />
                    </div>
                    <div>
                      <label htmlFor="m-teamb" className="mb-1.5 block text-xs font-semibold text-slate-300">
                        Team B
                      </label>
                      <input
                        id="m-teamb"
                        type="text"
                        value={matchForm.team_b}
                        onChange={(e) => setMatchForm({ ...matchForm, team_b: e.target.value })}
                        className="input-field"
                        required
                      />
                    </div>
                  </div>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="sm:col-span-2">
                      <label htmlFor="m-venue" className="mb-1.5 block text-xs font-semibold text-slate-300">
                        Venue
                      </label>
                      <input
                        id="m-venue"
                        type="text"
                        value={matchForm.venue}
                        onChange={(e) => setMatchForm({ ...matchForm, venue: e.target.value })}
                        className="input-field"
                        required
                      />
                    </div>
                    <div>
                      <label htmlFor="m-overs" className="mb-1.5 block text-xs font-semibold text-slate-300">
                        Overs / Innings
                      </label>
                      <input
                        id="m-overs"
                        type="number"
                        min={1}
                        max={50}
                        value={matchForm.total_overs}
                        onChange={(e) => setMatchForm({ ...matchForm, total_overs: e.target.value })}
                        className="input-field font-mono"
                        required
                      />
                    </div>
                  </div>
                  <button type="submit" disabled={savingMatch} className="btn-primary">
                    {savingMatch ? 'Saving...' : 'Save Match Metadata'}
                  </button>
                </form>
              </div>
            )}

            {/* USERS TAB */}
            {tab === 'users' && (
              <div className="card overflow-hidden">
                <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
                  <h2 className="text-sm font-bold text-white">Registered Users</h2>
                  <span className="text-xs text-slate-400">{usersList.length} accounts</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-line bg-surface-elevated/50 text-[11px] uppercase tracking-wider text-slate-400">
                        <th className="px-5 py-2.5">Name</th>
                        <th className="px-5 py-2.5">Email</th>
                        <th className="px-5 py-2.5">Role</th>
                        <th className="px-5 py-2.5">Joined</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {usersList.map((u) => (
                        <tr key={u.id} className="hover:bg-surface-elevated/30">
                          <td className="px-5 py-3 font-medium text-white">{u.name}</td>
                          <td className="px-5 py-3 text-slate-300">{u.email}</td>
                          <td className="px-5 py-3">
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                                u.role === 'admin'
                                  ? 'bg-amber-500/20 text-amber-300'
                                  : 'bg-pitch/15 text-pitch-light'
                              }`}
                            >
                              {u.role}
                            </span>
                          </td>
                          <td className="px-5 py-3 text-xs text-slate-400">
                            {formatDateTime(u.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* CHATS & MODERATION TAB */}
            {tab === 'chats' && (
              <div className="card overflow-hidden">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3.5">
                  <h2 className="text-sm font-bold text-white">Chat &amp; AI Moderation Log</h2>
                  <select
                    value={chatFilter}
                    onChange={(e) => setChatFilter(e.target.value)}
                    className="rounded-md border border-line-strong bg-canvas px-2.5 py-1 text-xs text-white"
                  >
                    <option value="">All statuses</option>
                    <option value="approved">Approved</option>
                    <option value="blocked">Blocked (422)</option>
                    <option value="error">Service error (503)</option>
                  </select>
                </div>
                <div className="divide-y divide-line">
                  {chatsList.length === 0 ? (
                    <p className="p-8 text-center text-xs text-slate-500">No chat logs found.</p>
                  ) : (
                    chatsList.map((c) => (
                      <div key={c.id} className="flex flex-wrap items-start justify-between gap-3 px-5 py-3.5 text-sm">
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-semibold text-white">{c.user_name}</span>
                            <span
                              className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                                c.moderation_status === 'approved'
                                  ? 'bg-emerald-500/20 text-emerald-300'
                                  : c.moderation_status === 'blocked'
                                  ? 'bg-red-500/20 text-red-300'
                                  : 'bg-amber-500/20 text-amber-300'
                              }`}
                            >
                              {c.moderation_status}
                            </span>
                            <span className="text-[11px] text-slate-500">
                              {formatDateTime(c.created_at)}
                            </span>
                          </div>
                          <p className="mt-1 break-words text-slate-200">{c.text}</p>
                          {c.moderation_reason && (
                            <p className="mt-0.5 text-xs text-slate-400">
                              Reason: {c.moderation_reason}
                            </p>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            {/* PREDICTIONS TAB */}
            {tab === 'predictions' && (
              <div className="card overflow-hidden">
                <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
                  <h2 className="text-sm font-bold text-white">Prediction Monitoring</h2>
                  <span className="text-xs text-slate-400">{predictionsList.length} records</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-line bg-surface-elevated/50 text-[11px] uppercase tracking-wider text-slate-400">
                        <th className="px-5 py-2.5">Fan</th>
                        <th className="px-4 py-2.5">Match / Inn / Ov</th>
                        <th className="px-4 py-2.5">Pick</th>
                        <th className="px-4 py-2.5">Actual</th>
                        <th className="px-5 py-2.5 text-right">Points</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {predictionsList.length === 0 ? (
                        <tr>
                          <td colSpan={5} className="p-8 text-center text-xs text-slate-500">
                            No predictions submitted yet.
                          </td>
                        </tr>
                      ) : (
                        predictionsList.map((p) => (
                          <tr key={p.id} className="hover:bg-surface-elevated/30">
                            <td className="px-5 py-3 font-medium text-white">{p.user_name}</td>
                            <td className="px-4 py-3 font-mono text-xs text-slate-300">
                              {p.match_id} · Inn {p.innings} · Ov {p.over_number}
                            </td>
                            <td className="px-4 py-3 font-mono text-xs text-slate-100">{p.bucket}</td>
                            <td className="px-4 py-3 font-mono text-xs text-slate-300">
                              {p.is_scored ? `${p.actual_runs} (${p.actual_bucket})` : 'Pending'}
                            </td>
                            <td className="px-5 py-3 text-right font-mono font-bold text-pitch-light">
                              {p.is_scored ? p.points : '—'}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      <ConfirmModal
        open={Boolean(confirmAction)}
        title={confirmAction?.title}
        description={confirmAction?.description}
        confirmLabel="Confirm Stop"
        variant={confirmAction?.variant || 'primary'}
        loading={simBusy}
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => confirmAction && executeSimulatorAction(confirmAction.action)}
      />
    </div>
  );
}

