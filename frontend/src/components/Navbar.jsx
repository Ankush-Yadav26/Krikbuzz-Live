import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  LayoutDashboard,
  LogOut,
  Menu,
  Radio,
  ShieldCheck,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    setMobileOpen(false);
    navigate('/');
  };

  const navLinkClass = ({ isActive }) =>
    `inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
      isActive
        ? 'bg-surface-elevated text-white'
        : 'text-slate-300 hover:bg-surface-elevated/60 hover:text-white'
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-canvas/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link
          to={isAuthenticated ? (isAdmin ? '/admin' : '/dashboard') : '/'}
          className="flex items-center gap-2.5 focus:outline-none"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-pitch text-slate-950 shadow-sm">
            <Activity className="h-5 w-5 stroke-[2.5]" />
          </div>
          <div className="leading-none">
            <span className="text-base font-extrabold tracking-tight text-white">
              Krikbuzz<span className="text-pitch">Live</span>
            </span>
            <p className="text-[10px] font-medium uppercase tracking-widest text-slate-400">
              Match Centre
            </p>
          </div>
        </Link>

        {/* Desktop nav */}
        <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
          <NavLink to="/matches/demo" className={navLinkClass}>
            <Radio className="h-4 w-4 text-red-400" />
            Live Demo
          </NavLink>
          {isAuthenticated && (
            <NavLink to="/dashboard" className={navLinkClass}>
              <LayoutDashboard className="h-4 w-4" />
              Dashboard
            </NavLink>
          )}
          {isAdmin && (
            <NavLink to="/admin" className={navLinkClass}>
              <ShieldCheck className="h-4 w-4 text-pitch" />
              Admin
            </NavLink>
          )}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          {isAuthenticated ? (
            <>
              <div className="flex items-center gap-2.5 rounded-lg border border-line bg-surface px-3 py-1.5">
                <div className="flex h-6 w-6 items-center justify-center rounded-full bg-pitch/20 text-xs font-bold text-pitch-light">
                  {user?.name?.[0]?.toUpperCase() || 'U'}
                </div>
                <div className="text-xs leading-tight">
                  <div className="font-semibold text-slate-100">{user?.name}</div>
                  <div className="uppercase tracking-wider text-slate-400">{user?.role}</div>
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                <LogOut className="h-3.5 w-3.5" />
                Log out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-secondary px-3.5 py-1.5 text-sm">
                Log in
              </Link>
              <Link to="/signup" className="btn-primary px-3.5 py-1.5 text-sm">
                Sign up
              </Link>
            </>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          type="button"
          className="inline-flex items-center justify-center rounded-lg border border-line p-2 text-slate-200 hover:bg-surface-elevated md:hidden"
          onClick={() => setMobileOpen((v) => !v)}
          aria-label="Toggle navigation menu"
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="border-t border-line bg-surface px-4 py-3 md:hidden">
          <div className="flex flex-col gap-1">
            <NavLink to="/matches/demo" className={navLinkClass} onClick={() => setMobileOpen(false)}>
              <Radio className="h-4 w-4 text-red-400" />
              Live Demo Match
            </NavLink>
            {isAuthenticated && (
              <NavLink to="/dashboard" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                <LayoutDashboard className="h-4 w-4" />
                Fan Dashboard
              </NavLink>
            )}
            {isAdmin && (
              <NavLink to="/admin" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                <ShieldCheck className="h-4 w-4 text-pitch" />
                Admin Dashboard
              </NavLink>
            )}
            <div className="my-2 border-t border-line" />
            {isAuthenticated ? (
              <div className="flex items-center justify-between px-2 py-1">
                <div>
                  <p className="text-sm font-semibold text-white">{user?.name}</p>
                  <p className="text-xs uppercase tracking-wider text-slate-400">{user?.role}</p>
                </div>
                <button type="button" onClick={handleLogout} className="btn-secondary px-3 py-1.5 text-xs">
                  <LogOut className="h-3.5 w-3.5" />
                  Log out
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-2 pt-1">
                <Link to="/login" className="btn-secondary" onClick={() => setMobileOpen(false)}>
                  Log in
                </Link>
                <Link to="/signup" className="btn-primary" onClick={() => setMobileOpen(false)}>
                  Sign up
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}

