/**
 * AEGIS – Live Surveillance Page (Phase 5)
 * ==========================================
 * Left panel: upload a CCTV video and monitor processing progress.
 * Right/main area: once a session is complete, plays back the annotated
 * processed video served by the backend StaticFiles mount (/uploads/processed/).
 */

import React, { useEffect } from 'react';
import {
  Video, Camera, AlertTriangle, ShieldCheck,
  RefreshCw, Play, Layers,
} from 'lucide-react';
import Disclaimer from '../components/common/Disclaimer';
import ConfidenceBar from '../components/common/ConfidenceBar';
import VideoUploadPanel from '../components/session/VideoUploadPanel';
import IncidentConfirmationCard from '../components/session/IncidentConfirmationCard';
import { useSession } from '../context/SessionContext';
import { buildVideoUrl } from '../api/sessionApi';

export default function SurveillancePage() {
  const { sessionId, sessionResults, loadSession, loading } = useSession();

  // Reload results whenever we navigate to this page
  useEffect(() => {
    if (sessionId && !sessionResults) {
      loadSession(sessionId);
    }
  }, [sessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  const videoUrl = buildVideoUrl(sessionResults?.processed_video_url);
  const hasSession = !!sessionResults;
  const status = sessionResults?.status ?? null;
  const summary = sessionResults?.summary ?? {};
  const weaponEvents = sessionResults?.weapon_events ?? [];
  const hasWeapon = weaponEvents.length > 0;

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-slate-900 border border-slate-800 p-4 rounded-lg">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-600/10 border border-blue-500/30 rounded-lg text-blue-400">
            <Video className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
              Live Surveillance Command
            </h2>
            <p className="text-xs text-slate-400">
              Upload a CCTV video for full AI analysis — results sync across all pages
            </p>
          </div>
        </div>
        {hasSession && (
          <div className="flex items-center gap-2 text-xs text-slate-400 font-mono bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            Session: <span className="text-slate-200 ml-1">{sessionId?.slice(0, 8)}…</span>
          </div>
        )}
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* ── Left: Upload Panel ── */}
        <div className="space-y-4">
          <VideoUploadPanel />

          {/* Session info badges */}
          {hasSession && (
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3 text-xs">
              <h4 className="font-bold text-slate-200 uppercase tracking-wider border-b border-slate-800 pb-2">
                Session Info
              </h4>
              <div className="space-y-2 text-slate-400">
                <div className="flex justify-between">
                  <span>File</span>
                  <span className="text-slate-200 font-medium truncate max-w-[160px]">
                    {sessionResults.filename}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Duration</span>
                  <span className="font-mono text-slate-200">
                    {sessionResults.duration_seconds?.toFixed(1) ?? '?'}s
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>FPS</span>
                  <span className="font-mono text-slate-200">{sessionResults.fps?.toFixed(0) ?? '?'}</span>
                </div>
                <div className="flex justify-between">
                  <span>Resolution</span>
                  <span className="font-mono text-slate-200">{sessionResults.resolution}</span>
                </div>
                <div className="flex justify-between">
                  <span>People</span>
                  <span className="font-bold text-blue-400">{summary.people_count ?? 0}</span>
                </div>
                <div className="flex justify-between">
                  <span>Weapons</span>
                  <span className="font-bold text-red-400">{summary.weapon_count ?? 0}</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* ── Right 2 cols: Processed Video Player + Detection panel ── */}
        <div className="lg:col-span-2 space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden flex flex-col">
            {/* Feed header */}
            <div className="bg-slate-950 px-4 py-3 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-slate-100 flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${hasSession ? 'bg-emerald-400 animate-pulse' : 'bg-slate-600'}`} />
                  {hasSession ? sessionResults.filename : 'No Active Session'}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {hasSession ? `AEGIS Processed Output — ${status}` : 'Upload a CCTV video to begin'}
                </p>
              </div>
              {hasSession && (
                <div className="text-[11px] font-mono text-slate-400">
                  {sessionResults.resolution} | {sessionResults.fps?.toFixed(0)} FPS
                </div>
              )}
            </div>

            {/* Video area */}
            <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden">
              {loading && (
                <div className="text-center text-slate-500 space-y-2">
                  <RefreshCw className="w-8 h-8 mx-auto animate-spin opacity-40" />
                  <p className="text-xs">Loading session…</p>
                </div>
              )}

              {!loading && videoUrl && (
                <>
                  <video
                    key={videoUrl}
                    src={`${videoUrl}?v=${sessionId}`}
                    controls
                    playsInline
                    preload="auto"
                    className="w-full h-full object-contain"
                    onLoadedMetadata={(e) => {
                      console.log('[AEGIS Video] loadedmetadata — duration:', e.currentTarget.duration,
                        'videoWidth:', e.currentTarget.videoWidth,
                        'videoHeight:', e.currentTarget.videoHeight,
                        'readyState:', e.currentTarget.readyState,
                        'src:', e.currentTarget.currentSrc);
                    }}
                    onError={(e) => {
                      const v = e.currentTarget;
                      const err = v.error;
                      console.error('[AEGIS Video] ERROR —', {
                        code: err?.code,
                        message: err?.message,
                        src: v.currentSrc,
                        networkState: v.networkState,
                        readyState: v.readyState,
                        duration: v.duration,
                      });
                    }}
                    onCanPlay={(e) => console.log('[AEGIS Video] canplay — readyState:', e.currentTarget.readyState)}
                  />
                  {/* AEGIS watermark */}
                  <div className="absolute top-4 right-4 pointer-events-none bg-black/70 backdrop-blur-md px-3 py-1.5 rounded-lg border border-slate-700/60 text-[11px] font-mono text-emerald-400 flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
                    AEGIS Processed Output
                  </div>
                  {hasWeapon && (
                    <div className="absolute bottom-4 left-4 bg-red-600/90 text-white text-[10px] font-bold px-2 py-1 rounded flex items-center gap-1 animate-pulse">
                      <AlertTriangle className="w-3 h-3" /> WEAPON DETECTED IN SESSION
                    </div>
                  )}
                </>
              )}

              {!loading && !videoUrl && !hasSession && (
                <div className="text-center p-8 space-y-3 text-slate-500">
                  <Camera className="w-12 h-12 mx-auto opacity-30" />
                  <p className="text-sm font-medium">No Processed Video</p>
                  <p className="text-xs">Upload a CCTV video to start analysis</p>
                </div>
              )}

              {!loading && !videoUrl && hasSession && status !== 'COMPLETED' && (
                <div className="text-center p-8 space-y-3 text-slate-500">
                  <RefreshCw className="w-10 h-10 mx-auto opacity-40 animate-spin" />
                  <p className="text-sm font-medium">Processing in Progress ({sessionResults?.progress ?? 0}%)</p>
                  <p className="text-xs">{sessionResults?.stage}</p>
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="p-3 bg-slate-950 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
              <span>Model: YOLOv8 Role + Weapon | Pose + ST-GCN | R3D-18 Temporal</span>
              <span>Kinematic Refinement: Active</span>
            </div>
          </div>

          {/* Second-Stage Incident Confirmation Card */}
          {hasSession && sessionResults?.incident_confirmation && (
            <IncidentConfirmationCard incidentConfirmation={sessionResults.incident_confirmation} />
          )}

          {/* Detected objects in session */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-4">
            <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
              Session Detection Summary
            </h3>

            {!hasSession && (
              <div className="p-4 text-center text-xs text-slate-500">
                <ShieldCheck className="w-6 h-6 mx-auto text-slate-600 mb-2" />
                No session data. Upload a video to see results.
              </div>
            )}

            {hasSession && weaponEvents.length === 0 && (
              <div className="p-4 bg-slate-950 border border-slate-800 rounded-lg text-center text-xs text-slate-400 space-y-1">
                <ShieldCheck className="w-6 h-6 text-emerald-400 mx-auto" />
                <p className="font-semibold text-slate-200">No Weapons Detected</p>
                <p className="text-[11px] text-slate-500">Normal surveillance parameters</p>
              </div>
            )}

            {hasSession && weaponEvents.map((w, i) => (
              <div key={i} className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-red-400 flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4" /> Weapon: {w.weapon_class}
                  </span>
                  <span className="font-mono text-red-300 font-bold">
                    {Math.round(w.confidence * 100)}%
                  </span>
                </div>
                <ConfidenceBar value={w.confidence * 100} label="YOLO Confidence" />
                <div className="text-[10px] text-slate-500 font-mono">
                  Frame {w.frame_number} | {w.timestamp}
                </div>
              </div>
            ))}

            {hasSession && (sessionResults?.tracked_people ?? []).map((p) => (
              <div key={p.track_id} className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1 text-xs">
                <div className="flex justify-between">
                  <span className="font-semibold text-blue-400 flex items-center gap-1.5">
                    <Layers className="w-3.5 h-3.5" /> Track ID {p.track_id} — {p.role}
                  </span>
                  <span className="font-mono text-slate-400">
                    {Math.round((p.role_confidence ?? 0) * 100)}%
                  </span>
                </div>
                <div className="text-slate-500">
                  Behaviour: <span className="text-slate-300">{p.behavior_subtype || p.behavior}</span>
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
