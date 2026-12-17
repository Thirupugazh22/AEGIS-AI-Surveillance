/**
 * AEGIS – Weapon Detection Page (Phase 5)
 * =========================================
 * Two-tab layout:
 *   Tab 1 (existing): Single-image YOLOv8 weapon inference (unchanged).
 *   Tab 2 (new):      Session weapon events table from the CCTV analysis.
 */

import React, { useState, useEffect } from 'react';
import {
  Upload, Crosshair, AlertTriangle, ShieldCheck, RefreshCw,
  Sliders, Image as ImageIcon, CheckCircle2, Video, Users,
} from 'lucide-react';
import DetectionViewer from '../components/detection/DetectionViewer';
import ConfidenceBar from '../components/common/ConfidenceBar';
import StatusIndicator from '../components/common/StatusIndicator';
import Disclaimer from '../components/common/Disclaimer';
import { predictWeaponApi } from '../api/detectionApi';
import { useSession } from '../context/SessionContext';

export default function WeaponDetectionPage() {
  const { sessionId, sessionResults, loadSession } = useSession();

  // ── Single-image state (existing) ──────────────────────────────────────
  const [selectedFile, setSelectedFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [confThreshold, setConfThreshold] = useState(0.25);

  // ── Tab state ──────────────────────────────────────────────────────────
  const [activeTab, setActiveTab] = useState('image'); // 'image' | 'session'

  // Load session results if needed
  useEffect(() => {
    if (sessionId && !sessionResults) {
      loadSession(sessionId);
    }
  }, [sessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Session weapon data
  const weaponEvents = sessionResults?.weapon_events ?? [];
  const trackedPeople = sessionResults?.tracked_people ?? [];

  // Build a quick map: track_id → role for weapon association display
  const trackRoleMap = {};
  trackedPeople.forEach((p) => { trackRoleMap[p.track_id] = p.role; });

  // ── Single-image handlers (unchanged) ─────────────────────────────────
  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file && file.type.startsWith('image/')) {
      setSelectedFile(file);
      setImagePreviewUrl(URL.createObjectURL(file));
      setResult(null);
      setError(null);
    } else {
      setError('Please select a valid image file (JPEG, PNG, WebP).');
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    if (e.dataTransfer.files?.[0]) {
      const file = e.dataTransfer.files[0];
      if (file.type.startsWith('image/')) {
        setSelectedFile(file);
        setImagePreviewUrl(URL.createObjectURL(file));
        setResult(null);
        setError(null);
      }
    }
  };

  const handleProcessImage = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError(null);
    try {
      const response = await predictWeaponApi(selectedFile, confThreshold);
      setResult(response);
    } catch (err) {
      setError(err.message || 'Unable to process image. Check backend connection.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-red-600/10 border border-red-500/30 rounded-lg text-red-400">
            <Crosshair className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
              YOLOv8 Weapon Detection Module
            </h2>
            <p className="text-xs text-slate-400">
              Single-image inference or view per-session weapon events with Track IDs
            </p>
          </div>
        </div>

        {/* Tab selector */}
        <div className="flex gap-2">
          {[
            { key: 'image', icon: ImageIcon, label: 'Image Analysis' },
            { key: 'session', icon: Video, label: `Session Events (${weaponEvents.length})` },
          ].map(({ key, icon: Icon, label }) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
                activeTab === key
                  ? 'bg-red-600/20 border-red-500/50 text-red-300'
                  : 'bg-slate-950 border-slate-800 text-slate-400 hover:border-slate-700'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* ═══════════════════════════════ TAB: IMAGE ═══════════════════════ */}
      {activeTab === 'image' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Upload Panel */}
          <div className="space-y-4">
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                  Upload Image for Analysis
                </h3>
                <div className="flex items-center gap-3 bg-slate-950 px-3 py-1.5 rounded border border-slate-800 text-xs">
                  <Sliders className="w-4 h-4 text-slate-400" />
                  <input
                    type="range" min="0.10" max="0.90" step="0.05"
                    value={confThreshold}
                    onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
                    className="w-20 accent-blue-500 cursor-pointer"
                  />
                  <span className="font-mono text-blue-400 font-bold w-9">
                    {Math.round(confThreshold * 100)}%
                  </span>
                </div>
              </div>

              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={handleDrop}
                className="border-2 border-dashed border-slate-700 hover:border-blue-500/60 rounded-lg p-6 text-center bg-slate-950/60 transition-colors cursor-pointer space-y-3"
              >
                <input type="file" accept="image/*" onChange={handleFileSelect}
                  className="hidden" id="weapon-file-upload" />
                <label htmlFor="weapon-file-upload" className="cursor-pointer block space-y-2">
                  <Upload className="w-8 h-8 text-blue-400 mx-auto" />
                  <div className="text-xs font-medium text-slate-300">
                    Click to upload or drag & drop frame
                  </div>
                  <div className="text-[11px] text-slate-500">Supports JPEG, PNG, WebP</div>
                </label>
              </div>

              {selectedFile && (
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2 overflow-hidden">
                    <ImageIcon className="w-4 h-4 text-blue-400 shrink-0" />
                    <span className="truncate text-slate-200">{selectedFile.name}</span>
                  </div>
                  <span className="text-[10px] text-slate-500 font-mono">
                    {(selectedFile.size / 1024).toFixed(0)} KB
                  </span>
                </div>
              )}

              <button
                onClick={handleProcessImage}
                disabled={!selectedFile || loading}
                className={`w-full py-2.5 px-4 rounded-lg font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all ${
                  !selectedFile || loading
                    ? 'bg-slate-800 text-slate-500 border border-slate-700 cursor-not-allowed'
                    : 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-600/20'
                }`}
              >
                {loading ? (
                  <><RefreshCw className="w-4 h-4 animate-spin" /> Processing with YOLOv8…</>
                ) : (
                  <><Crosshair className="w-4 h-4" /> Run Weapon Detection</>
                )}
              </button>

              {error && (
                <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-xs text-red-400 flex items-start gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}
            </div>
          </div>

          {/* Result Viewer */}
          <div className="lg:col-span-2 space-y-4">
            {result ? (
              <div className="space-y-4">
                <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div>
                    <h3 className="font-bold text-slate-100 text-sm">Detection Summary</h3>
                    <p className="text-slate-400 text-[11px]">Processed: {result.filename}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="bg-slate-950 px-3 py-1 rounded border border-slate-800">
                      <span className="text-slate-400">Total:</span>{' '}
                      <span className="font-bold text-slate-100">{result.summary.total_objects}</span>
                    </div>
                    <div className="bg-slate-950 px-3 py-1 rounded border border-slate-800">
                      <span className="text-slate-400">Weapons:</span>{' '}
                      <span className="font-bold text-red-400">{result.summary.weapons_count}</span>
                    </div>
                    <div className="bg-slate-950 px-3 py-1 rounded border border-slate-800">
                      <span className="text-slate-400">Persons:</span>{' '}
                      <span className="font-bold text-blue-400">{result.summary.persons_count}</span>
                    </div>
                    <StatusIndicator status={result.summary.status} />
                  </div>
                </div>

                <DetectionViewer
                  imageUrl={imagePreviewUrl}
                  annotatedImageUrl={result.annotated_image}
                  detections={result.detections}
                  secondaryEvidence={result.secondary_weapon_evidence ?? []}
                  imageDimensions={result.image_dimensions}
                  confThreshold={confThreshold}
                />

                <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-3">
                  <h4 className="text-xs font-bold text-slate-200 uppercase tracking-wider">
                    Detected Object Breakdown
                  </h4>
                  {result.detections.length > 0 ? (
                    <div className="divide-y divide-slate-800">
                      {result.detections.map((det, index) => (
                        <div key={index} className="py-2.5 flex items-center justify-between gap-3 text-xs">
                          <div>
                            <div className="flex items-center gap-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30">PRIMARY</span>
                              <span className="font-bold text-slate-200">{det.label}</span>
                            </div>
                            {det.secondary_confirmation && (
                              <p className="ml-[4.5rem] mt-1 text-[10px] text-amber-300">
                                Secondary confirmation: {det.secondary_confirmation.label} — {Math.round(det.secondary_confirmation.confidence * 100)}%
                              </p>
                            )}
                          </div>
                          <span className="text-blue-400 font-bold font-mono shrink-0">Primary: {Math.round(det.confidence * 100)}%</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500">No primary weapon detections</p>
                  )}

                  {(result.secondary_weapon_evidence ?? []).length > 0 && (
                    <div className="pt-3 border-t border-slate-800 space-y-2">
                      <h5 className="text-[11px] font-bold text-amber-300 uppercase tracking-wider">Secondary Weapon Evidence</h5>
                      {result.secondary_weapon_evidence.map((evidence, index) => {
                        const matchedPrimary = evidence.matched_primary_index == null
                          ? null
                          : result.detections[evidence.matched_primary_index];
                        return (
                          <div key={index} className="flex items-center justify-between gap-3 text-xs">
                            <span className="text-slate-300">
                              {evidence.label}
                              <span className="ml-2 text-slate-500">
                                {matchedPrimary ? `Confirms ${matchedPrimary.label}` : 'Unmatched secondary evidence'}
                              </span>
                            </span>
                            <span className="font-mono text-amber-300 shrink-0">{Math.round(evidence.confidence * 100)}%</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center text-slate-500 space-y-3">
                <Crosshair className="w-12 h-12 mx-auto opacity-30 text-slate-400" />
                <h3 className="text-sm font-bold text-slate-300">No Image Processed Yet</h3>
                <p className="text-xs max-w-md mx-auto">
                  Upload an image on the left panel and click "Run Weapon Detection" to view YOLO bounding boxes.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ═══════════════════════════════ TAB: SESSION ═════════════════════ */}
      {activeTab === 'session' && (
        <div className="space-y-4">
          {!sessionId && (
            <div className="bg-blue-500/10 border border-blue-500/30 p-4 rounded-lg text-xs text-blue-300 text-center">
              No active session. Upload a CCTV video on the Live Surveillance page first.
            </div>
          )}

          {sessionId && weaponEvents.length === 0 && (
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-12 text-center text-slate-500 space-y-3">
              <ShieldCheck className="w-12 h-12 mx-auto opacity-40 text-emerald-500" />
              <h3 className="text-sm font-bold text-slate-300">No Weapons Detected in Session</h3>
              <p className="text-xs">
                Session <span className="font-mono text-slate-400">{sessionId?.slice(0, 8)}…</span> completed with zero weapon events.
              </p>
            </div>
          )}

          {weaponEvents.length > 0 && (
            <>
              <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex items-center gap-4 text-xs">
                <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
                <div>
                  <span className="font-bold text-red-400">{weaponEvents.length} Weapon Event{weaponEvents.length > 1 ? 's' : ''}</span>
                  <span className="text-slate-400 ml-2">detected in session {sessionId?.slice(0, 8)}…</span>
                </div>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 uppercase tracking-wider font-semibold">
                        <th className="py-3 px-4">#</th>
                        <th className="py-3 px-4">Weapon Class</th>
                        <th className="py-3 px-4">Confidence</th>
                        <th className="py-3 px-4">Track ID</th>
                        <th className="py-3 px-4">Associated Role</th>
                        <th className="py-3 px-4">Frame</th>
                        <th className="py-3 px-4">Timestamp</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 text-slate-300 font-medium">
                      {weaponEvents.map((w, i) => (
                        <tr key={w.id ?? i} className="hover:bg-slate-800/40 transition-colors">
                          <td className="py-3 px-4 font-mono text-slate-500">{i + 1}</td>
                          <td className="py-3 px-4">
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/30">
                              {w.weapon_class}
                            </span>
                            {w.secondary_confirmation && (
                              <p className="mt-1 text-[10px] text-amber-300">
                                Secondary confirmation: {w.secondary_confirmation.label} — {Math.round(w.secondary_confirmation.confidence * 100)}%
                              </p>
                            )}
                            {w.secondary_evidence && (
                              <p className="mt-1 text-[10px] text-amber-300">
                                Secondary evidence: {w.secondary_evidence.label} — {Math.round(w.secondary_evidence.confidence * 100)}%
                              </p>
                            )}
                          </td>
                          <td className="py-3 px-4">
                            <div className="flex items-center gap-2">
                              <span className="font-mono font-bold text-blue-400">
                                {Math.round(w.confidence * 100)}%
                              </span>
                              <div className="w-20">
                                <ConfidenceBar value={w.confidence * 100} />
                              </div>
                            </div>
                          </td>
                          <td className="py-3 px-4 font-mono">
                            {w.track_id != null ? (
                              <span className="px-2 py-0.5 bg-blue-500/20 text-blue-400 border border-blue-500/30 rounded text-[10px] font-bold">
                                Track #{w.track_id}
                              </span>
                            ) : (
                              <span className="text-slate-500">Unassociated</span>
                            )}
                          </td>
                          <td className="py-3 px-4 text-slate-200">
                            {w.track_id != null
                              ? (trackRoleMap[w.track_id] ?? 'Unknown')
                              : '—'}
                          </td>
                          <td className="py-3 px-4 font-mono text-slate-400">{w.frame_number}</td>
                          <td className="py-3 px-4 font-mono text-slate-400">{w.timestamp}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      <Disclaimer />
    </div>
  );
}
