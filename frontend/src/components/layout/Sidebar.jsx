import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Video,
  Crosshair,
  Activity,
  Bell,
  History,
  BarChart3,
  Settings,
  Shield,
  Cpu,
  Database,
  Server,
  Radio
} from 'lucide-react';

export default function Sidebar({ systemStatus }) {
  const navItems = [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Live Surveillance', path: '/surveillance', icon: Video },
    { label: 'Weapon Detection', path: '/weapon-detection', icon: Crosshair },
    { label: 'Behavior Analysis', path: '/behavior-analysis', icon: Activity },
    { label: 'Alerts', path: '/alerts', icon: Bell, badge: 3 },
    { label: 'Detection History', path: '/history', icon: History },
    { label: 'Analytics', path: '/analytics', icon: BarChart3 },
    { label: 'Settings', path: '/settings', icon: Settings },
  ];

  const apiConnected = systemStatus?.status === 'online';
  const dbConnected = systemStatus?.database === 'connected';

  return (
    <aside className="w-64 bg-slate-950 border-r border-slate-800 flex flex-col h-screen shrink-0 select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-slate-800/80 flex items-center gap-3">
        <div className="p-2 bg-blue-600/10 border border-blue-500/30 rounded-lg text-blue-400">
          <Shield className="w-6 h-6" />
        </div>
        <div>
          <h1 className="font-bold text-slate-100 text-sm tracking-tight leading-tight">AEGIS SURVEILLANCE</h1>
          <p className="text-[11px] text-slate-400 font-medium">AI Command Center</p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <p className="px-3 text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">Main Navigation</p>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600/15 text-blue-400 border border-blue-500/30 font-semibold'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`
              }
            >
              <div className="flex items-center gap-3">
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </div>
              {item.badge && (
                <span className="px-1.5 py-0.5 text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30 rounded-full">
                  {item.badge}
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Bottom System Status Widget */}
      <div className="p-3 border-t border-slate-800/80 bg-slate-900/50">
        <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center justify-between">
          <span>System Diagnostics</span>
          <Radio className="w-3 h-3 text-emerald-400 animate-pulse" />
        </p>

        <div className="space-y-1.5 text-[11px] font-mono">
          <div className="flex items-center justify-between text-slate-300">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Cpu className="w-3 h-3 text-blue-400" /> AI Engine
            </span>
            <span className="text-emerald-400 font-semibold">Online (RTX 2050)</span>
          </div>

          <div className="flex items-center justify-between text-slate-300">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Server className="w-3 h-3 text-purple-400" /> API Server
            </span>
            <span className={apiConnected ? 'text-emerald-400' : 'text-amber-400'}>
              {apiConnected ? 'Connected' : 'Offline'}
            </span>
          </div>

          <div className="flex items-center justify-between text-slate-300">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Shield className="w-3 h-3 text-amber-400" /> Model
            </span>
            <span className="text-slate-200">YOLOv8n</span>
          </div>

          <div className="flex items-center justify-between text-slate-300">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Database className="w-3 h-3 text-cyan-400" /> Database
            </span>
            <span className={dbConnected ? 'text-emerald-400' : 'text-amber-400'}>
              {dbConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
