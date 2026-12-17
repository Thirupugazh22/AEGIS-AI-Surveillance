import React from 'react';

export default function Dashboard({ user, onLogout }) {
  const username = user?.username || 'User';

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-6 space-y-4 text-center">
      <div className="text-2xl font-semibold text-slate-100">
        Welcome {username}
      </div>

      <div className="text-base text-emerald-400 font-medium">
        System Status : Online
      </div>

      <div className="text-sm text-slate-400">
        Backend Connected
      </div>

      <div className="pt-6">
        <button
          onClick={onLogout}
          className="text-xs text-slate-400 hover:text-slate-200 border border-slate-700 rounded px-4 py-1.5 transition-colors"
        >
          Sign Out
        </button>
      </div>
    </div>
  );
}
