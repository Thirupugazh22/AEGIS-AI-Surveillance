import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Bell, User, LogOut, ShieldCheck, ChevronDown } from 'lucide-react';
import StatusIndicator from '../common/StatusIndicator';

export default function Topbar({ user, onLogout, systemStatus }) {
  const location = useLocation();
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);

  const getPageTitle = (pathname) => {
    switch (pathname) {
      case '/dashboard':
        return 'Surveillance Dashboard Overview';
      case '/surveillance':
        return 'Live Surveillance Feed & Monitoring';
      case '/weapon-detection':
        return 'AI Weapon Detection Module (YOLOv8)';
      case '/behavior-analysis':
        return 'Human Behavior & Threat Analysis';
      case '/alerts':
        return 'Alert Management & Incident Review';
      case '/history':
        return 'Surveillance Detection History';
      case '/analytics':
        return 'Surveillance Analytics & Metrics';
      case '/settings':
        return 'System & Detection Settings';
      default:
        return 'AI Surveillance Command Center';
    }
  };

  const username = user?.username || 'Operator';
  const userRole = user?.role || 'Administrator';

  return (
    <header className="h-14 bg-slate-950 border-b border-slate-800 px-6 flex items-center justify-between shrink-0 select-none">
      {/* Left Title & Path */}
      <div className="flex items-center gap-3">
        <h2 className="text-sm font-bold text-slate-100 tracking-tight">{getPageTitle(location.pathname)}</h2>
        <span className="text-slate-700">|</span>
        <StatusIndicator status={systemStatus?.status === 'online' ? 'ONLINE' : 'WARNING'} />
      </div>

      {/* Right User & Notification Controls */}
      <div className="flex items-center gap-4">
        {/* Notifications Popover Toggle */}
        <div className="relative">
          <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="p-2 text-slate-400 hover:text-slate-100 hover:bg-slate-900 rounded-lg transition-colors relative"
            title="Notifications"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-1 right-1 h-2 w-2 bg-red-500 rounded-full animate-ping" />
            <span className="absolute top-1 right-1 h-2 w-2 bg-red-500 rounded-full" />
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-2 w-80 bg-slate-900 border border-slate-800 rounded-lg shadow-xl py-2 z-50 text-xs">
              <div className="px-4 py-2 border-b border-slate-800 flex justify-between items-center">
                <span className="font-semibold text-slate-200">System Notifications</span>
                <span className="text-[10px] text-red-400 font-mono font-bold uppercase">3 New</span>
              </div>
              <div className="divide-y divide-slate-800/60 max-h-60 overflow-y-auto">
                <div className="p-3 hover:bg-slate-800/40">
                  <div className="flex justify-between text-red-400 font-medium">
                    <span>Critical Alert: Handgun</span>
                    <span className="text-slate-500 text-[10px]">2m ago</span>
                  </div>
                  <p className="text-slate-400 mt-1">Detected at Camera 03 (Vehicle Checkpoint)</p>
                </div>
                <div className="p-3 hover:bg-slate-800/40">
                  <div className="flex justify-between text-amber-400 font-medium">
                    <span>Warning: Knife Detection</span>
                    <span className="text-slate-500 text-[10px]">15m ago</span>
                  </div>
                  <p className="text-slate-400 mt-1">Camera 02 Perimeter Fence West</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg border border-slate-800 hover:border-slate-700 bg-slate-900/60 transition-colors text-xs"
          >
            <div className="w-6 h-6 rounded-full bg-blue-600/20 border border-blue-500/40 flex items-center justify-center text-blue-400 font-bold">
              {username.charAt(0).toUpperCase()}
            </div>
            <div className="text-left hidden sm:block">
              <div className="font-semibold text-slate-200 leading-tight">{username}</div>
              <div className="text-[10px] text-slate-400 capitalize">{userRole}</div>
            </div>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          </button>

          {showProfileMenu && (
            <div className="absolute right-0 mt-2 w-48 bg-slate-900 border border-slate-800 rounded-lg shadow-xl py-1 z-50 text-xs">
              <div className="px-4 py-2 border-b border-slate-800">
                <p className="font-medium text-slate-200">{username}</p>
                <p className="text-[10px] text-slate-400">{user?.email || 'admin@surveillance.com'}</p>
              </div>

              <div className="px-4 py-2 border-b border-slate-800 text-[11px] text-slate-400 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> Authorized Security Level 1
              </div>

              <button
                onClick={onLogout}
                className="w-full text-left px-4 py-2 text-red-400 hover:bg-red-500/10 flex items-center gap-2 transition-colors"
              >
                <LogOut className="w-3.5 h-3.5" /> Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
