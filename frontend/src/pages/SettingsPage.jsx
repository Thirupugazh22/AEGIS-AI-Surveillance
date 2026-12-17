import React, { useState } from 'react';
import { Settings, Cpu, Camera, Bell, Shield, Save, Check } from 'lucide-react';
import Disclaimer from '../components/common/Disclaimer';

export default function SettingsPage({ user }) {
  const [apiUrl, setApiUrl] = useState(import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000');
  const [confThreshold, setConfThreshold] = useState(0.25);
  const [iouThreshold, setIouThreshold] = useState(0.45);
  const [device, setDevice] = useState('GPU (RTX 2050)');
  const [soundAlerts, setSoundAlerts] = useState(true);
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 p-4 rounded-lg flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-slate-800 border border-slate-700 rounded-lg text-slate-300">
            <Settings className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-slate-100 uppercase tracking-wider">System & Detection Configuration</h2>
            <p className="text-xs text-slate-400">Configure AI inference thresholds, API connections, and alert triggers</p>
          </div>
        </div>

        <button
          onClick={handleSave}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-lg shadow-md transition-all"
        >
          {saved ? <Check className="w-4 h-4 text-emerald-300" /> : <Save className="w-4 h-4" />}
          {saved ? 'Saved Successfully' : 'Save Settings'}
        </button>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Detection Configuration */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2 border-b border-slate-800 pb-2">
            <Cpu className="w-4 h-4 text-blue-400" /> YOLOv8 Detection Settings
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">Confidence Threshold (conf):</label>
              <div className="flex items-center gap-3">
                <input
                  type="range"
                  min="0.10"
                  max="0.90"
                  step="0.05"
                  value={confThreshold}
                  onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
                  className="w-full accent-blue-500 cursor-pointer"
                />
                <span className="font-mono text-blue-400 font-bold w-12">{Math.round(confThreshold * 100)}%</span>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">IoU NMS Threshold (iou):</label>
              <div className="flex items-center gap-3">
                <input
                  type="range"
                  min="0.10"
                  max="0.90"
                  step="0.05"
                  value={iouThreshold}
                  onChange={(e) => setIouThreshold(parseFloat(e.target.value))}
                  className="w-full accent-blue-500 cursor-pointer"
                />
                <span className="font-mono text-blue-400 font-bold w-12">{Math.round(iouThreshold * 100)}%</span>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">Inference Execution Hardware:</label>
              <select
                value={device}
                onChange={(e) => setDevice(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-slate-200 focus:outline-none"
              >
                <option value="GPU (RTX 2050)">GPU Acceleration — NVIDIA GeForce RTX 2050</option>
                <option value="CPU">CPU Only (Fallback Mode)</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">Target YOLO Model Weights:</label>
              <input
                type="text"
                readOnly
                value="models_storage/weapon_detection/best.pt"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-slate-400 font-mono text-[11px]"
              />
            </div>
          </div>
        </div>

        {/* System & API Configuration */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2 border-b border-slate-800 pb-2">
            <Shield className="w-4 h-4 text-purple-400" /> Backend API & Infrastructure
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">Backend Server Base URL:</label>
              <input
                type="text"
                value={apiUrl}
                onChange={(e) => setApiUrl(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-slate-200 font-mono text-[11px] focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-slate-400 font-medium">Active Operator User:</label>
              <input
                type="text"
                readOnly
                value={`${user?.username || 'admin'} (${user?.role || 'admin'})`}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-slate-400 font-mono text-[11px]"
              />
            </div>
          </div>
        </div>

        {/* Alert Notifications */}
        <div className="bg-slate-900 border border-slate-800 rounded-lg p-5 space-y-4">
          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-2 border-b border-slate-800 pb-2">
            <Bell className="w-4 h-4 text-amber-400" /> Alert Trigger Settings
          </h3>

          <div className="flex items-center justify-between text-xs p-3 bg-slate-950 border border-slate-800 rounded-lg">
            <div>
              <span className="font-bold text-slate-200 block">Critical Weapon Audio Alarm</span>
              <span className="text-slate-500 text-[11px]">Play audio alert when confidence exceeds 85%</span>
            </div>
            <input
              type="checkbox"
              checked={soundAlerts}
              onChange={(e) => setSoundAlerts(e.target.checked)}
              className="w-4 h-4 accent-blue-600 rounded cursor-pointer"
            />
          </div>
        </div>
      </form>

      <Disclaimer />
    </div>
  );
}
