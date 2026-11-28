import React, { useState, useEffect } from 'react';
import {
  X, Key, Activity, CheckCircle2, AlertCircle, RefreshCw,
  Cpu, RotateCcw, ShieldCheck, Zap, ArrowRightLeft
} from 'lucide-react';
import { api } from '../services/api';

export default function SettingsModal({ isOpen, onClose, onSettingsUpdated }) {
  const [primaryKey, setPrimaryKey] = useState('');
  const [fallbackKey, setFallbackKey] = useState('');
  const [activeSlot, setActiveSlot] = useState('primary');
  const [settings, setSettings] = useState(null);
  const [tokenStats, setTokenStats] = useState(null);

  const [isSaving, setIsSaving] = useState(false);
  const [isResettingTokens, setIsResettingTokens] = useState(false);
  const [testResultPrimary, setTestResultPrimary] = useState(null);
  const [testResultFallback, setTestResultFallback] = useState(null);
  const [isTestingPrimary, setIsTestingPrimary] = useState(false);
  const [isTestingFallback, setIsTestingFallback] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);

  useEffect(() => {
    if (isOpen) {
      loadSettings();
    }
  }, [isOpen]);

  const loadSettings = async () => {
    try {
      const data = await api.getSettings();
      setSettings(data);
      if (data.token_stats) {
        setTokenStats(data.token_stats);
        setActiveSlot(data.token_stats.active_slot || 'primary');
      }
    } catch (err) {
      console.error('Failed to load settings:', err);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setIsSaving(true);
    setStatusMsg(null);

    const payload = {};
    if (primaryKey.trim()) payload.primary_api_key = primaryKey.trim();
    if (fallbackKey.trim()) payload.fallback_api_key = fallbackKey.trim();
    payload.active_key_slot = activeSlot;

    try {
      const res = await api.updateSettings(payload);
      setStatusMsg({ type: 'success', text: 'Settings & API Keys saved successfully!' });
      setPrimaryKey('');
      setFallbackKey('');
      if (res.token_stats) {
        setTokenStats(res.token_stats);
      }
      loadSettings();
      if (onSettingsUpdated) onSettingsUpdated();
    } catch (err) {
      setStatusMsg({
        type: 'error',
        text: err.response?.data?.detail || 'Failed to update settings.'
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleTestSlot = async (slot) => {
    if (slot === 'primary') {
      setIsTestingPrimary(true);
      setTestResultPrimary(null);
      try {
        const res = await api.testApiKey({
          slot: 'primary',
          apiKey: primaryKey.trim() || undefined
        });
        setTestResultPrimary(res);
      } catch (err) {
        setTestResultPrimary({ status: 'error', message: err.message });
      } finally {
        setIsTestingPrimary(false);
      }
    } else {
      setIsTestingFallback(true);
      setTestResultFallback(null);
      try {
        const res = await api.testApiKey({
          slot: 'fallback',
          apiKey: fallbackKey.trim() || undefined
        });
        setTestResultFallback(res);
      } catch (err) {
        setTestResultFallback({ status: 'error', message: err.message });
      } finally {
        setIsTestingFallback(false);
      }
    }
  };

  const handleResetTokens = async () => {
    if (!window.confirm('Reset token consumption statistics to 0?')) return;
    setIsResettingTokens(true);
    try {
      const res = await api.resetTokenUsage();
      if (res.token_stats) setTokenStats(res.token_stats);
      setStatusMsg({ type: 'success', text: 'Token usage counter reset to 0.' });
    } catch (err) {
      setStatusMsg({ type: 'error', text: 'Failed to reset token usage.' });
    } finally {
      setIsResettingTokens(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-xl p-6 shadow-2xl relative max-h-[90vh] overflow-y-auto">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-white transition"
        >
          <X className="w-5 h-5" />
        </button>

        {/* Modal Header */}
        <div className="flex items-center space-x-3 mb-5">
          <div className="w-10 h-10 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-white">AI Engine & Token Manager</h3>
            <p className="text-xs text-slate-400">Token usage, pending quota, and multi-key auto-failover</p>
          </div>
        </div>

        {statusMsg && (
          <div
            className={`p-3 rounded-xl mb-4 text-xs flex items-center space-x-2 ${
              statusMsg.type === 'success'
                ? 'bg-emerald-950/50 border border-emerald-800 text-emerald-300'
                : 'bg-rose-950/50 border border-rose-800 text-rose-300'
            }`}
          >
            {statusMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
            <span>{statusMsg.text}</span>
          </div>
        )}

        {/* ── Token Usage & Quota Dashboard ──────────────────────────────── */}
        <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4 mb-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center space-x-2">
              <Zap className="w-4 h-4 text-amber-400" />
              <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider">
                Token Consumption & Quota
              </h4>
            </div>
            <button
              onClick={handleResetTokens}
              disabled={isResettingTokens}
              className="text-[11px] text-slate-400 hover:text-indigo-300 flex items-center space-x-1 transition"
              title="Reset counter"
            >
              <RotateCcw className={`w-3 h-3 ${isResettingTokens ? 'animate-spin' : ''}`} />
              <span>Reset Counter</span>
            </button>
          </div>

          <div className="grid grid-cols-3 gap-2.5 mb-3">
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-2.5">
              <p className="text-[10px] text-slate-400">Tokens Used (Today)</p>
              <p className="text-sm font-bold text-amber-400 font-mono mt-0.5">
                {(tokenStats?.today_used || 0).toLocaleString()}
              </p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-2.5">
              <p className="text-[10px] text-slate-400">Pending / Remaining</p>
              <p className="text-sm font-bold text-emerald-400 font-mono mt-0.5">
                {(tokenStats?.pending_tokens || 0).toLocaleString()}
              </p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-lg p-2.5">
              <p className="text-[10px] text-slate-400">Total All-Time</p>
              <p className="text-sm font-bold text-indigo-300 font-mono mt-0.5">
                {(tokenStats?.total_used || 0).toLocaleString()}
              </p>
            </div>
          </div>

          {/* Progress Bar */}
          <div>
            <div className="flex justify-between text-[10px] text-slate-400 mb-1">
              <span>Daily Quota Usage: {tokenStats?.percent_used || 0}%</span>
              <span>Quota Limit: {(tokenStats?.quota_limit || 1000000).toLocaleString()} tokens</span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
              <div
                className={`h-2 rounded-full transition-all duration-500 ${
                  (tokenStats?.percent_used || 0) > 85
                    ? 'bg-rose-500'
                    : (tokenStats?.percent_used || 0) > 60
                    ? 'bg-amber-400'
                    : 'bg-emerald-500'
                }`}
                style={{ width: `${Math.min(100, tokenStats?.percent_used || 0)}%` }}
              />
            </div>
          </div>

          <div className="flex justify-between text-[10px] text-slate-500 mt-2 pt-2 border-t border-slate-800/60">
            <span>Prompt: {(tokenStats?.prompt_used || 0).toLocaleString()}</span>
            <span>Response: {(tokenStats?.response_used || 0).toLocaleString()}</span>
            <span>
              Active Key: <strong className="text-indigo-400 uppercase">{tokenStats?.active_slot || 'primary'}</strong>
            </span>
          </div>
        </div>

        {/* ── API Keys Configuration Form ─────────────────────────────────── */}
        <form onSubmit={handleSave} className="space-y-4">

          {/* Slot 1: Primary API Key */}
          <div className="bg-slate-950/40 border border-slate-800 rounded-xl p-3.5 space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-200 flex items-center space-x-1.5">
                <Key className="w-3.5 h-3.5 text-indigo-400" />
                <span>Slot 1: Primary Gemini API Key</span>
              </label>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${
                  tokenStats?.active_slot === 'primary'
                    ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                    : 'bg-slate-800 text-slate-400'
                }`}
              >
                {tokenStats?.active_slot === 'primary' ? '● Active Key' : 'Standby'}
              </span>
            </div>

            <input
              type="password"
              value={primaryKey}
              onChange={(e) => setPrimaryKey(e.target.value)}
              placeholder={
                tokenStats?.primary_configured
                  ? `${tokenStats.primary_preview} (Configured)`
                  : 'AIzaSy... (Enter Primary Key)'
              }
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 font-mono"
            />

            <div className="flex items-center justify-between pt-1">
              <button
                type="button"
                onClick={() => handleTestSlot('primary')}
                disabled={isTestingPrimary}
                className="text-[11px] text-slate-400 hover:text-indigo-300 flex items-center space-x-1 transition"
              >
                <RefreshCw className={`w-3 h-3 ${isTestingPrimary ? 'animate-spin' : ''}`} />
                <span>Test Slot 1</span>
              </button>
              {tokenStats?.primary_configured && (
                <span className="text-[10px] text-slate-500">Configured: {tokenStats.primary_preview}</span>
              )}
            </div>

            {testResultPrimary && (
              <div
                className={`p-2 rounded-lg text-[11px] flex items-center space-x-1.5 ${
                  testResultPrimary.status === 'connected'
                    ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-900'
                    : 'bg-rose-950/40 text-rose-300 border border-rose-900'
                }`}
              >
                <Activity className="w-3.5 h-3.5 shrink-0" />
                <span>{testResultPrimary.status === 'connected' ? 'Connected successfully!' : testResultPrimary.message}</span>
              </div>
            )}
          </div>

          {/* Slot 2: Fallback API Key */}
          <div className="bg-slate-950/40 border border-slate-800 rounded-xl p-3.5 space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-200 flex items-center space-x-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                <span>Slot 2: Fallback / Backup API Key</span>
              </label>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${
                  tokenStats?.active_slot === 'fallback'
                    ? 'bg-amber-950 text-amber-300 border border-amber-800'
                    : 'bg-slate-800 text-slate-400'
                }`}
              >
                {tokenStats?.active_slot === 'fallback' ? '● Failover Active' : 'Fallback'}
              </span>
            </div>

            <input
              type="password"
              value={fallbackKey}
              onChange={(e) => setFallbackKey(e.target.value)}
              placeholder={
                tokenStats?.fallback_configured
                  ? `${tokenStats.fallback_preview} (Configured)`
                  : 'AIzaSy... (Optional Backup Key for automatic quota failover)'
              }
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 font-mono"
            />
            <p className="text-[11px] text-slate-500">
              ⚡ If your Primary Key exhausts its daily quota or hits 429 rate limits, the system seamlessly fails over to this slot.
            </p>

            <div className="flex items-center justify-between pt-1">
              <button
                type="button"
                onClick={() => handleTestSlot('fallback')}
                disabled={isTestingFallback}
                className="text-[11px] text-slate-400 hover:text-emerald-300 flex items-center space-x-1 transition"
              >
                <RefreshCw className={`w-3 h-3 ${isTestingFallback ? 'animate-spin' : ''}`} />
                <span>Test Slot 2</span>
              </button>
              {tokenStats?.fallback_configured && (
                <span className="text-[10px] text-slate-500">Configured: {tokenStats.fallback_preview}</span>
              )}
            </div>

            {testResultFallback && (
              <div
                className={`p-2 rounded-lg text-[11px] flex items-center space-x-1.5 ${
                  testResultFallback.status === 'connected'
                    ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-900'
                    : 'bg-rose-950/40 text-rose-300 border border-rose-900'
                }`}
              >
                <Activity className="w-3.5 h-3.5 shrink-0" />
                <span>{testResultFallback.status === 'connected' ? 'Fallback connected successfully!' : testResultFallback.message}</span>
              </div>
            )}
          </div>

          {/* Active Slot Manual Switch */}
          <div className="flex items-center justify-between bg-slate-950/30 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-slate-400">
            <span className="flex items-center space-x-1.5">
              <ArrowRightLeft className="w-3.5 h-3.5 text-indigo-400" />
              <span>Preferred Active Key:</span>
            </span>
            <div className="flex space-x-2">
              <button
                type="button"
                onClick={() => setActiveSlot('primary')}
                className={`px-2.5 py-1 rounded-lg text-[11px] transition ${
                  activeSlot === 'primary'
                    ? 'bg-indigo-600 text-white font-medium shadow'
                    : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                }`}
              >
                Slot 1 (Primary)
              </button>
              <button
                type="button"
                onClick={() => setActiveSlot('fallback')}
                className={`px-2.5 py-1 rounded-lg text-[11px] transition ${
                  activeSlot === 'fallback'
                    ? 'bg-indigo-600 text-white font-medium shadow'
                    : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                }`}
              >
                Slot 2 (Fallback)
              </button>
            </div>
          </div>

          {/* Model info card */}
          <div className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 text-[11px] space-y-1 text-slate-400">
            <div className="flex justify-between">
              <span>Chat Model:</span>
              <span className="font-mono text-slate-300">{settings?.chat_model || 'gemini-3.5-flash-lite'}</span>
            </div>
            <div className="flex justify-between">
              <span>Embedding Model:</span>
              <span className="font-mono text-slate-300">{settings?.embedding_model || 'gemini-embedding-001'}</span>
            </div>
          </div>

          {/* Footer action buttons */}
          <div className="flex items-center justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 transition"
            >
              Cancel
            </button>

            <button
              type="submit"
              disabled={isSaving}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-xs transition shadow-md shadow-indigo-600/20"
            >
              {isSaving ? 'Saving...' : 'Save Configuration'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
