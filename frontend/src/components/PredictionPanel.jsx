import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Lock, Target } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage, matchApi } from '../services/api';

const BUCKETS = [
  { id: '0-5', label: '0–5 Runs', desc: 'Tight over / wicket' },
  { id: '6-10', label: '6–10 Runs', desc: 'Steady rotation' },
  { id: '11+', label: '11+ Runs', desc: 'Big hitting over' },
];

export default function PredictionPanel({ matchId, score, onPredicted }) {
  const { isAuthenticated } = useAuth();
  const toast = useToast();
  const [myPredictions, setMyPredictions] = useState([]);
  const [selectedBucket, setSelectedBucket] = useState('6-10');
  const [selectedOver, setSelectedOver] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(false);

  const currentInnings = score?.innings || 1;
  const currentOver = score?.current_over || 0;
  const nextOpenOver = score?.next_open_over || Math.max(1, currentOver + 1);
  const targetOver = selectedOver && selectedOver >= nextOpenOver ? selectedOver : nextOpenOver;

  const loadMine = useCallback(async () => {
    if (!isAuthenticated) {
      setMyPredictions([]);
      return;
    }
    setLoading(true);
    try {
      const data = await matchApi.predictionsMe(matchId);
      setMyPredictions(data.predictions || []);
    } catch {
      // handled silently
    } finally {
      setLoading(false);
    }
  }, [matchId, isAuthenticated]);

  useEffect(() => {
    loadMine();
  }, [loadMine, currentOver, currentInnings]);

  const existingForTarget = myPredictions.find(
    (p) => p.innings === currentInnings && p.over_number === targetOver
  );

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!isAuthenticated || existingForTarget) return;
    setSubmitting(true);
    try {
      const res = await matchApi.submitPrediction(matchId, {
        innings: currentInnings,
        over: targetOver,
        bucket: selectedBucket,
      });
      setMyPredictions((prev) => [res.prediction, ...prev]);
      toast.success(`Prediction locked for Over ${targetOver}: ${selectedBucket} runs`);
      if (onPredicted) onPredicted();
    } catch (err) {
      toast.error(getApiErrorMessage(err, 'Could not submit prediction.'));
      await loadMine();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="card p-4 sm:p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-bold text-white">
              <Target className="h-4 w-4 text-pitch" />
              Predict Next Over
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              Exact: <strong className="text-emerald-300">10 pts</strong> · Adjacent:{' '}
              <strong className="text-sky-300">3 pts</strong> · Locks once over begins
            </p>
          </div>
          <span className="rounded-md border border-pitch/30 bg-pitch/10 px-2.5 py-1 font-mono text-xs font-bold text-pitch-light tabular-nums">
            Over {targetOver}
          </span>
        </div>

        {!isAuthenticated ? (
          <div className="mt-4 rounded-lg border border-line bg-canvas/50 p-4 text-center">
            <p className="text-xs text-slate-300">Sign in as a fan to predict runs and climb the leaderboard.</p>
            <Link to="/login" className="btn-primary mt-3 px-4 py-1.5 text-xs">
              Log in to Predict
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-4 space-y-3">
            <div className="flex items-center justify-between gap-2 text-xs">
              <label htmlFor="pred-over-select" className="font-medium text-slate-300">
                Select upcoming over (Innings {score?.display_innings || 1}):
              </label>
              <select
                id="pred-over-select"
                value={targetOver}
                onChange={(e) => setSelectedOver(Number(e.target.value))}
                className="rounded-md border border-line-strong bg-canvas px-2.5 py-1 font-mono text-xs text-white focus:border-pitch focus:outline-none"
              >
                {Array.from({ length: Math.max(0, 20 - nextOpenOver + 1) }, (_, idx) => {
                  const ov = nextOpenOver + idx;
                  return (
                    <option key={ov} value={ov}>
                      Over {ov}
                    </option>
                  );
                })}
              </select>
            </div>

            {existingForTarget ? (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3.5 text-xs text-emerald-100">
                <div className="flex items-center gap-2 font-semibold">
                  <Lock className="h-3.5 w-3.5 text-emerald-300" />
                  Prediction locked for Over {targetOver}
                </div>
                <p className="mt-1 text-emerald-200/90">
                  Your pick: <strong className="font-mono">{existingForTarget.bucket} runs</strong>
                  {existingForTarget.is_scored && (
                    <>
                      {' · '}Actual: <strong>{existingForTarget.actual_runs}</strong> (+
                      {existingForTarget.points} pts)
                    </>
                  )}
                </p>
              </div>
            ) : (
              <>
                <div className="grid grid-cols-3 gap-2">
                  {BUCKETS.map((b) => {
                    const active = selectedBucket === b.id;
                    return (
                      <button
                        key={b.id}
                        type="button"
                        onClick={() => setSelectedBucket(b.id)}
                        className={`rounded-lg border px-2.5 py-3 text-center transition focus:outline-none focus:ring-2 focus:ring-pitch/50 ${
                          active
                            ? 'border-pitch bg-pitch/15 text-white'
                            : 'border-line bg-canvas/50 text-slate-300 hover:border-line-strong hover:bg-surface-elevated'
                        }`}
                        aria-pressed={active}
                      >
                        <div className="font-mono text-sm font-bold">{b.id}</div>
                        <div className="mt-0.5 text-[10px] text-slate-400">{b.desc}</div>
                      </button>
                    );
                  })}
                </div>
                <button type="submit" disabled={submitting} className="btn-primary w-full">
                  {submitting ? 'Submitting...' : `Lock Prediction (${selectedBucket} runs)`}
                </button>
              </>
            )}
          </form>
        )}
      </div>

      {/* History */}
      {isAuthenticated && (
        <div className="card overflow-hidden">
          <div className="flex items-center justify-between border-b border-line px-4 py-2.5">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300">
              My Predictions
            </h4>
            <span className="text-xs text-slate-500">{myPredictions.length} total</span>
          </div>
          {loading && myPredictions.length === 0 ? (
            <p className="p-4 text-center text-xs text-slate-500">Loading predictions...</p>
          ) : myPredictions.length === 0 ? (
            <p className="p-4 text-center text-xs text-slate-500">
              No predictions submitted yet.
            </p>
          ) : (
            <div className="max-h-60 divide-y divide-line overflow-y-auto">
              {myPredictions.slice(0, 15).map((p) => (
                <div key={p.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                  <div>
                    <span className="font-mono font-semibold text-white">
                      Inn {((p.innings - 1) % 2) + 1} · Ov {p.over_number}
                    </span>
                    <span className="ml-2 rounded bg-surface-elevated px-1.5 py-0.5 font-mono text-slate-200">
                      {p.bucket}
                    </span>
                  </div>
                  {p.is_scored ? (
                    <span
                      className={`inline-flex items-center gap-1 font-mono font-bold tabular-nums ${
                        p.points === 10
                          ? 'text-emerald-300'
                          : p.points === 3
                          ? 'text-sky-300'
                          : 'text-slate-400'
                      }`}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      +{p.points} pts
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-amber-300">
                      <Lock className="h-3 w-3" />
                      Pending
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

