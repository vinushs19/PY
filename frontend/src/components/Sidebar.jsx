import React from 'react';
import {
  Brain, Plus, MessageSquare, Trash2, Settings,
  UploadCloud, Database, FileText, FileSpreadsheet,
  File, FilePieChart,
} from 'lucide-react';

function fileIcon(fileType) {
  if (!fileType) return <FileText className="w-3 h-3 text-slate-400" />;
  const t = fileType.toLowerCase();
  if (t === 'pdf') return <FilePieChart className="w-3 h-3 text-rose-400" />;
  if (t === 'xlsx' || t === 'xls' || t === 'csv') return <FileSpreadsheet className="w-3 h-3 text-emerald-400" />;
  if (t === 'docx' || t === 'doc') return <FileText className="w-3 h-3 text-blue-400" />;
  return <File className="w-3 h-3 text-slate-400" />;
}

function formatRelative(isoStr) {
  if (!isoStr) return '';
  const diff = Date.now() - new Date(isoStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export default function Sidebar({
  conversations = [],
  activeConversationId,
  onSelectConversation,
  onNewChat,
  onDeleteConversation,
  documents = [],
  onOpenUpload,
  onOpenSettings,
  isAiReady = false,
  activeView = 'upload',
}) {
  return (
    <aside className="w-72 bg-slate-900 border-r border-slate-800 flex flex-col shrink-0 select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-slate-800 flex items-center space-x-2.5">
        <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-indigo-600/30">
          <Brain className="w-4 h-4" />
        </div>
        <div>
          <h1 className="font-semibold text-xs tracking-wide text-white">Personal AI</h1>
          <p className="text-[10px] text-slate-400">Hybrid RAG &bull; Gemini</p>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="p-3 space-y-2">
        {/* Upload Documents button — primary step */}
        <button
          onClick={onOpenUpload}
          className={`w-full py-2 px-3 rounded-xl font-medium text-xs flex items-center space-x-2 transition ${
            activeView === 'upload'
              ? 'bg-indigo-600 text-white shadow shadow-indigo-600/20'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white'
          }`}
        >
          <UploadCloud className="w-3.5 h-3.5" />
          <span>Upload Documents</span>
        </button>

        {/* New Chat button */}
        <button
          onClick={onNewChat}
          className={`w-full py-2 px-3 rounded-xl font-medium text-xs flex items-center space-x-2 transition ${
            activeView === 'chat' && !activeConversationId
              ? 'bg-slate-700 text-white'
              : 'bg-slate-800/60 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
        >
          <Plus className="w-3.5 h-3.5" />
          <span>New Chat</span>
        </button>
      </div>

      {/* Conversations */}
      <div className="flex-1 overflow-y-auto px-3 py-1 space-y-0.5">
        <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider px-2 py-1 flex items-center justify-between">
          <span>Conversations</span>
          <span>{conversations.length}</span>
        </div>

        {conversations.length === 0 ? (
          <p className="text-[11px] text-slate-600 italic px-2 py-2">No chat history yet</p>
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
                onClick={(e) => { e.stopPropagation(); onDeleteConversation(c.id); }}
                className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 transition p-0.5"
                title="Delete"
              >
                <Trash2 className="w-3 h-3" />
              </button>
            </div>
          ))
        )}
      </div>

      {/* Document Knowledge Base — with file list + timestamps */}
      <div className="border-t border-slate-800 bg-slate-950/40">
        <div
          onClick={onOpenUpload}
          className="p-3 cursor-pointer group"
        >
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2 text-slate-300">
              <Database className="w-3.5 h-3.5 text-indigo-400" />
              <span className="text-xs font-semibold">Knowledge Base</span>
            </div>
            <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-indigo-950 text-indigo-300 border border-indigo-800">
              {documents.length} doc{documents.length !== 1 ? 's' : ''}
            </span>
          </div>

          {/* Recent documents with timestamps */}
          {documents.length > 0 ? (
            <div className="space-y-1">
              {documents.slice(0, 4).map((doc) => (
                <div key={doc.id} className="flex items-center justify-between space-x-1">
                  <div className="flex items-center space-x-1.5 min-w-0">
                    {fileIcon(doc.file_type)}
                    <span className="text-[10px] text-slate-400 truncate max-w-[120px]">{doc.filename}</span>
                  </div>
                  <span className="text-[9px] text-slate-600 whitespace-nowrap shrink-0">
                    {formatRelative(doc.created_at || doc.uploaded_at)}
                  </span>
                </div>
              ))}
              {documents.length > 4 && (
                <p className="text-[9px] text-slate-600 pl-5">+{documents.length - 4} more…</p>
              )}
            </div>
          ) : (
            <p className="text-[10px] text-slate-600">No documents yet — upload to get started</p>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="p-3 border-t border-slate-800 flex items-center justify-between bg-slate-900 text-xs">
        <div className="flex items-center space-x-1.5">
          <span className={`w-2 h-2 rounded-full ${isAiReady ? 'bg-emerald-400' : 'bg-amber-400 animate-pulse'}`} />
          <span className="text-[11px] text-slate-400">{isAiReady ? 'Gemini Ready' : 'Key Needed'}</span>
        </div>
        <button
          onClick={onOpenSettings}
          className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          title="Settings"
        >
          <Settings className="w-4 h-4" />
        </button>
      </div>
    </aside>
  );
}
