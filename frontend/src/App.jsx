import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import AppLayout from './layouts/AppLayout';
import AdminDashboardPage from './pages/AdminDashboardPage';
import DashboardPage from './pages/DashboardPage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import MatchCentrePage from './pages/MatchCentrePage';
import SignupPage from './pages/SignupPage';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <Routes>
            {/* Public & Fan Shell */}
            <Route element={<AppLayout />}>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />

              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />

              {/* Live Match Centre & Focused Fan Views */}
              <Route path="/matches/:id" element={<MatchCentrePage initialSection="all" />} />
              <Route
                path="/matches/:id/commentary"
                element={<MatchCentrePage initialSection="commentary" />}
              />
              <Route
                path="/matches/:id/predictions"
                element={<MatchCentrePage initialSection="predictions" />}
              />
              <Route
                path="/matches/:id/leaderboard"
                element={<MatchCentrePage initialSection="leaderboard" />}
              />
              <Route
                path="/matches/:id/chat"
                element={<MatchCentrePage initialSection="chat" />}
              />
              <Route
                path="/matches/:id/ask"
                element={<MatchCentrePage initialSection="ask" />}
              />
            </Route>

            {/* Admin-Only Separate Console */}
            <Route
              path="/admin"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="overview" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/simulator"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="simulator" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/matches"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="matches" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/users"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="users" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/chats"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="chats" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/predictions"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminDashboardPage defaultTab="predictions" />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

