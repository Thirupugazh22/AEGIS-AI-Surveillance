import React from 'react';
import Sidebar from './Sidebar';
import Topbar from './Topbar';

export default function Layout({ children, user, onLogout, systemStatus }) {
  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* Persistent Sidebar */}
      <Sidebar systemStatus={systemStatus} />

      {/* Main Content Workspace */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {/* Topbar Navigation */}
        <Topbar user={user} onLogout={onLogout} systemStatus={systemStatus} />

        {/* Page View Body */}
        <main className="flex-1 overflow-y-auto p-6 bg-slate-950/80">
          {children}
        </main>
      </div>
    </div>
  );
}
