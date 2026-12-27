import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  BarChart3,
  Bot,
  MessageSquare,
  Radio,
  Target,
  Trophy,
} from 'lucide-react';
import AskMatchPanel from '../components/AskMatchPanel';
import BallFeed from '../components/BallFeed';
import FanChatPanel from '../components/FanChatPanel';
import LeaderboardPanel from '../components/LeaderboardPanel';
import PredictionPanel from '../components/PredictionPanel';
import ScoreboardHeader from '../components/ScoreboardHeader';
import ScorecardTables from '../components/ScorecardTables';
import { useLiveMatch } from '../hooks/useLiveMatch';

export default function MatchCentrePage({ initialSection = 'all' }) {
  const { id = 'demo' } = useParams();
  const {
    scorecard,
    balls,
    chats,
    leaderboard,
    loading,
    error,
    wsStatus,
    bannerNotice,
    refreshAll,
    refreshLeaderboard,
    refreshChats,
  } = useLiveMatch(id);

  const [mainTab, setMainTab] = useState(
    initialSection === 'commentary' ? 'commentary' : 'overview'
  );
  const [sideTab, setSideTab] = useState(
    ['predictions', 'leaderboard', 'chat', 'ask'].includes(initialSection)
      ? initialSection
      : 'predictions'
  );

  useEffect(() => {
    setMainTab(initialSection === 'commentary' ? 'commentary' : 'overview');
    if (['predictions', 'leaderboard', 'chat', 'ask'].includes(initialSection)) {
      setSideTab(initialSection);
    }
  }, [initialSection]);

  if (loading && !scorecard) {
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center gap-3 text-slate-400">
        <span className="h-8 w-8 animate-spin rounded-full border-2 border-pitch border-t-transparent" />
        <p className="text-sm">Connecting to live match centre...</p>
      </div>
    );
  }

  if (error && !scorecard) {
    return (
      <div className="card mx-auto max-w-lg border-red-500/30 bg-red-500/10 p-6 text-center">
        <h2 className="text-lg font-bold text-red-200">Unable to load match</h2>
        <p className="mt-2 text-sm text-red-100/80">{error}</p>
        <div className="mt-5 flex justify-center gap-3">
          <button type="button" onClick={refreshAll} className="btn-primary text-xs">
            Retry
          </button>
          <Link to="/dashboard" className="btn-secondary text-xs">
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  const sideTabs = [
    { id: 'predictions', label: 'Predict', Icon: Target },
    { id: 'leaderboard', label: 'Ranks', Icon: Trophy },
    { id: 'chat', label: 'Chat', Icon: MessageSquare },
    { id: 'ask', label: 'Ask AI', Icon: Bot },
  ];

  const isFocusedSection = ['predictions', 'leaderboard', 'chat', 'ask'].includes(initialSection);

  return (
    <div className="space-y-6">
      <ScoreboardHeader
        scorecard={scorecard}
        wsStatus={wsStatus}
        bannerNotice={bannerNotice}
        onRefresh={refreshAll}
      />

      {/* Focused deep-link routes */}
      {isFocusedSection ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5">
              <Link to={`/matches/${id}`} className="btn-secondary px-3 py-1.5 text-xs">
                Full Match Centre
              </Link>
              <Link to={`/matches/${id}/commentary`} className="btn-secondary px-3 py-1.5 text-xs">
                Commentary
              </Link>
              {sideTabs.map(({ id: tid, label, Icon }) => (
                <Link
                  key={tid}
                  to={`/matches/${id}/${tid}`}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                    initialSection === tid
                      ? 'border-pitch/50 bg-pitch/15 text-pitch-light'
                      : 'border-line bg-surface text-slate-300 hover:bg-surface-elevated'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {label}
                </Link>
              ))}
            </div>
          </div>

          <div className="mx-auto max-w-3xl">
            {initialSection === 'predictions' && (
              <PredictionPanel matchId={id} score={scorecard?.score} onPredicted={refreshLeaderboard} />
            )}
            {initialSection === 'leaderboard' && <LeaderboardPanel entries={leaderboard} />}
            {initialSection === 'chat' && (
              <FanChatPanel matchId={id} chats={chats} onSent={refreshChats} />
            )}
            {initialSection === 'ask' && <AskMatchPanel matchId={id} />}
          </div>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left main column: Scorecard & Ball-by-Ball */}
          <div className="space-y-4 lg:col-span-7 xl:col-span-8">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="inline-flex rounded-lg border border-line bg-surface p-1">
                {[
                  { id: 'overview', label: 'Live Feed & Scorecard', Icon: BarChart3 },
                  { id: 'commentary', label: 'Ball-by-Ball', Icon: Radio },
                  { id: 'scorecard', label: 'Full Scorecard', Icon: BarChart3 },
                ].map(({ id: tid, label, Icon }) => (
                  <button
                    key={tid}
                    type="button"
                    onClick={() => setMainTab(tid)}
                    className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                      mainTab === tid
                        ? 'bg-surface-elevated text-white shadow'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">{label}</span>
                    <span className="sm:hidden">{tid === 'overview' ? 'All' : tid === 'commentary' ? 'Balls' : 'Card'}</span>
                  </button>
                ))}
              </div>
            </div>

            {mainTab === 'overview' && (
              <div className="space-y-6">
                <BallFeed balls={balls.slice(0, 18)} maxHeightClass="max-h-[420px]" />
                <ScorecardTables inningsCards={scorecard?.innings_cards || []} />
              </div>
            )}
            {mainTab === 'commentary' && (
              <BallFeed balls={balls} maxHeightClass="max-h-[760px]" />
            )}
            {mainTab === 'scorecard' && (
              <ScorecardTables inningsCards={scorecard?.innings_cards || []} />
            )}
          </div>

          {/* Right sticky fan engagement column */}
          <aside className="space-y-4 lg:col-span-5 xl:col-span-4">
            <div className="lg:sticky lg:top-20 lg:space-y-4">
              <div className="grid grid-cols-4 gap-1 rounded-lg border border-line bg-surface p-1">
                {sideTabs.map(({ id: tid, label, Icon }) => (
                  <button
                    key={tid}
                    type="button"
                    onClick={() => setSideTab(tid)}
                    className={`flex flex-col items-center justify-center gap-1 rounded-md px-2 py-2 text-[11px] font-semibold transition ${
                      sideTab === tid
                        ? 'bg-pitch/15 text-pitch-light'
                        : 'text-slate-400 hover:bg-surface-elevated hover:text-slate-200'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    {label}
                  </button>
                ))}
              </div>

              {sideTab === 'predictions' && (
                <PredictionPanel
                  matchId={id}
                  score={scorecard?.score}
                  onPredicted={refreshLeaderboard}
                />
              )}
              {sideTab === 'leaderboard' && <LeaderboardPanel entries={leaderboard} />}
              {sideTab === 'chat' && (
                <FanChatPanel matchId={id} chats={chats} onSent={refreshChats} />
              )}
              {sideTab === 'ask' && <AskMatchPanel matchId={id} />}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}

