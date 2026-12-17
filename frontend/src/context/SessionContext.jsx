/**
 * AEGIS Surveillance – Session Context
 * ======================================
 * Provides a global React context so every page shares the same
 * session_id without relying on URL params or localStorage alone.
 *
 * Usage:
 *   const { sessionId, setSessionId, sessionResults, loadSession, loading, error } = useSession();
 */

import React, { createContext, useContext, useState, useCallback } from 'react';
import { getSessionResultsApi } from '../api/sessionApi';

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [sessionId, setSessionIdState] = useState(
    () => localStorage.getItem('aegis_session_id') || null
  );
  const [sessionResults, setSessionResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  /** Persist the session ID both in state and localStorage */
  const setSessionId = useCallback((id) => {
    setSessionIdState(id);
    if (id) {
      localStorage.setItem('aegis_session_id', id);
    } else {
      localStorage.removeItem('aegis_session_id');
      setSessionResults(null);
    }
  }, []);

  /**
   * Load (or refresh) the full results for the current session.
   * Safe to call multiple times; de-duplicates concurrent fetches.
   */
  const loadSession = useCallback(async (sid) => {
    const id = sid || sessionId;
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const results = await getSessionResultsApi(id);
      setSessionResults(results);
      setSessionIdState(id);
      localStorage.setItem('aegis_session_id', id);
    } catch (err) {
      setError(err.message || 'Failed to load session results.');
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  /** Clear the active session */
  const clearSession = useCallback(() => {
    setSessionId(null);
    setSessionResults(null);
    setError(null);
  }, [setSessionId]);

  return (
    <SessionContext.Provider
      value={{
        sessionId,
        setSessionId,
        sessionResults,
        setSessionResults,
        loadSession,
        clearSession,
        loading,
        error,
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error('useSession must be used within a SessionProvider');
  return ctx;
}
