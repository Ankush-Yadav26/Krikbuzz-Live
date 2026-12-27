import { useCallback, useEffect, useRef, useState } from 'react';
import { buildWebSocketUrl, getApiErrorMessage, matchApi } from '../services/api';

/**
 * Custom hook that loads full scorecard, chat, and leaderboard for a match
 * and maintains a resilient native WebSocket connection with automatic reconnect
 * and exact `since=<lastSeq>` replay so no balls are ever missed or duplicated.
 */
export function useLiveMatch(matchId) {
  const [scorecard, setScorecard] = useState(null);
  const [balls, setBalls] = useState([]);
  const [chats, setChats] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [wsStatus, setWsStatus] = useState('connecting'); // connecting | live | reconnecting | offline
  const [bannerNotice, setBannerNotice] = useState(null);

  const lastSeqRef = useRef(0);
  const wsRef = useRef(null);
  const reconnectTimerRef = useRef(null);
  const retryDelayRef = useRef(1000);
  const mountedRef = useRef(true);

  const fetchScorecard = useCallback(async () => {
    try {
      const data = await matchApi.scorecard(matchId);
      if (!mountedRef.current) return null;
      setScorecard(data);
      const feed = data.ball_feed || [];
      if (feed.length > 0) {
        setBalls((prev) => {
          const prevBySeq = new Map(prev.map((b) => [b.seq, b]));
          const merged = feed.map((b) => {
            const old = prevBySeq.get(b.seq);
            if (old && old.commentary && !b.commentary) {
              return { ...b, commentary: old.commentary, commentary_status: old.commentary_status };
            }
            return b;
          });
          // Retain any live WS balls newer than the HTTP snapshot
          for (const old of prev) {
            if (!merged.some((b) => b.seq === old.seq)) {
              merged.push(old);
            }
          }
          return merged.sort((a, b) => b.seq - a.seq).slice(0, 100);
        });
        const maxSeq = Math.max(...feed.map((b) => b.seq || 0), data.score?.last_seq || 0);
        lastSeqRef.current = Math.max(lastSeqRef.current, maxSeq);
      } else {
        lastSeqRef.current = Math.max(lastSeqRef.current, data.score?.last_seq || 0);
      }
      setError(null);
      return data;
    } catch (err) {
      if (mountedRef.current) {
        setError(getApiErrorMessage(err, 'Failed to load live match data.'));
      }
      return null;
    }
  }, [matchId]);

  const fetchLeaderboard = useCallback(async () => {
    try {
      const data = await matchApi.leaderboard(matchId);
      if (mountedRef.current) setLeaderboard(data.leaderboard || []);
    } catch {
      // silent refresh failure
    }
  }, [matchId]);

  const fetchChats = useCallback(async () => {
    try {
      const data = await matchApi.chats(matchId);
      if (mountedRef.current) setChats(data.messages || []);
    } catch {
      // silent refresh failure
    }
  }, [matchId]);

  const refreshAll = useCallback(async () => {
    await Promise.all([fetchScorecard(), fetchLeaderboard(), fetchChats()]);
  }, [fetchScorecard, fetchLeaderboard, fetchChats]);

  useEffect(() => {
    mountedRef.current = true;
    lastSeqRef.current = 0;
    setLoading(true);
    setError(null);
    setBalls([]);
    setChats([]);
    setLeaderboard([]);
    setBannerNotice(null);

    let cancelled = false;

    function connectWs() {
      if (cancelled || !mountedRef.current) return;
      const since = lastSeqRef.current;
      setWsStatus((prev) => (prev === 'live' ? 'reconnecting' : 'connecting'));

      const socket = new WebSocket(buildWebSocketUrl(matchId, since));
      wsRef.current = socket;

      socket.onopen = () => {
        if (!mountedRef.current || cancelled) return;
        retryDelayRef.current = 1000;
        setWsStatus('live');
      };

      socket.onmessage = (event) => {
        if (!mountedRef.current || cancelled) return;
        let msg;
        try {
          msg = JSON.parse(event.data);
        } catch {
          return;
        }

        if (msg.type === 'ball') {
          const seq = Number(msg.seq || 0);
          if (seq > lastSeqRef.current) {
            lastSeqRef.current = seq;
          }
          setBalls((prev) => {
            if (prev.some((b) => b.seq === seq)) return prev;
            return [msg, ...prev].sort((a, b) => b.seq - a.seq).slice(0, 100);
          });
          // Keep live score snapshot immediately synchronized
          if (msg.score) {
            setScorecard((prev) =>
              prev
                ? {
                    ...prev,
                    score: msg.score,
                    recent_balls: [...(prev.recent_balls || []).filter((b) => b.seq !== seq), msg]
                      .sort((a, b) => a.seq - b.seq)
                      .slice(-18),
                  }
                : prev
            );
          }
          // Lightly refresh full batting/bowling scorecard on each delivery
          fetchScorecard();
        } else if (msg.type === 'commentary') {
          setBalls((prev) =>
            prev.map((b) =>
              b.seq === msg.seq || b.id === msg.ball_id
                ? {
                    ...b,
                    commentary: msg.commentary,
                    commentary_status: msg.commentary_status || 'generated',
                  }
                : b
            )
          );
        } else if (msg.type === 'chat') {
          setChats((prev) => {
            if (prev.some((c) => c.id === msg.id)) return prev;
            return [...prev.slice(-120), msg];
          });
        } else if (msg.type === 'leaderboard') {
          setLeaderboard(msg.leaderboard || []);
        } else if (msg.type === 'innings_change' || msg.type === 'match_loop' || msg.type === 'match_completed') {
          setBannerNotice(msg.message || 'Match state updated.');
          fetchScorecard();
          fetchLeaderboard();
          setTimeout(() => {
            if (mountedRef.current) setBannerNotice(null);
          }, 8000);
        }
      };

      socket.onerror = () => {
        if (!mountedRef.current || cancelled) return;
        setWsStatus('reconnecting');
      };

      socket.onclose = () => {
        if (!mountedRef.current || cancelled) return;
        setWsStatus('reconnecting');
        const delay = retryDelayRef.current;
        retryDelayRef.current = Math.min(delay * 1.5, 10000);
        reconnectTimerRef.current = setTimeout(connectWs, delay);
      };
    }

    async function bootstrap() {
      await Promise.all([fetchScorecard(), fetchLeaderboard(), fetchChats()]);
      if (!cancelled && mountedRef.current) {
        setLoading(false);
        connectWs();
      }
    }

    bootstrap();

    return () => {
      cancelled = true;
      mountedRef.current = false;
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, [matchId, fetchScorecard, fetchLeaderboard, fetchChats]);

  return {
    scorecard,
    balls,
    chats,
    leaderboard,
    loading,
    error,
    wsStatus,
    bannerNotice,
    refreshAll,
    refreshLeaderboard: fetchLeaderboard,
    refreshChats: fetchChats,
    lastSeq: lastSeqRef.current,
  };
}

