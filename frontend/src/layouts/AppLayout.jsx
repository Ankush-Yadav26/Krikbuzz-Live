import React from 'react';
import { Outlet } from 'react-router-dom';
import Navbar from '../components/Navbar';

export default function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <Navbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        <Outlet />
      </main>
      <footer className="border-t border-line bg-canvas/80 py-5 text-center text-xs text-slate-500">
        Krikbuzz Live · Real-time cricket match centre powered by FastAPI, WebSockets, PostgreSQL &amp; Groq AI
      </footer>
    </div>
  );
}

