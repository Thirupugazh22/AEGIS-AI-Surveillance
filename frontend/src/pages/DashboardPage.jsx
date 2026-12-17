/**
 * AEGIS – Dashboard Page (Phase 5)
 * ==================================
 * Shows real-session statistics when a session is active.
 * Falls back to a neutral "no session" state when no video has been
 * uploaded yet. Dashboard camera cards display their configured physical feeds.
 */

import React, { useEffect, useState } from 'react';
import {
  Eye, ShieldAlert, Crosshair, Camera, Users,
  ArrowUpRight, Clock, AlertTriangle, Upload,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

import StatCard from '../components/common/StatCard';
import StatusIndicator from '../components/common/StatusIndicator';
import AlertBadge from '../components/common/AlertBadge';
import Disclaimer from '../components/common/Disclaimer';
import { MOCK_CAMERAS } from '../api/mockData';          // cameras stay static
import { useSession } from '../context/SessionContext';

export default function DashboardPage() {
  const navigate = useNavigate();
  const { sessionId, sessionResults, loadSession, loading } = useSession();
  const [failedCameraVideos, setFailedCameraVideos] = useState({});

  const cameraVideos = {
    'cam-01': '/surveillance/my_cctv.mp4',
    'cam-02': '/surveillance/my_cctv2-converted.mp4',
    'cam-03': '/surveillance/my_cctv3-converted.mp4',
  };

  // Refresh results when the dashboard is mounted (in case they're stale)
  useEffect(() => {
    if (sessionId && !sessionResults) {
      loadSession(sessionId);
    }
  }, [sessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Derive real stats from session results ─────────────────────────────
  const hasSession = !!sessionResults;
  const summary = sessionResults?.summary ?? {};
  const recentAlerts = sessionResults?.alerts ?? [];

  // Role counts from tracked_people
  const roleCounts = {};
  (sessionResults?.tracked_people ?? []).forEach((p) => {
    const r = p.role || 'Civilian';
    roleCounts[r] = (roleCounts[r] || 0) + 1;
  });

  const peopleCount  = summary.people_count ?? 0;
  const weaponCount  = summary.weapon_count ?? 0;
  const alertCount   = summary.alert_count  ?? 0;

  // Camera counts still from mock (physical cameras, not uploaded feed)
  const activeCameras = MOCK_CAMERAS.filter((c) => c.status === 'online').length;
  const totalCameras  = MOCK_CAMERAS.length;

  return (
    <div className="space-y-6 max-w-7xl mx-auto">

      {/* ── Session banner ── */}
      {!hasSession && (
        <div className="bg-blue-500/10 border border-blue-500/30 p-4 rounded-lg flex flex-wrap items-center justify-between gap-3 text-xs text-blue-300">
          <div className="flex items-center gap-2">
            <Upload className="w-4 h-4 shrink-0" />
            <span>No active analysis session. Upload a CCTV video on the
              <button
                onClick={() => navigate('/surveillance')}
                className="ml-1 underline hover:text-blue-200 font-semibold"
              >
                Live Surveillance
              </button>{' '}
              page to populate real statistics.
            </span>
          </div>
        </div>
      )}

      {hasSession && (
        <div className="bg-emerald-500/10 border border-emerald-500/30 p-3 rounded-lg text-xs text-emerald-300 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          Active session: <span className="font-mono ml-1">{sessionId}</span>
          <span className="ml-auto text-emerald-400 font-semibold">{sessionResults?.status}</span>
        </div>
      )}

      {/* ── Top Statistics Grid ── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="People Detected"
          value={hasSession ? peopleCount : '—'}
          subtext={hasSession ? 'Unique Tracked IDs' : 'No session'}
          icon={Users}
          color="purple"
        />
        <StatCard
          title="Weapons Detected"
          value={hasSession ? weaponCount : '—'}
          subtext={hasSession ? 'Confirmed by YOLOv8' : 'No session'}
          icon={Crosshair}
          color="red"
        />
        <StatCard
          title="Today's Alerts"
          value={hasSession ? alertCount : '—'}
          subtext={hasSession ? 'Critical & High' : 'No session'}
          icon={ShieldAlert}
          color="amber"
        />
        <StatCard
          title="Active Cameras"
          value={`${activeCameras}/${totalCameras}`}
          subtext="Physical Feeds"
          icon={Camera}
          color="emerald"
        />
        <StatCard
          title="Total Events"
          value={hasSession ? (summary.event_count ?? 0) : '—'}
          subtext={hasSession ? 'Behaviour Events' : 'No session'}
          icon={Eye}
          color="blue"
        />
      </div>

      {/* ── Role breakdown (only when session active) ── */}
      {hasSession && Object.keys(roleCounts).length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-4">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider mb-3">
            Role Distribution — Session
          </h3>
          <div className="flex flex-wrap gap-3">
            {Object.entries(roleCounts).map(([role, count]) => (
              <div
                key={role}
                className="px-3 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs"
              >
                <span className="font-semibold text-slate-200">{role}</span>
                <span className="ml-2 font-bold text-blue-400">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Main Grid: Live Surveillance Overview + Recent Alerts ── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Physical camera feeds; these remain independent of session analysis. */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <Camera className="w-4 h-4 text-blue-400" />
              Live Surveillance Overview
            </h3>
            <button
              onClick={() => navigate('/surveillance')}
              className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 font-medium transition-colors"
            >
              View All Feeds <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {MOCK_CAMERAS.slice(0, 4).map((cam) => (
              <div
                key={cam.id}
                onClick={() => navigate('/surveillance')}
                className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden group hover:border-slate-700 transition-all cursor-pointer shadow-sm"
              >
                <div className="relative aspect-video bg-slate-950 overflow-hidden">
                  {cameraVideos[cam.id] && !failedCameraVideos[cam.id] ? (
                    <video
                      src={cameraVideos[cam.id]}
                      autoPlay
                      muted
                      loop
                      playsInline
                      onError={() => setFailedCameraVideos((failed) => ({ ...failed, [cam.id]: true }))}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300 opacity-90 group-hover:opacity-100"
                    />
                  ) : cameraVideos[cam.id] ? (
                    <div className="w-full h-full flex flex-col items-center justify-center text-slate-500 space-y-2">
                      <Camera className="w-8 h-8 opacity-50" />
                      <span className="text-xs font-mono">Video unavailable</span>
                    </div>
                  ) : cam.streamUrl ? (
                    <img
                      src={cam.streamUrl}
                      alt={cam.name}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300 opacity-90 group-hover:opacity-100"
                    />
                  ) : (
                    <div className="w-full h-full flex flex-col items-center justify-center text-slate-600 space-y-2">
                      <Camera className="w-8 h-8 opacity-40" />
                      <span className="text-xs font-mono">No Signal</span>
                    </div>
                  )}
                  <div className="absolute top-2 left-2 right-2 flex items-center justify-between">
                    <StatusIndicator status={cam.detectionStatus} />
                    <span className="bg-black/60 backdrop-blur-md px-2 py-0.5 rounded text-[10px] font-mono text-slate-300 border border-white/10">
                      {cam.fps} FPS | {cam.resolution}
                    </span>
                  </div>
                  {cam.hasWeapon && (
                    <div className="absolute bottom-2 left-2 bg-red-600/90 backdrop-blur-md text-white px-2 py-1 rounded text-[10px] font-bold flex items-center gap-1 uppercase tracking-wider animate-pulse">
                      <AlertTriangle className="w-3 h-3" /> Weapon Flagged
                    </div>
                  )}
                </div>
                <div className="p-3 bg-slate-900 flex items-center justify-between border-t border-slate-800">
                  <div>
                    <h4 className="text-xs font-bold text-slate-200 line-clamp-1">{cam.name}</h4>
                    <p className="text-[11px] text-slate-500">{cam.location}</p>
                  </div>
                  <div className="text-right text-[11px] text-slate-400 font-mono">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3 text-slate-500" /> {cam.lastDetection}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Alerts Panel */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-red-400" />
              Recent Alerts
            </h3>
            <button
              onClick={() => navigate('/alerts')}
              className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 font-medium transition-colors"
            >
              All Alerts ({recentAlerts.length})
            </button>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
            {loading && (
              <div className="text-center text-xs text-slate-500 py-4">Loading session data…</div>
            )}

            {!loading && recentAlerts.length === 0 && (
              <div className="text-center text-xs text-slate-500 py-4">
                {hasSession ? 'No alerts generated for this session.' : 'Upload a CCTV video to see real alerts.'}
              </div>
            )}

            {recentAlerts.slice(0, 4).map((alert) => (
              <div
                key={alert.id}
                onClick={() => navigate('/alerts')}
                className="p-3 bg-slate-950/60 border border-slate-800/80 rounded-lg hover:border-slate-700 transition-colors cursor-pointer space-y-2 group"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <AlertBadge severity={alert.severity} />
                    <span className="text-xs font-bold text-slate-200 group-hover:text-blue-400 transition-colors">
                      {alert.weapon && alert.weapon !== 'None'
                        ? `${alert.weapon} detected`
                        : alert.event}
                    </span>
                  </div>
                  <span className="text-[10px] text-slate-500 font-mono">
                    {alert.timestamp}
                  </span>
                </div>

                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span>{alert.camera}</span>
                  {alert.confidence > 0 && (
                    <span className="font-mono text-red-400 font-semibold">
                      Conf: {Math.round(alert.confidence * 100)}%
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <Disclaimer />
    </div>
  );
}
