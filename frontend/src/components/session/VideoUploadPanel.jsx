/**
 * AEGIS – CCTV Video Upload & Processing Panel
 * ==============================================
 * Allows the user to upload a CCTV video, tracks processing progress via
 * polling, and stores the resulting session_id + results into the global
 * SessionContext so all pages share the same data.
 */

import React, { useState, useRef, useCallback } from 'react';
import { Upload, RefreshCw, CheckCircle2, AlertTriangle, Video, X, ChevronRight } from 'lucide-react';
import { uploadCctvVideoApi, getSessionStatusApi, getSessionResultsApi } from '../../api/sessionApi';
import { useSession } from '../../context/SessionContext';

export default function VideoUploadPanel() {
  const { setSessionId, setSessionResults, clearSession } = useSession();

  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState('');
  const [error, setError] = useState(null);
  const [done, setDone] = useState(false);

  const pollingRef = useRef(null);
  const fileInputRef = useRef(null);

  const handleFileSelect = (e) => {
    const f = e.target.files[0];
    if (f) {
      setFile(f);
      setError(null);
      setDone(false);
      setProgress(0);
      setStage('');
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f && f.type.startsWith('video/')) {
      setFile(f);
      setError(null);
      setDone(false);
      setProgress(0);
      setStage('');
    }
  };

  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  }, []);

  const startPolling = useCallback((sid) => {
    pollingRef.current = setInterval(async () => {
      try {
        const status = await getSessionStatusApi(sid);
        setProgress(status.progress ?? 0);
        setStage(status.stage ?? '');

        if (status.status === 'COMPLETED') {
          stopPolling();
          setProcessing(false);
          setDone(true);
          // Fetch full results and push into context
          const results = await getSessionResultsApi(sid);
          setSessionId(sid);
          setSessionResults(results);
        } else if (status.status === 'FAILED') {
          stopPolling();
          setProcessing(false);
          setError('Video processing failed on the server. Check backend logs.');
        }
      } catch (err) {
        // Network hiccup – keep polling
        console.warn('Status poll error:', err.message);
      }
    }, 2000); // poll every 2 s
  }, [stopPolling, setSessionId, setSessionResults]);

  const handleUpload = async () => {
    if (!file) return;
    clearSession();
    setUploading(true);
    setError(null);
    setDone(false);
    setProgress(0);

    try {
      const resp = await uploadCctvVideoApi(file);
      setUploading(false);
      setProcessing(true);
      setStage('Uploaded – starting pipeline…');
      startPolling(resp.session_id);
    } catch (err) {
      setUploading(false);
      setError(err.message || 'Upload failed.');
    }
  };

  const handleClear = () => {
    stopPolling();
    setFile(null);
    setUploading(false);
    setProcessing(false);
    setProgress(0);
    setStage('');
    setError(null);
    setDone(false);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const busy = uploading || processing;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 space-y-4">
      <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2">
        <Video className="w-4 h-4 text-blue-400" />
        Upload CCTV Video for Analysis
      </h3>

      {/* Drop zone */}
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        className="border-2 border-dashed border-slate-700 hover:border-blue-500/60 rounded-lg p-6 text-center bg-slate-950/60 transition-colors space-y-2"
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="video/*"
          onChange={handleFileSelect}
          className="hidden"
          id="cctv-upload-input"
          disabled={busy}
        />
        <label htmlFor="cctv-upload-input" className={`cursor-pointer block space-y-2 ${busy ? 'pointer-events-none opacity-50' : ''}`}>
          <Upload className="w-8 h-8 text-blue-400 mx-auto" />
          <div className="text-xs font-medium text-slate-300">
            {file ? file.name : 'Click or drag & drop a CCTV video'}
          </div>
          <div className="text-[11px] text-slate-500">MP4, AVI, MOV, MKV supported</div>
        </label>
      </div>

      {/* File info */}
      {file && !busy && !done && (
        <div className="flex items-center justify-between text-xs bg-slate-950 border border-slate-800 rounded-lg px-3 py-2">
          <span className="truncate text-slate-200">{file.name} — {(file.size / 1024 / 1024).toFixed(1)} MB</span>
          <button onClick={handleClear} className="ml-2 text-slate-500 hover:text-red-400 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Progress bar */}
      {(uploading || processing) && (
        <div className="space-y-1">
          <div className="flex justify-between text-[11px] text-slate-400">
            <span>{uploading ? 'Uploading…' : stage || 'Processing…'}</span>
            <span className="font-mono">{progress}%</span>
          </div>
          <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
            <div
              className="bg-blue-500 h-1.5 rounded-full transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Success */}
      {done && (
        <div className="flex items-center gap-2 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg text-emerald-400 text-xs">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span className="font-semibold">Analysis complete! All pages now show real session data.</span>
          <button onClick={handleClear} className="ml-auto text-slate-500 hover:text-slate-300">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-start gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Upload button */}
      <button
        onClick={handleUpload}
        disabled={!file || busy || done}
        className={`w-full py-2.5 px-4 rounded-lg font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all ${
          !file || busy || done
            ? 'bg-slate-800 text-slate-500 border border-slate-700 cursor-not-allowed'
            : 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-600/20'
        }`}
      >
        {uploading ? (
          <><RefreshCw className="w-4 h-4 animate-spin" /> Uploading…</>
        ) : processing ? (
          <><RefreshCw className="w-4 h-4 animate-spin" /> Analysing… {progress}%</>
        ) : done ? (
          <><CheckCircle2 className="w-4 h-4" /> Complete</>
        ) : (
          <><ChevronRight className="w-4 h-4" /> Start AEGIS Analysis</>
        )}
      </button>
    </div>
  );
}
