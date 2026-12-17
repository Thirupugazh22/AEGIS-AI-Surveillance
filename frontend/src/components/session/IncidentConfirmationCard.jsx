/**
 * AEGIS Surveillance - Second-Stage Incident Confirmation Card
 * =============================================================
 * Displays holistic temporal confirmation results produced by the
 * pre-trained R3D-18 video-classification model (second_model.pth)
 * cross-referenced against Stage-1 fine-grained detections.
 */

import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  HelpCircle,
  Activity,
  Layers,
  Clock,
  ChevronDown,
  ChevronUp,
  Info
} from 'lucide-react';

/**
 * Display-label mapping: The R3D-18 model outputs "Normal", "Violence", "Weaponized".
 * The backend now stores "Aggression" in place of "Weaponized" for display purposes.
 * This client-side mapping ensures backward compatibility with older database records
 * that may still contain the original "Weaponized" label.
 */
const DISPLAY_LABEL_MAP = {
  'Weaponized': 'Aggression',
  'Normal': 'Normal',
  'Violence': 'Violence',
};

const toDisplayLabel = (label) => DISPLAY_LABEL_MAP[label] || label;

const STATUS_CONFIG = {
  CONFIRMED_BY_MULTIPLE_SIGNALS: {
    label: 'Incident Confirmed by Multiple Signals',
    badgeClass: 'bg-red-500/15 border-red-500/40 text-red-400',
    headerBg: 'bg-red-950/30 border-red-900/50',
    icon: ShieldAlert,
    iconColor: 'text-red-400',
    description: 'Stage-1 object/kinematic detections and Stage-2 R3D-18 temporal classification mutually corroborate incident indicators.'
  },
  POSSIBLE_INCIDENT: {
    label: 'Possible Incident Detected',
    badgeClass: 'bg-amber-500/15 border-amber-500/40 text-amber-400',
    headerBg: 'bg-amber-950/30 border-amber-900/50',
    icon: AlertTriangle,
    iconColor: 'text-amber-400',
    description: 'Elevated anomaly or aggression temporal signals detected. Incomplete or partial cross-stage evidence.'
  },
  NEEDS_REVIEW: {
    label: 'Needs Operator Review (Disagreement)',
    badgeClass: 'bg-purple-500/15 border-purple-500/40 text-purple-400',
    headerBg: 'bg-purple-950/30 border-purple-900/50',
    icon: HelpCircle,
    iconColor: 'text-purple-400',
    description: 'Disagreement between fine-grained bounding boxes and holistic video classification. Human verification required.'
  },
  NO_INCIDENT_INDICATED: {
    label: 'No Incident Indicated',
    badgeClass: 'bg-emerald-500/15 border-emerald-500/40 text-emerald-400',
    headerBg: 'bg-emerald-950/30 border-emerald-900/50',
    icon: ShieldCheck,
    iconColor: 'text-emerald-400',
    description: 'Both Stage-1 detection pipeline and Stage-2 R3D-18 temporal classifier concur that video exhibits normal activity.'
  }
};

export default function IncidentConfirmationCard({ incidentConfirmation }) {
  const [showTimeline, setShowTimeline] = useState(false);

  if (!incidentConfirmation) {
    return null;
  }

  const {
    confirmation_status,
    status_label,
    explanation,
    reasons = [],
    stage1_evidence: s1Prop,
    stage1_summary: s1SummaryProp,
    stage2_evidence: s2Prop,
    stage2_summary: s2SummaryProp,
    timeline_events = []
  } = incidentConfirmation;

  const stage1_evidence = s1Prop || s1SummaryProp || {};
  const stage2_evidence = s2Prop || s2SummaryProp || {};

  const config = STATUS_CONFIG[confirmation_status] || {
    label: status_label || confirmation_status,
    badgeClass: 'bg-slate-700/30 border-slate-600 text-slate-300',
    headerBg: 'bg-slate-900 border-slate-800',
    icon: Activity,
    iconColor: 'text-slate-400',
    description: explanation || ''
  };

  const StatusIcon = config.icon;
  const s2Dominant = toDisplayLabel(stage2_evidence?.dominant_class || 'N/A');
  const meanScores = stage2_evidence?.mean_scores || {};
  const peakScores = stage2_evidence?.peak_scores || {};
  const windowsCount = stage2_evidence?.windows_count || 0;

  const normalPct = Math.round((meanScores.Normal ?? 0) * 100);
  const violencePct = Math.round((meanScores.Violence ?? 0) * 100);
  const weaponizedPct = Math.round((meanScores.Weaponized ?? 0) * 100);

  return (
    <div className={`border rounded-lg overflow-hidden ${config.headerBg} transition-all duration-200`}>
      {/* Header Banner */}
      <div className="p-4 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-slate-900/80 border border-slate-700/60 shadow-sm">
            <StatusIcon className={`w-5 h-5 ${config.iconColor}`} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 font-mono">
                Stage 2 Confirmation
              </span>
              <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase tracking-wider ${config.badgeClass}`}>
                {config.label}
              </span>
            </div>
            <p className="text-xs text-slate-300 mt-0.5 font-medium">
              {explanation}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-[11px] font-mono text-slate-400 bg-slate-950/60 px-2.5 py-1 rounded border border-slate-800">
          <span>R3D-18 Windows: <strong className="text-slate-200">{windowsCount}</strong></span>
          <span className="text-slate-600">|</span>
          <span>Dominant: <strong className="text-blue-400">{s2Dominant}</strong></span>
        </div>
      </div>

      <div className="p-4 space-y-4 text-xs">
        {/* Stage Comparison Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {/* Stage 1 Evidence Box */}
          <div className="bg-slate-950/60 border border-slate-800/80 rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between border-b border-slate-800/60 pb-1.5">
              <span className="font-bold text-slate-300 flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-blue-400" />
                Stage-1 Spatial Evidence
              </span>
              <span className="text-[10px] text-slate-500 font-mono">YOLO + ST-GCN</span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <div>
                <span className="text-slate-500 block">Weapons:</span>
                <span className={stage1_evidence.has_weapon ? 'font-bold text-red-400' : 'text-slate-300'}>
                  {stage1_evidence.has_weapon ? `${stage1_evidence.top_weapon} (${Math.round((stage1_evidence.top_weapon_conf || 0) * 100)}%)` : 'None'}
                </span>
              </div>
              <div>
                <span className="text-slate-500 block">Behavior:</span>
                <span className={stage1_evidence.has_abnormal_behavior ? 'font-bold text-amber-400' : 'text-slate-300'}>
                  {stage1_evidence.top_behavior_subtype || 'Normal'}
                </span>
              </div>
              <div>
                <span className="text-slate-500 block">Total Alerts:</span>
                <span className="font-mono text-slate-300">{stage1_evidence.alert_count ?? 0}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Critical/High:</span>
                <span className="font-mono text-slate-300">{stage1_evidence.critical_or_high_alerts ?? 0}</span>
              </div>
            </div>
          </div>

          {/* Stage 2 Evidence Box */}
          <div className="bg-slate-950/60 border border-slate-800/80 rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between border-b border-slate-800/60 pb-1.5">
              <span className="font-bold text-slate-300 flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5 text-emerald-400" />
                Stage-2 R3D-18 Classification
              </span>
              <span className="text-[10px] text-slate-500 font-mono">16-frame 3D CNN</span>
            </div>
            <div className="space-y-1.5">
              <div>
                <div className="flex justify-between text-[11px] mb-1">
                  <span className="text-slate-400">Normal (Mean)</span>
                  <span className="font-mono text-slate-200">{normalPct}%</span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div className="bg-emerald-500 h-1.5 rounded-full" style={{ width: `${normalPct}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-[11px] mb-1">
                  <span className="text-slate-400">Violence (Mean / Peak)</span>
                  <span className="font-mono text-amber-300">
                    {violencePct}% / {Math.round((peakScores.Violence ?? 0) * 100)}%
                  </span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div className="bg-amber-500 h-1.5 rounded-full" style={{ width: `${violencePct}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-[11px] mb-1">
                  <span className="text-slate-400">Aggression (Mean / Peak)</span>
                  <span className="font-mono text-red-300">
                    {weaponizedPct}% / {Math.round((peakScores.Weaponized ?? 0) * 100)}%
                  </span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div className="bg-red-500 h-1.5 rounded-full" style={{ width: `${weaponizedPct}%` }} />
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Reason Explanations */}
        {reasons.length > 0 && (
          <div className="space-y-1.5 bg-slate-950/40 p-3 rounded-lg border border-slate-800/60">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 block mb-1">
              Decision Analysis & Reasoning
            </span>
            {reasons.map((reason, idx) => (
              <p key={idx} className="text-slate-300 text-[11px] leading-relaxed flex items-start gap-2">
                <span className="text-slate-500">•</span>
                <span>{reason}</span>
              </p>
            ))}
          </div>
        )}

        {/* Timeline Events Section */}
        {timeline_events.length > 0 && (
          <div className="border border-slate-800/80 rounded-lg overflow-hidden">
            <button
              onClick={() => setShowTimeline(!showTimeline)}
              className="w-full bg-slate-950/80 px-3 py-2 flex items-center justify-between text-left hover:bg-slate-800/40 transition-colors"
            >
              <span className="text-[11px] font-bold text-slate-300 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-blue-400" />
                Temporal Incident Segments ({timeline_events.length} detected phases)
              </span>
              {showTimeline ? (
                <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              )}
            </button>

            {showTimeline && (
              <div className="p-3 bg-slate-950/40 divide-y divide-slate-800/60 max-h-48 overflow-y-auto">
                {timeline_events.map((evt, idx) => (
                  <div key={idx} className="py-1.5 first:pt-0 last:pb-0 flex items-center justify-between text-[11px]">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-slate-400">{evt.timestamp || `${evt.start_time_sec?.toFixed(1)}s`}</span>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          evt.state === 'Weaponized' || evt.state === 'Aggression'
                            ? 'bg-red-500/20 text-red-400 border border-red-500/30'
                            : evt.state === 'Violence'
                            ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                            : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                        }`}
                      >
                        {toDisplayLabel(evt.state)}
                      </span>
                    </div>
                    <span className="font-mono text-slate-400">
                      {Math.round((evt.confidence || 0) * 100)}% conf
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Scientific Safety Notice */}
        <div className="flex items-start gap-2 text-[10px] text-slate-500 bg-slate-950/40 p-2.5 rounded border border-slate-800/40">
          <Info className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
          <p>
            <strong>Decision Protocol:</strong> Stage-2 R3D-18 video classification models holistic visual dynamics over 16-frame intervals.
            Classification scores represent model activations, not calibrated incident likelihoods. Disagreements preserve both signals for human supervisor assessment.
          </p>
        </div>
      </div>
    </div>
  );
}
