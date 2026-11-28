import React, { useRef, useEffect } from 'react';
import {
  Send, Sparkles, UploadCloud, FileText,
  FileSpreadsheet, HelpCircle, Loader2, Trash2, FilePlus2,
} from 'lucide-react';
import MessageItem from './MessageItem';

function formatTime(isoStr) {
  if (!isoStr) return '';
  return new Date(isoStr).toLocaleString('en-IN', {
    day: '2-digit', month: 'short',
    hour: '2-digit', minute: '2-digit',
  });
}

// Inline system event card shown in the message list when a doc is added during chat
function DocAddedEvent({ message }) {
  return (
    <div className="flex items-center justify-center my-2">
      <div className="flex items-center space-x-2 px-4 py-2 rounded-full bg-indigo-950/60 border border-indigo-800/60 text-[11px] text-indigo-300">
        <FilePlus2 className="w-3.5 h-3.5 shrink-0" />
        <span>
          <span className="font-semibold">{message.content}</span>
          {' '}added to knowledge base
        </span>
        <span className="text-indigo-500 text-[10px]">{formatTime(message.timestamp)}</span>
      </div>
    </div>
  );
}

export default function ChatArea({
  messages = [],
  activeConversationTitle = 'New Conversation',
  onSendMessage,
  isLoading = false,
  onOpenUpload,
  onClearChat,
  documents = [],
}) {
  const [input, setInput] = React.useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    onSendMessage(input.trim());
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit(e); }
  };

  const handleInputResize = (e) => {
    setInput(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 140)}px`;
  };

  return (
    <div className="flex-1 flex flex-col bg-slate-950 overflow-hidden relative h-full">
      {/* Header */}
      <div className="h-14 border-b border-slate-800 bg-slate-900/40 backdrop-blur px-6 flex items-center justify-between shrink-0">
        <div className="flex items-center space-x-2.5">
          <span className="w-2 h-2 rounded-full bg-indigo-500" />
          <h2 className="text-xs font-semibold text-slate-200 truncate max-w-md">
            {activeConversationTitle}
          </h2>
        </div>
        <div className="flex items-center space-x-2">
          {/* Quick upload button during chat */}
          <button
            onClick={onOpenUpload}
            className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg text-slate-400 hover:text-indigo-400 hover:bg-slate-800 transition text-xs"
            title="Manage documents"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{documents.length} doc{documents.length !== 1 ? 's' : ''}</span>
          </button>
          <button
            onClick={onClearChat}
            className="text-slate-400 hover:text-rose-400 transition text-xs flex items-center space-x-1"
            title="Clear conversation"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Clear</span>
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="max-w-2xl mx-auto my-12 text-center space-y-5 animate-fadeIn">
            <div className="w-14 h-14 rounded-2xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30 mx-auto flex items-center justify-center">
              <Sparkles className="w-7 h-7" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white tracking-tight">Personal AI Assistant</h2>
              <p className="text-xs text-slate-400 max-w-md mx-auto mt-1 leading-relaxed">
                {documents.length > 0
                  ? `${documents.length} document${documents.length > 1 ? 's' : ''} loaded. Ask me anything about them, or any general question.`
                  : 'No documents loaded yet. Click "Upload Documents" in the sidebar to add files, then ask questions about them.'}
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-4 text-left max-w-xl mx-auto">
              <button
                onClick={() => onSendMessage('Summarize key points from my uploaded documents.')}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-800/80 border border-slate-800 text-xs text-slate-300 transition group"
              >
                <FileText className="w-4 h-4 text-rose-400 mb-2 group-hover:scale-110 transition" />
                <p className="font-semibold text-slate-200">Document Summary</p>
                <p className="text-[11px] text-slate-500 mt-1">"Summarize key points from my documents."</p>
              </button>
              <button
                onClick={() => onSendMessage('Calculate total sales and find the highest performing region.')}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-800/80 border border-slate-800 text-xs text-slate-300 transition group"
              >
                <FileSpreadsheet className="w-4 h-4 text-emerald-400 mb-2 group-hover:scale-110 transition" />
                <p className="font-semibold text-slate-200">Excel Analysis</p>
                <p className="text-[11px] text-slate-500 mt-1">"Calculate total sales and highest region."</p>
              </button>
              <button
                onClick={() => onSendMessage('What is retrieval-augmented generation (RAG)?')}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-800/80 border border-slate-800 text-xs text-slate-300 transition group"
              >
                <HelpCircle className="w-4 h-4 text-cyan-400 mb-2 group-hover:scale-110 transition" />
                <p className="font-semibold text-slate-200">General Knowledge</p>
                <p className="text-[11px] text-slate-500 mt-1">"What is retrieval-augmented generation?"</p>
              </button>
            </div>
          </div>
        ) : (
          messages.map((m, idx) =>
            m.role === 'system_event'
              ? <DocAddedEvent key={m.id || idx} message={m} />
              : <MessageItem key={m.id || idx} message={m} />
          )
        )}

        {isLoading && (
          <div className="flex space-x-3.5 max-w-4xl mx-auto justify-start animate-fadeIn">
            <div className="w-8 h-8 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0">
              <Loader2 className="w-4 h-4 animate-spin" />
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-2xl rounded-tl-sm px-5 py-3.5 text-xs text-slate-400 flex items-center space-x-2">
              <span>Retrieving from ChromaDB &amp; generating AI response…</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-slate-800 bg-slate-900/60 backdrop-blur shrink-0">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto flex items-end space-x-2.5">
          <button
            type="button"
            onClick={onOpenUpload}
            className="p-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-indigo-400 transition shrink-0"
            title="Upload more documents"
          >
            <UploadCloud className="w-4 h-4" />
          </button>
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={handleInputResize}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything about your documents or general knowledge… (Shift+Enter for new line)"
              className="w-full bg-slate-800/90 border border-slate-700 focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 rounded-xl px-4 py-3 text-xs text-slate-100 placeholder-slate-500 resize-none outline-none transition max-h-36 overflow-y-auto"
            />
          </div>
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="h-10 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white font-medium text-xs flex items-center justify-center space-x-1.5 transition shadow-md shadow-indigo-600/20 shrink-0"
          >
            <span>Ask</span>
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
        <div className="text-center mt-2">
          <p className="text-[10px] text-slate-500">
            Hybrid RAG &bull; Google Gemini Flash &amp; Embedding &bull; SQLite &amp; ChromaDB
          </p>
        </div>
      </div>
    </div>
  );
}
