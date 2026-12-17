/**
 * AEGIS – Behavior Analysis Page (Phase 5)
 * ==========================================
 * Replaces mock data with real per-track ST-GCN + kinematic results.
 * Shows: Track ID | Role | Weapon | ST-GCN prediction | Kinematic subtype | Confidence
 * Retains pipeline architecture documentation.
 */

import React, { useEffect } from 'react';
import {
  Activity, Clock, ShieldAlert, AlertCircle, Cpu,
  UserCheck, CheckCircle2, RefreshCw,
} from 'lucide-react';
import StatCard from '../components/common/StatCard';
import ConfidenceBar from '../components/common/ConfidenceBar';
import Disclaimer from '../components/common/Disclaimer';
import { useSession } from '../context/SessionContext';

// Determine badge color per subtype / ST-GCN prediction
function BehaviorBadge({ label }) {
  const l = (label || '').toLowerCase();
  let cls = 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
  if (l.includes('aggressive')) cls = 'bg-red-500/20 text-red-400 border-red-500/30';
  else if (l.includes('fall')) cls = 'bg-orange-500/20 text-orange-400 border-orange-500/30';
  else if (l.includes('stagger')) cls = 'bg-amber-500/20 text-amber-400 border-amber-500/30';
  else if (l.includes('unknown') || l.includes('abnormal')) cls = 'bg-purple-500/20 text-purple-400 border-purple-500/30';
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${cls}`}>
      {label}
    </span>
  );
}

export default function BehaviorAnalysisPage() {
  const { sessionId, sessionResults, loadSession, loading } = useSession();

  useEffect(() => {
    if (sessionId && !sessionResults) {
      loadSession(sessionId);
    }
  }, [sessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  const hasSession = !!sessionResults;
  const trackedPeople = sessionResults?.tracked_people ?? [];
  const behaviorEvents = sessionResults?.behavior_events ?? [];

  // Per-track aggregated view: merge TrackedPerson + BehaviorEvents
  // Group behavior events by track_id
  const behaviorByTrack = {};
  behaviorEvents.forEach((b) => {
    if (!behaviorByTrack[b.track_id]) behaviorByTrack[b.track_id] = [];
    behaviorByTrack[b.track_id].push(b);
  });

  // Stats
  const normalCount    = trackedPeople.filter((p) =>
    (p.behavior || '').toLowerCase().includes('normal')).length;
  const abnormalCount  = trackedPeople.length - normalCount;
  const subtypes = {
    Falling: 0, Staggering: 0, 'Aggressive Behaviour': 0, 'Unknown Abnormal Behaviour': 0,
  };
  trackedPeople.forEach((p) => {
    const s = p.behavior_subtype || '';
    if (s.includes('Falling'))                 subtypes['Falling']++;
    else if (s.includes('Staggering'))         subtypes['Staggering']++;
    else if (s.includes('Aggressive'))         subtypes['Aggressive Behaviour']++;
    else if (s.includes('Unknown') || s.includes('Abnormal')) subtypes['Unknown Abnormal Behaviour']++;
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto">

      {/* Feature banner – updated to show live data status */}
      {!hasSession ? (
        <div className="bg-amber-500/10 border border-amber-500/30 p-4 rounded-lg flex items-start gap-3 text-amber-300">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-bold text-xs uppercase tracking-wider text-amber-200">
              No Active Session
            </h3>
            <p className="text-xs text-amber-300/80 mt-1">
              Upload a CCTV video on the Live Surveillance page. Behaviour results will populate here
              once the CCTV ST-GCN + kinematic refinement pipeline completes.
            </p>
          </div>
        </div>
      ) : (
        <div className="bg-emerald-500/10 border border-emerald-500/30 p-3 rounded-lg text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          Showing real ST-GCN + kinematic refinement results for session&nbsp;
          <span className="font-mono">{sessionId?.slice(0, 8)}…</span>
        </div>
      )}

      {/* Overview Statistics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="Person Count"
          value={hasSession ? trackedPeople.length : '—'}
          subtext={hasSession ? 'Unique Track IDs' : 'No session'}
          icon={UserCheck}
          color="blue"
        />
        <StatCard
          title="Normal Activity"
          value={hasSession ? normalCount : '—'}
          subtext="ST-GCN Normal"
          icon={Activity}
          color="emerald"
        />
        <StatCard
          title="Abnormal Activity"
          value={hasSession ? abnormalCount : '—'}
          subtext="ST-GCN Abnormal"
          icon={ShieldAlert}
          color="amber"
        />
        <StatCard
          title="Behaviour Events"
          value={hasSession ? behaviorEvents.length : '—'}
          subtext="30-frame windows"
          icon={Activity}
          color="purple"
        />
        <StatCard
          title="Active Session"
          value={hasSession ? sessionResults.status : 'None'}
          subtext={hasSession ? 'Analysis stage' : 'Upload video'}
          icon={Cpu}
          color="blue"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* ── Per-Track Results Table ── */}
        <div className="lg:col-span-2 space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-blue-400" />
              Per-Track Behaviour Results
            </h3>

            {loading && (
              <div className="text-center text-xs text-slate-500 py-8">
                <RefreshCw className="w-6 h-6 mx-auto animate-spin opacity-40 mb-2" />
                Loading session data…
              </div>
            )}

            {!loading && !hasSession && (
              <div className="text-center text-xs text-slate-500 py-8">
                No session data available.
              </div>
            )}

            {!loading && hasSession && trackedPeople.length === 0 && (
              <div className="text-center text-xs text-slate-500 py-8">
                No tracked people found for this session.
              </div>
            )}

            {!loading && trackedPeople.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 uppercase tracking-wider font-semibold">
                      <th className="py-3 px-4">Track ID</th>
                      <th className="py-3 px-4">Role</th>
                      <th className="py-3 px-4">Weapon</th>
                      <th className="py-3 px-4">ST-GCN</th>
                      <th className="py-3 px-4">Kinematic Subtype</th>
                      <th className="py-3 px-4">Confidence</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {trackedPeople.map((p) => (
                      <tr key={p.track_id} className="hover:bg-slate-800/40 transition-colors text-slate-300">
                        <td className="py-3 px-4 font-mono font-bold text-blue-400">
                          #{p.track_id}
                        </td>
                        <td className="py-3 px-4 font-semibold text-slate-100">
                          {p.role}
                          {p.role_confidence > 0 && (
                            <span className="ml-1 text-slate-500 font-normal">
                              ({Math.round(p.role_confidence * 100)}%)
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          {p.has_weapon ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30">
                              {p.weapon_class}
                            </span>
                          ) : (
                            <span className="text-slate-500">None</span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <BehaviorBadge label={p.behavior} />
                        </td>
                        <td className="py-3 px-4">
                          <BehaviorBadge label={p.behavior_subtype} />
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-blue-400 font-bold">
                              {Math.round((p.behavior_confidence ?? 0) * 100)}%
                            </span>
                            <div className="w-20">
                              <ConfidenceBar value={(p.behavior_confidence ?? 0) * 100} />
                            </div>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Pipeline Specs (preserved from original) */}
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
            <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <Cpu className="w-4 h-4 text-blue-400" /> AEGIS Behaviour Pipeline Architecture
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                <span className="font-bold text-slate-200 block">1. Pose Estimation</span>
                <p className="text-slate-400 text-[11px]">
                  Extract 17 COCO keypoints per subject (nose, shoulders, wrists, hips, ankles) per frame.
                </p>
              </div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                <span className="font-bold text-slate-200 block">2. 30-Frame Buffering</span>
                <p className="text-slate-400 text-[11px]">
                  Temporal skeleton sequences (shape 1×3×30×17×1) accumulated per Track ID before CCTV ST-GCN inference.
                </p>
              </div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                <span className="font-bold text-slate-200 block">3. CCTV ST-GCN (Binary)</span>
                <p className="text-slate-400 text-[11px]">
                  Binary classifier: outputs Normal vs Abnormal. Does NOT directly predict subtypes.
                </p>
              </div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg space-y-1">
                <span className="font-bold text-slate-200 block">4. Kinematic Refinement</span>
                <p className="text-slate-400 text-[11px]">
                  On abnormal prediction: threshold-based kinematic analysis classifies as Falling,
                  Staggering, Aggressive Behaviour, or Unknown Abnormal Behaviour (no forced label).
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* ── Right: Behaviour Event Timeline ── */}
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
            <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2 border-b border-slate-800 pb-2">
              <Clock className="w-4 h-4 text-amber-400" />
              {hasSession ? 'Behaviour Event Timeline' : 'Sample Event Timeline'}
            </h3>

            {!hasSession && (
              <p className="text-xs text-slate-500">Upload a CCTV video to see real events.</p>
            )}

            {hasSession && behaviorEvents.length === 0 && (
              <p className="text-xs text-slate-500">No behaviour events recorded.</p>
            )}

            <div className="space-y-3 relative before:absolute before:inset-0 before:left-2 before:w-0.5 before:bg-slate-800">
              {(hasSession ? behaviorEvents : []).slice(0, 12).map((b, idx) => {
                const isAbnormal = (b.stgcn_prediction || '').toLowerCase().includes('abnormal');
                const isUnknown = (b.kinematic_subtype || '').toLowerCase().includes('unknown');
                const dotColor = isAbnormal
                  ? isUnknown ? 'border-purple-500' : 'border-red-500'
                  : 'border-emerald-500';
                const textColor = isAbnormal
                  ? isUnknown ? 'text-purple-400' : 'text-red-400'
                  : 'text-slate-300';

                return (
                  <div key={b.id ?? idx} className="relative pl-6 space-y-0.5 text-xs">
                    <div className={`absolute left-0 top-1 w-4 h-4 rounded-full border-2 bg-slate-950 flex items-center justify-center ${dotColor}`} />
                    <span className="font-mono text-[10px] text-slate-500">
                      {b.timestamp} | Track #{b.track_id}
                    </span>
                    <p className={`font-medium ${textColor}`}>
                      {b.stgcn_prediction} →{' '}
                      <span className="font-bold">{b.kinematic_subtype}</span>
                      {' '}
                      <span className="text-slate-500 font-normal">
                        ({Math.round((b.confidence ?? 0) * 100)}%)
                      </span>
                    </p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Subtype summary */}
          {hasSession && (
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
              <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                Subtype Breakdown
              </h4>
              {Object.entries(subtypes).map(([label, count]) => (
                <div key={label} className="flex justify-between items-center text-xs">
                  <BehaviorBadge label={label} />
                  <span className="font-bold text-slate-200">{count}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <Disclaimer />
    </div>
  );
}
