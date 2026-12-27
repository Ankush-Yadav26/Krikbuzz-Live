import React, { useState } from 'react';
import { Bot, Send, Sparkles } from 'lucide-react';
import { getApiErrorMessage, matchApi } from '../services/api';

const SUGGESTED_QUESTIONS = [
  'Who is the top scorer?',
  'How many wickets have fallen?',
  'What is the current run rate?',
  'Which bowler has taken the most wickets?',
];

export default function AskMatchPanel({ matchId }) {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  const submitQuestion = async (q) => {
    const cleaned = q.trim();
    if (!cleaned || loading) return;
    setLoading(true);
    setError(null);
    setQuestion('');
    setHistory((prev) => [...prev, { role: 'user', text: cleaned }]);
    try {
      const data = await matchApi.ask(matchId, cleaned);
      setHistory((prev) => [...prev, { role: 'assistant', text: data.answer, grounded: data.grounded }]);
    } catch (err) {
      const msg = getApiErrorMessage(err, 'Ask the Match AI is currently unavailable.');
      setError(msg);
      setHistory((prev) => [...prev, { role: 'error', text: msg }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card flex h-[480px] flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h3 className="flex items-center gap-2 text-sm font-bold text-white">
          <Bot className="h-4 w-4 text-pitch" />
          Ask the Match
        </h3>
        <span className="inline-flex items-center gap-1 rounded-full border border-pitch/30 bg-pitch/10 px-2 py-0.5 text-[10px] font-medium text-pitch-light">
          <Sparkles className="h-3 w-3" />
          Grounded AI
        </span>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {history.length === 0 ? (
          <div className="space-y-4">
            <p className="text-xs leading-relaxed text-slate-400">
              Ask questions answered strictly from verified PostgreSQL match statistics. Questions
              outside live match data will be politely refused.
            </p>
            <div className="grid gap-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => submitQuestion(q)}
                  className="rounded-lg border border-line bg-surface-elevated/60 px-3 py-2 text-left text-xs font-medium text-slate-200 transition hover:border-pitch/40 hover:bg-surface-elevated"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          history.map((item, i) => (
            <div
              key={i}
              className={`rounded-lg border px-3 py-2.5 text-sm leading-relaxed ${
                item.role === 'user'
                  ? 'ml-8 border-pitch/30 bg-pitch/10 text-white'
                  : item.role === 'error'
                  ? 'mr-4 border-red-500/30 bg-red-500/10 text-red-200'
                  : 'mr-4 border-line bg-surface-elevated text-slate-100'
              }`}
            >
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {item.role === 'user' ? 'You' : item.role === 'error' ? 'Unavailable' : 'Match AI'}
              </div>
              <p className="whitespace-pre-wrap text-xs sm:text-sm">{item.text}</p>
            </div>
          ))
        )}
        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-pitch border-t-transparent" />
            Checking verified match stats...
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitQuestion(question);
        }}
        className="border-t border-line bg-canvas/50 p-3"
      >
        {error && <span className="sr-only">{error}</span>}
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about scores, wickets, run rate..."
            className="input-field py-2 text-sm"
            aria-label="Ask the Match question"
          />
          <button
            type="submit"
            disabled={loading || question.trim().length < 2}
            className="btn-primary shrink-0 px-3.5 py-2"
            aria-label="Submit question"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  );
}

