import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('krikbuzz_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    if (status === 401 && !error.config?.url?.includes('/api/auth/login')) {
      localStorage.removeItem('krikbuzz_token');
      localStorage.removeItem('krikbuzz_user');
      window.dispatchEvent(new Event('krikbuzz:unauthorized'));
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail[0]?.msg || fallback;
  }
  if (err?.message) return err.message;
  return fallback;
}

export function buildWebSocketUrl(matchId, since = 0) {
  const explicitBase = import.meta.env.VITE_WS_BASE_URL;
  if (explicitBase) {
    const clean = explicitBase.replace(/\/$/, '');
    return `${clean}/ws?matchId=${encodeURIComponent(matchId)}&since=${encodeURIComponent(since)}`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/ws?matchId=${encodeURIComponent(matchId)}&since=${encodeURIComponent(since)}`;
}

// Endpoint wrappers
export const authApi = {
  signup: (payload) => api.post('/api/auth/signup', payload).then((r) => r.data),
  login: (payload) => api.post('/api/auth/login', payload).then((r) => r.data),
  me: () => api.get('/api/auth/me').then((r) => r.data),
};

export const matchApi = {
  list: () => api.get('/api/matches').then((r) => r.data),
  get: (id) => api.get(`/api/matches/${encodeURIComponent(id)}`).then((r) => r.data),
  scorecard: (id) => api.get(`/api/matches/${encodeURIComponent(id)}/scorecard`).then((r) => r.data),
  balls: (id, since = 0) =>
    api.get(`/api/matches/${encodeURIComponent(id)}/balls`, { params: { since } }).then((r) => r.data),
  predictionsMe: (id) =>
    api.get(`/api/matches/${encodeURIComponent(id)}/predictions/me`).then((r) => r.data),
  submitPrediction: (id, payload) =>
    api.post(`/api/matches/${encodeURIComponent(id)}/predictions`, payload).then((r) => r.data),
  leaderboard: (id) =>
    api.get(`/api/matches/${encodeURIComponent(id)}/leaderboard`).then((r) => r.data),
  chats: (id) => api.get(`/api/matches/${encodeURIComponent(id)}/chat`).then((r) => r.data),
  sendChat: (id, text) =>
    api.post(`/api/matches/${encodeURIComponent(id)}/chat`, { text }).then((r) => r.data),
  ask: (id, question) =>
    api.post(`/api/matches/${encodeURIComponent(id)}/ask`, { question }).then((r) => r.data),
  simulate: (id, action = 'start') =>
    api.post(`/api/matches/${encodeURIComponent(id)}/simulate`, { action }).then((r) => r.data),
};

export const adminApi = {
  stats: () => api.get('/api/admin/stats').then((r) => r.data),
  users: () => api.get('/api/admin/users').then((r) => r.data),
  chats: (status) =>
    api.get('/api/admin/chats', { params: status ? { status } : {} }).then((r) => r.data),
  predictions: () => api.get('/api/admin/predictions').then((r) => r.data),
  updateMatch: (id, payload) =>
    api.put(`/api/admin/matches/${encodeURIComponent(id)}`, payload).then((r) => r.data),
  simulatorStatus: () => api.get('/api/admin/simulator/status').then((r) => r.data),
};

