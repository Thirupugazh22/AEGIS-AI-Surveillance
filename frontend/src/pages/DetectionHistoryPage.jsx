/**
 * AEGIS – Detection History Page (Phase 5)
 * ==========================================
 * Fetches all historical analysis sessions from GET /api/v1/session/history
 * and displays them in a searchable table.  A "Load Session" button allows
 * the user to switch the active session context to any past session.
 */

import React, { useState, useEffect } from 'react';
import {
  History, Search, RefreshCw, CheckCircle2, Clock,
  Users, Crosshair, Video, AlertTriangle,
} from 'lucide-react';
import Disclaimer from '../components/common/Disclaimer';
import { getSessionHistoryApi } from '../api/sessionApi';
import { useSession } from '../context/SessionContext';

function StatusBadge({ status }) {
  const colors = {
    COMPLETED: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
    PROCESSING: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    FAILED:     'bg-red-500/20 text-red-400 border-red-500/30',
    UPLOADING:  'bg-amber-500/20 text-amber-400 border-amber-500/30',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${colors[status] ?? 'bg-slate-800 text-slate-400 border-slate-700'}`}>
      {status}
    </span>
  );
}

export default function DetectionHistoryPage() {
  const { sessionId, loadSession } = useSession();

  const [history, setHistory] = useState([]);
  const [fetchLoading, setFetchLoading] = useState(false);
  const [fetchError, setFetchError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [loadingId, setLoadingId] = useState(null);

  const fetchHistory = async () => {
    setFetchLoading(true);
    setFetchError(null);
    try {
      const data = await getSessionHistoryApi();
      setHistory(data);
    } catch (err) {
      setFetchError(err.message || 'Failed to fetch history.');
    } finally {
      setFetchLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const filteredHistory = history.filter((s) => {
    const term = searchTerm.toLowerCase();
    return (
      s.session_id.toLowerCase().includes(term) ||
      (s.filename || '').toLowerCase().includes(term) ||
      (s.status || '').toLowerCase().includes(term)
    );
  });

  const handleLoadSession = async (sid) => {
    setLoadingId(sid);
    await loadSession(sid);
    setLoadingId(null);
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <History className="w-5 h-5 text-blue-400" />
            <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">
              Surveillance Analysis History
            </h2>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-400 font-mono">
              {filteredHistory.length} Session{filteredHistory.length !== 1 ? 's' : ''}
            </span>
            <button
              onClick={fetchHistory}
              disabled={fetchLoading}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${fetchLoading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {/* Search */}
        <div className="relative w-full max-w-sm">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by session ID or filename…"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
        </div>
      </div>

      {/* Error */}
      {fetchError && (
        <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-xs text-red-400 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {fetchError}
        </div>
      )}

      {/* Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-lg overflow-hidden">
        {fetchLoading ? (
          <div className="p-12 text-center text-slate-500">
            <RefreshCw className="w-8 h-8 mx-auto animate-spin opacity-30 mb-3" />
            <p className="text-xs">Loading history…</p>
          </div>
        ) : filteredHistory.length === 0 ? (
          <div className="p-12 text-center text-slate-500 space-y-2">
            <History className="w-10 h-10 mx-auto opacity-30" />
            <p className="text-sm font-semibold text-slate-400">No Analysis Sessions Found</p>
            <p className="text-xs">Upload and process a CCTV video to create the first session record.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 uppercase tracking-wider font-semibold">
                  <th className="py-3 px-4">Session ID</th>
                  <th className="py-3 px-4">Filename</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">
                    <span className="flex items-center gap-1"><Users className="w-3 h-3" /> People</span>
                  </th>
                  <th className="py-3 px-4">
                    <span className="flex items-center gap-1"><Crosshair className="w-3 h-3" /> Weapons</span>
                  </th>
                  <th className="py-3 px-4">
                    <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> Duration</span>
                  </th>
                  <th className="py-3 px-4">Created At</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-300 font-medium">
                {filteredHistory.map((s) => {
                  const isActive = s.session_id === sessionId;
                  return (
                    <tr
                      key={s.session_id}
                      className={`hover:bg-slate-800/40 transition-colors ${isActive ? 'bg-blue-500/5 border-l-2 border-blue-500' : ''}`}
                    >
                      <td className="py-3 px-4 font-mono text-slate-400 text-[11px]">
                        <div className="flex items-center gap-1.5">
                          {isActive && <span className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />}
                          {s.session_id.slice(0, 8)}…
                        </div>
                      </td>
                      <td className="py-3 px-4 max-w-[160px] truncate text-slate-200">
                        <div className="flex items-center gap-1.5">
                          <Video className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                          <span className="truncate">{s.filename}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <StatusBadge status={s.status} />
                      </td>
                      <td className="py-3 px-4 font-bold text-blue-400">
                        {s.people_count ?? '—'}
                      </td>
                      <td className="py-3 px-4 font-bold text-red-400">
                        {s.weapon_count ?? '—'}
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-400">
                        {s.duration_seconds != null ? `${s.duration_seconds.toFixed(1)}s` : '—'}
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-400">
                        {s.created_at}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {isActive ? (
                          <span className="flex items-center gap-1 justify-end text-emerald-400 font-semibold text-[11px]">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Active
                          </span>
                        ) : (
                          <button
                            onClick={() => handleLoadSession(s.session_id)}
                            disabled={loadingId === s.session_id}
                            className="px-2.5 py-1 bg-blue-600/20 hover:bg-blue-600/30 border border-blue-500/40 text-blue-300 rounded text-[11px] font-semibold transition-colors disabled:opacity-50"
                          >
                            {loadingId === s.session_id ? (
                              <RefreshCw className="w-3 h-3 animate-spin" />
                            ) : (
                              'Load Session'
                            )}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Disclaimer />
    </div>
  );
}
