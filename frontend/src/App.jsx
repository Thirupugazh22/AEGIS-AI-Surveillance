import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './components/Login';
import Layout from './components/layout/Layout';
import DashboardPage from './pages/DashboardPage';
import SurveillancePage from './pages/SurveillancePage';
import WeaponDetectionPage from './pages/WeaponDetectionPage';
import BehaviorAnalysisPage from './pages/BehaviorAnalysisPage';
import AlertsPage from './pages/AlertsPage';
import DetectionHistoryPage from './pages/DetectionHistoryPage';
import AnalyticsPage from './pages/AnalyticsPage';
import SettingsPage from './pages/SettingsPage';
import { getMeApi } from './api/authApi';
import { getHealthApi } from './api/systemApi';
import { SessionProvider } from './context/SessionContext';

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('access_token'));
  const [user, setUser] = useState(null);
  const [systemStatus, setSystemStatus] = useState({ status: 'online', database: 'connected' });
  const [loading, setLoading] = useState(true);

  // Load User & Check System Health
  useEffect(() => {
    async function initApp() {
      // 1. Check health
      try {
        const health = await getHealthApi();
        setSystemStatus(health);
      } catch (e) {
        setSystemStatus({ status: 'offline', database: 'disconnected' });
      }

      // 2. Load User Profile if token exists
      if (!token) {
        setUser(null);
        setLoading(false);
        return;
      }

      try {
        const userData = await getMeApi();
        setUser(userData);
      } catch (err) {
        console.warn('Session expired or invalid token:', err);
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        setToken(null);
        setUser(null);
      } finally {
        setLoading(false);
      }
    }

    initApp();
  }, [token]);

  const handleLoginSuccess = async (tokens) => {
    localStorage.setItem('access_token', tokens.access_token);
    if (tokens.refresh_token) {
      localStorage.setItem('refresh_token', tokens.refresh_token);
    }
    setToken(tokens.access_token);
    try {
      const userData = await getMeApi();
      setUser(userData);
    } catch (e) {
      console.error('User fetch after login failed:', e);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setToken(null);
    setUser(null);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center text-slate-400 text-xs font-mono space-y-3">
        <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        <div>CONNECTING TO AEGIS SURVEILLANCE BACKEND...</div>
      </div>
    );
  }

  if (!token || !user) {
    return <Login onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <SessionProvider>
      <BrowserRouter>
        <Layout user={user} onLogout={handleLogout} systemStatus={systemStatus}>
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/surveillance" element={<SurveillancePage />} />
            <Route path="/weapon-detection" element={<WeaponDetectionPage />} />
            <Route path="/behavior-analysis" element={<BehaviorAnalysisPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/history" element={<DetectionHistoryPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/settings" element={<SettingsPage user={user} />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </SessionProvider>
  );
}
