import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import ProtectedRoute from '../components/ProtectedRoute';
import ScoreboardHeader from '../components/ScoreboardHeader';
import PredictionPanel from '../components/PredictionPanel';
import FanChatPanel from '../components/FanChatPanel';
import LoginPage from '../pages/LoginPage';
import { authApi, matchApi } from '../services/api';

vi.mock('../services/api', async () => {
  const actual = await vi.importActual('../services/api');
  return {
    ...actual,
    authApi: {
      login: vi.fn(),
      signup: vi.fn(),
      me: vi.fn(),
    },
    matchApi: {
      ...actual.matchApi,
      predictionsMe: vi.fn(),
      submitPrediction: vi.fn(),
      sendChat: vi.fn(),
    },
  };
});

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
});

function renderWithProviders(ui, { route = '/' } = {}) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>
        <ToastProvider>{ui}</ToastProvider>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe('Krikbuzz Live Frontend', () => {
  it('renders live scoreboard metrics accurately', () => {
    const mockScorecard = {
      match: {
        id: 'demo',
        match_name: 'Demo T20',
        venue: 'Krikbuzz Arena',
        status: 'live',
        total_overs: 20,
      },
      score: {
        batting_team: 'India XI',
        bowling_team: 'Australia XI',
        display_innings: 1,
        runs: 142,
        wickets: 3,
        overs: '15.2',
        run_rate: 9.26,
        target: 180,
        required_run_rate: 8.14,
      },
      current_batters: [{ name: 'V. Kohli', runs: 64, balls: 38 }],
      current_bowler: { name: 'P. Cummins', wickets: 2, runs: 28, overs: '3.2' },
      recent_balls: [{ seq: 1, runs: 4, event_label: '4', over_notation: '15.1' }],
    };

    renderWithProviders(<ScoreboardHeader scorecard={mockScorecard} wsStatus="live" />);
    expect(screen.getByTestId('live-score')).toHaveTextContent('142/3');
    expect(screen.getByText(/India XI/)).toBeInTheDocument();
    expect(screen.getByText(/V. Kohli/)).toBeInTheDocument();
    expect(screen.getByText(/Live WS/)).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected route to login', async () => {
    renderWithProviders(
      <Routes>
        <Route path="/login" element={<div>Login Screen</div>} />
        <Route
          path="/admin"
          element={
            <ProtectedRoute requireAdmin>
              <div>Secret Admin</div>
            </ProtectedRoute>
          }
        />
      </Routes>,
      { route: '/admin' }
    );
    await waitFor(() => {
      expect(screen.getByText('Login Screen')).toBeInTheDocument();
    });
  });

  it('blocks fan users from admin protected route', async () => {
    localStorage.setItem('krikbuzz_token', 'fake-fan-token');
    localStorage.setItem(
      'krikbuzz_user',
      JSON.stringify({ id: 2, name: 'Fan User', email: 'fan@example.com', role: 'fan' })
    );
    authApi.me.mockResolvedValue({ id: 2, name: 'Fan User', email: 'fan@example.com', role: 'fan' });

    renderWithProviders(
      <Routes>
        <Route path="/dashboard" element={<div>Fan Dashboard</div>} />
        <Route
          path="/admin"
          element={
            <ProtectedRoute requireAdmin>
              <div>Secret Admin</div>
            </ProtectedRoute>
          }
        />
      </Routes>,
      { route: '/admin' }
    );
    await waitFor(() => {
      expect(screen.getByText('Fan Dashboard')).toBeInTheDocument();
    });
    expect(screen.queryByText('Secret Admin')).not.toBeInTheDocument();
  });

  it('submits login form and authenticates', async () => {
    authApi.login.mockResolvedValue({
      token: 'jwt-token-123',
      user: { id: 1, name: 'Cricket Fan', email: 'fan@example.com', role: 'fan' },
    });

    const user = userEvent.setup();
    renderWithProviders(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<div>Welcome Dashboard</div>} />
      </Routes>,
      { route: '/login' }
    );

    await user.type(screen.getByLabelText(/email address/i), 'fan@example.com');
    await user.type(screen.getByLabelText(/password/i), 'password123');
    await user.click(screen.getByRole('button', { name: /log in/i }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith({
        email: 'fan@example.com',
        password: 'password123',
      });
    });
  });

  it('submits prediction for next open over', async () => {
    localStorage.setItem('krikbuzz_token', 'fake-token');
    localStorage.setItem(
      'krikbuzz_user',
      JSON.stringify({ id: 1, name: 'Fan One', email: 'fan@example.com', role: 'fan' })
    );
    authApi.me.mockResolvedValue({ id: 1, name: 'Fan One', email: 'fan@example.com', role: 'fan' });
    matchApi.predictionsMe.mockResolvedValue({ predictions: [] });
    matchApi.submitPrediction.mockResolvedValue({
      prediction: {
        id: 10,
        innings: 1,
        over_number: 5,
        bucket: '11+',
        is_scored: false,
      },
    });

    const user = userEvent.setup();
    renderWithProviders(
      <PredictionPanel
        matchId="demo"
        score={{ innings: 1, display_innings: 1, current_over: 3, next_open_over: 5 }}
      />
    );

    await waitFor(() => expect(matchApi.predictionsMe).toHaveBeenCalled());
    await user.click(screen.getByRole('button', { name: /11\+/i }));
    await user.click(screen.getByRole('button', { name: /lock prediction/i }));

    await waitFor(() => {
      expect(matchApi.submitPrediction).toHaveBeenCalledWith('demo', {
        innings: 1,
        over: 5,
        bucket: '11+',
      });
    });
  });

  it('sends chat message and displays moderation block error', async () => {
    localStorage.setItem('krikbuzz_token', 'fake-token');
    localStorage.setItem(
      'krikbuzz_user',
      JSON.stringify({ id: 1, name: 'Fan One', email: 'fan@example.com', role: 'fan' })
    );
    authApi.me.mockResolvedValue({ id: 1, name: 'Fan One', email: 'fan@example.com', role: 'fan' });
    matchApi.sendChat.mockRejectedValue({
      response: { status: 422, data: { detail: 'Message blocked by AI moderation: Abusive language' } },
    });

    const user = userEvent.setup();
    renderWithProviders(<FanChatPanel matchId="demo" chats={[]} />);

    await waitFor(() => expect(screen.getByLabelText(/chat message/i)).toBeInTheDocument());
    await user.type(screen.getByLabelText(/chat message/i), 'bad message');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/blocked by AI moderation/i);
    });
  });
});

