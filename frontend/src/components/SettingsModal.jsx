import React, { useState, useEffect } from 'react';
import { X, Key, Activity, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';
import { api } from '../services/api';

export default function SettingsModal({ isOpen, onClose, onSettingsUpdated }) {
  const [apiKey, setApiKey] = useState('');
  const [settings, setSettings] = useState(null);
  const [modelStatus, setModelStatus] = useState(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isTesting, setIsTesting] = useState(false);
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
    } catch (err) {
      console.error(err);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!apiKey.trim()) return;

    setIsSaving(true);
    setStatusMsg(null);
    try {
      await api.updateSettings({ api_key: apiKey.trim() });
      setStatusMsg({ type: 'success', text: 'API Key saved successfully!' });
      setApiKey('');
      loadSettings();
      if (onSettingsUpdated) onSettingsUpdated();
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to update settings.' });
    } finally {
      setIsSaving(false);
    }
  };

  const handleTestConnection = async () => {
    setIsTesting(true);
    setModelStatus(null);
    try {
      const res = await api.getModelStatus();
      setModelStatus(res);
    } catch (err) {
      setModelStatus({ status: 'error', message: err.message });
    } finally {
      setIsTesting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-white transition"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center space-x-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center">
            <Key className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-white">AI Configuration</h3>
            <p className="text-xs text-slate-400">Manage Google Gemini API & Model settings</p>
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

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Google Gemini API Key
            </label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder={settings?.has_api_key ? '•••••••••••••••••••••••••• (Configured)' : 'AIzaSy...'}
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-3.5 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
            <p className="text-[11px] text-slate-500 mt-1.5">
              Keys are stored securely in your local SQLite database or loaded from <code>.env</code>.
            </p>
          </div>

          <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 text-xs space-y-1.5 text-slate-400">
            <div className="flex justify-between">
              <span>Chat Model:</span>
              <span className="font-mono text-slate-200">{settings?.chat_model || 'gemini-2.5-flash'}</span>
            </div>
            <div className="flex justify-between">
              <span>Embedding Model:</span>
              <span className="font-mono text-slate-200">{settings?.embedding_model || 'text-embedding-004'}</span>
            </div>
            <div className="flex justify-between">
              <span>Vector Store:</span>
              <span className="font-mono text-slate-200">ChromaDB (Cosine HNSW)</span>
            </div>
          </div>

          {modelStatus && (
            <div
              className={`p-3 rounded-xl text-xs flex items-start space-x-2 ${
                modelStatus.status === 'connected'
                  ? 'bg-emerald-950/50 border border-emerald-800 text-emerald-300'
                  : 'bg-amber-950/50 border border-amber-800 text-amber-300'
              }`}
            >
              <Activity className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold capitalize">Status: {modelStatus.status}</p>
                <p className="text-[11px] mt-0.5">{modelStatus.message || `Response: ${modelStatus.response}`}</p>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between pt-2">
            <button
              type="button"
              onClick={handleTestConnection}
              disabled={isTesting}
              className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 flex items-center space-x-1.5 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isTesting ? 'animate-spin' : ''}`} />
              <span>Test Connection</span>
            </button>

            <button
              type="submit"
              disabled={isSaving || !apiKey.trim()}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-xs transition shadow-md shadow-indigo-600/20"
            >
              {isSaving ? 'Saving...' : 'Save API Key'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
