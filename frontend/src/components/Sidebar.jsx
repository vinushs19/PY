import React from 'react';
import {
  Brain,
  Plus,
  MessageSquare,
  Trash2,
  Files,
  Settings,
  Sparkles,
  Database,
  ExternalLink,
} from 'lucide-react';

export default function Sidebar({
  conversations = [],
  activeConversationId,
  onSelectConversation,
  onNewChat,
  onDeleteConversation,
  documentsCount = 0,
  onOpenDocManager,
  onOpenSettings,
  isAiReady = false,
}) {
  return (
    <aside className="w-72 bg-slate-900 border-r border-slate-800 flex flex-col shrink-0 select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-indigo-600/30">
            <Brain className="w-4 h-4" />
          </div>
          <div>
            <h1 className="font-semibold text-xs tracking-wide text-white">Personal AI</h1>
            <p className="text-[10px] text-slate-400">Hybrid RAG &bull; Gemini</p>
          </div>
        </div>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          onClick={onNewChat}
          className="w-full py-2 px-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs flex items-center justify-center space-x-2 transition shadow-sm shadow-indigo-600/20"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>New Chat</span>
        </button>
      </div>

      {/* Conversations History */}
      <div className="flex-1 overflow-y-auto px-3 py-2 space-y-1">
        <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider px-2 py-1 flex items-center justify-between">
          <span>Conversations</span>
          <span className="text-slate-500">{conversations.length}</span>
        </div>

        {conversations.length === 0 ? (
          <p className="text-[11px] text-slate-500 italic px-2 py-2">No chat history yet</p>
        ) : (
          conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => onSelectConversation(c.id)}
              className={`group flex items-center justify-between px-2.5 py-2 rounded-xl text-xs cursor-pointer transition ${
                c.id === activeConversationId
                  ? 'bg-slate-800 text-indigo-300 font-medium'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
              }`}
            >
              <div className="flex items-center space-x-2 min-w-0 pr-1">
                <MessageSquare className="w-3.5 h-3.5 shrink-0 opacity-70" />
                <span className="truncate">{c.title || 'Conversation'}</span>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteConversation(c.id);
                }}
                className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 transition p-0.5"
                title="Delete chat"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          ))
        )}
      </div>

      {/* Document Knowledge Base Card */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/40">
        <div
          onClick={onOpenDocManager}
          className="p-3 rounded-xl bg-slate-800/60 hover:bg-slate-800 border border-slate-800 cursor-pointer transition group"
        >
          <div className="flex items-center justify-between mb-1">
            <div className="flex items-center space-x-2 text-slate-300">
              <Database className="w-3.5 h-3.5 text-indigo-400" />
              <span className="text-xs font-semibold">Knowledge Base</span>
            </div>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-indigo-950 text-indigo-300 border border-indigo-800">
              {documentsCount} doc{documentsCount === 1 ? '' : 's'}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 group-hover:text-slate-300 transition">
            PDF, Excel, Word, PPTX, CSV &bull; ChromaDB
          </p>
        </div>
      </div>

      {/* Settings & System Status Footer */}
      <div className="p-3 border-t border-slate-800 flex items-center justify-between bg-slate-900 text-xs">
        <div className="flex items-center space-x-1.5">
          <span
            className={`w-2 h-2 rounded-full ${
              isAiReady ? 'bg-emerald-400' : 'bg-amber-400 animate-pulse'
            }`}
          />
          <span className="text-[11px] text-slate-400">
            {isAiReady ? 'Gemini Ready' : 'Key Needed'}
          </span>
        </div>
        <button
          onClick={onOpenSettings}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          title="Open Settings"
        >
          <Settings className="w-4 h-4" />
        </button>
      </div>
    </aside>
  );
}
