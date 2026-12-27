import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { MessageSquare, Send, Shield } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getApiErrorMessage, matchApi } from '../services/api';
import { formatTime } from '../utils/format';

export default function FanChatPanel({ matchId, chats = [], onSent }) {
  const { isAuthenticated, user } = useAuth();
  const toast = useToast();
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (typeof bottomRef.current?.scrollIntoView === 'function') {
      bottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [chats.length]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const cleaned = text.trim();
    if (!cleaned || sending) return;
    setSending(true);
    setChatError(null);
    try {
      await matchApi.sendChat(matchId, cleaned);
      setText('');
      if (onSent) onSent();
    } catch (err) {
      const msg = getApiErrorMessage(err, 'Failed to send message.');
      setChatError(msg);
      toast.error(msg);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="card flex h-[480px] flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-4 py-3">
        <h3 className="flex items-center gap-2 text-sm font-bold text-white">
          <MessageSquare className="h-4 w-4 text-pitch" />
          Live Fan Chat
        </h3>
        <span className="inline-flex items-center gap-1 rounded-full border border-line bg-surface-elevated px-2 py-0.5 text-[10px] font-medium text-slate-300">
          <Shield className="h-3 w-3 text-pitch" />
          AI Moderated
        </span>
      </div>

      <div className="flex-1 space-y-2.5 overflow-y-auto p-4">
        {chats.length === 0 ? (
          <div className="flex h-full items-center justify-center text-center">
            <div>
              <p className="text-sm font-medium text-slate-300">No messages yet</p>
              <p className="mt-1 text-xs text-slate-500">Be the first to cheer in the match chat.</p>
            </div>
          </div>
        ) : (
          chats.map((msg) => {
            const mine = user && msg.user_id === user.id;
            return (
              <div
                key={msg.id}
                className={`rounded-lg border px-3 py-2 text-xs ${
                  mine
                    ? 'ml-6 border-pitch/30 bg-pitch/10 text-slate-100'
                    : 'mr-6 border-line bg-surface-elevated/60 text-slate-200'
                }`}
              >
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="font-semibold text-white">
                    {msg.user_name}
                    {msg.user_role === 'admin' && (
                      <span className="ml-1.5 rounded bg-amber-500/20 px-1 py-0.5 text-[9px] font-bold uppercase text-amber-300">
                        Admin
                      </span>
                    )}
                  </span>
                  <span className="font-mono text-[10px] text-slate-400">
                    {formatTime(msg.created_at)}
                  </span>
                </div>
                <p className="break-words text-sm leading-snug text-slate-100">{msg.text}</p>
              </div>
            );
          })
        )}
        <div ref={bottomRef} />
      </div>

      <div className="border-t border-line bg-canvas/50 p-3">
        {chatError && (
          <p className="mb-2 rounded-md border border-red-500/30 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-200" role="alert">
            {chatError}
          </p>
        )}
        {!isAuthenticated ? (
          <div className="flex items-center justify-between gap-2 text-xs text-slate-400">
            <span>Sign in to join the live chat.</span>
            <Link to="/login" className="btn-primary px-3 py-1.5 text-xs">
              Log in
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex items-center gap-2">
            <input
              type="text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Say something about the match..."
              maxLength={500}
              className="input-field py-2 text-sm"
              aria-label="Chat message"
            />
            <button
              type="submit"
              disabled={sending || !text.trim()}
              className="btn-primary shrink-0 px-3.5 py-2"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        )}
        <p className="mt-1.5 text-[10px] text-slate-500">
          Limit: 5 messages per 10s. Abusive messages are blocked automatically (HTTP 422).
        </p>
      </div>
    </div>
  );
}

