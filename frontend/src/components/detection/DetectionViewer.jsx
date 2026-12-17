import React, { useRef, useState, useEffect } from 'react';
import { Eye, EyeOff, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';

export default function DetectionViewer({
  imageUrl,
  annotatedImageUrl,
  detections = [],
  secondaryEvidence = [],
  imageDimensions = { width: 640, height: 480 },
  confThreshold = 0.25
}) {
  const [showBoxes, setShowBoxes] = useState(true);
  const [useAnnotatedStream, setUseAnnotatedStream] = useState(false);
  const [zoom, setZoom] = useState(1);
  const imgRef = useRef(null);

  const filteredDetections = detections.filter(d => d.confidence >= confThreshold);
  const filteredSecondaryEvidence = secondaryEvidence.filter(d => d.confidence >= confThreshold);
  const overlayDetections = [
    ...filteredDetections,
    ...filteredSecondaryEvidence.map((d) => ({
      ...d,
      is_weapon: true,
      is_secondary_evidence: true,
      display_label: `Secondary ${d.label}`,
    })),
  ];
  const uniqueWeaponCount = filteredDetections.length + filteredSecondaryEvidence.filter(
    (d) => d.matched_primary_index == null,
  ).length;

  // Weapon class colors
  const getClassColor = (label, isWeapon, isSecondaryEvidence) => {
    if (isSecondaryEvidence) return { border: '#f59e0b', bg: 'rgba(245, 158, 11, 0.18)', text: '#fcd34d', badge: 'bg-amber-600' };
    if (isWeapon) return { border: '#ef4444', bg: 'rgba(239, 68, 68, 0.25)', text: '#fca5a5', badge: 'bg-red-600' };
    if (label.toLowerCase() === 'person') return { border: '#3b82f6', bg: 'rgba(59, 130, 246, 0.2)', text: '#93c5fd', badge: 'bg-blue-600' };
    return { border: '#eab308', bg: 'rgba(234, 179, 8, 0.2)', text: '#fef08a', badge: 'bg-amber-600' };
  };

  const currentDisplayImage = (useAnnotatedStream && annotatedImageUrl) ? annotatedImageUrl : imageUrl;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden flex flex-col">
      {/* Viewer Control Bar */}
      <div className="bg-slate-950 border-b border-slate-800 px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3">
          <span className="font-semibold text-slate-300">YOLO Detection Result</span>
          <span className="text-slate-500">|</span>
          <span className="text-slate-400">
            {uniqueWeaponCount} weapon{uniqueWeaponCount !== 1 ? 's' : ''} detected/evidenced
          </span>
        </div>

        <div className="flex items-center gap-2">
          {annotatedImageUrl && (
            <button
              onClick={() => setUseAnnotatedStream(!useAnnotatedStream)}
              className={`px-2.5 py-1 rounded border font-medium transition-colors ${
                useAnnotatedStream
                  ? 'bg-blue-600/20 border-blue-500/40 text-blue-300'
                  : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-200'
              }`}
            >
              {useAnnotatedStream ? 'YOLO Rendered Image' : 'Interactive Overlay'}
            </button>
          )}

          <button
            onClick={() => setShowBoxes(!showBoxes)}
            className="flex items-center gap-1 px-2.5 py-1 bg-slate-800 border border-slate-700 rounded text-slate-300 hover:text-white transition-colors"
            title="Toggle Bounding Boxes"
          >
            {showBoxes ? <Eye className="w-3.5 h-3.5 text-emerald-400" /> : <EyeOff className="w-3.5 h-3.5 text-slate-500" />}
            {showBoxes ? 'Boxes Visible' : 'Boxes Hidden'}
          </button>

          <div className="flex items-center border border-slate-800 rounded bg-slate-900 overflow-hidden">
            <button
              onClick={() => setZoom(prev => Math.max(0.75, prev - 0.25))}
              className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800"
              title="Zoom Out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="px-2 font-mono text-[11px] text-slate-400">{Math.round(zoom * 100)}%</span>
            <button
              onClick={() => setZoom(prev => Math.min(2.5, prev + 0.25))}
              className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800"
              title="Zoom In"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setZoom(1)}
              className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 border-l border-slate-800"
              title="Reset Zoom"
            >
              <RotateCcw className="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>

      {/* Image Container with Scaled Bounding Boxes */}
      <div className="relative bg-black/90 min-h-[380px] max-h-[600px] overflow-auto flex items-center justify-center p-4">
        <div
          className="relative inline-block transition-transform duration-200"
          style={{ transform: `scale(${zoom})`, transformOrigin: 'center center' }}
        >
          <img
            ref={imgRef}
            src={currentDisplayImage}
            alt="Surveillance Frame Result"
            className="max-w-full h-auto object-contain block rounded shadow-lg"
          />

          {/* Render HTML/SVG Bounding Boxes dynamically based on normalized/absolute coordinates */}
          {showBoxes && !useAnnotatedStream && overlayDetections.map((det, idx) => {
            const color = getClassColor(det.label, det.is_weapon, det.is_secondary_evidence);
            
            // Handle normalized vs pixel coordinates
            let leftPct, topPct, widthPct, heightPct;
            if (det.normalized_box) {
              leftPct = det.normalized_box[0] * 100;
              topPct = det.normalized_box[1] * 100;
              widthPct = (det.normalized_box[2] - det.normalized_box[0]) * 100;
              heightPct = (det.normalized_box[3] - det.normalized_box[1]) * 100;
            } else if (det.box && imageDimensions.width > 0) {
              leftPct = (det.box[0] / imageDimensions.width) * 100;
              topPct = (det.box[1] / imageDimensions.height) * 100;
              widthPct = ((det.box[2] - det.box[0]) / imageDimensions.width) * 100;
              heightPct = ((det.box[3] - det.box[1]) / imageDimensions.height) * 100;
            } else {
              return null;
            }

            return (
              <div
                key={idx}
                className="absolute pointer-events-auto border-2 rounded-sm transition-all duration-150 group"
                style={{
                  left: `${leftPct}%`,
                  top: `${topPct}%`,
                  width: `${widthPct}%`,
                  height: `${heightPct}%`,
                  borderColor: color.border,
                  backgroundColor: color.bg,
                }}
              >
                {/* Bounding Box Label Tag */}
                <div
                  className={`absolute -top-6 left-0 px-2 py-0.5 rounded text-[11px] font-bold tracking-wide text-white whitespace-nowrap shadow-md flex items-center gap-1.5 ${color.badge}`}
                >
                  <span>{det.display_label || det.label}</span>
                  <span className="font-mono opacity-90">{Math.round(det.confidence * 100)}%</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
