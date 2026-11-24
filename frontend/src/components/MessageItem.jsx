import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { User, Bot, Copy, Check, Sparkles, Database, FileSpreadsheet, Layers } from 'lucide-react';
import SourceCitations from './SourceCitations';

export default function MessageItem({ message }) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const renderBadge = (source) => {
    switch (source) {
      case 'personal':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-cyan-950/80 text-cyan-300 border border-cyan-800">
            <Database className="w-2.5 h-2.5" />
            <span>Personal Knowledge</span>
          </span>
        );
      case 'spreadsheet':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-amber-950/80 text-amber-300 border border-amber-800">
            <FileSpreadsheet className="w-2.5 h-2.5" />
            <span>Spreadsheet Analysis</span>
          </span>
        );
      case 'combined':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-purple-950/80 text-purple-300 border border-purple-800">
            <Layers className="w-2.5 h-2.5" />
            <span>Combined Knowledge</span>
          </span>
        );
      case 'general':
      default:
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-950/80 text-emerald-300 border border-emerald-800">
            <Sparkles className="w-2.5 h-2.5" />
            <span>General Gemini AI</span>
          </span>
        );
    }
  };

  return (
    <div className={`flex space-x-3.5 max-w-4xl mx-auto ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="w-8 h-8 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shrink-0 mt-0.5">
          <Bot className="w-4 h-4" />
        </div>
      )}

      <div className={`flex-1 max-w-3xl ${isUser ? 'flex justify-end' : ''}`}>
        <div
          className={`rounded-2xl px-5 py-4 text-sm leading-relaxed ${
            isUser
              ? 'bg-indigo-600 text-white rounded-tr-sm max-w-xl shadow-md'
              : 'bg-slate-900 border border-slate-800 rounded-tl-sm text-slate-100 shadow-sm'
          }`}
        >
          {/* Header for Assistant Messages */}
          {!isUser && (
            <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-800/80">
              <div className="flex items-center space-x-2">
                <span className="font-semibold text-xs text-slate-300">Personal AI</span>
                {renderBadge(message.knowledge_source)}
              </div>
              <button
                onClick={handleCopy}
                className="text-slate-400 hover:text-slate-200 transition flex items-center space-x-1 text-xs"
                title="Copy response"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span className="text-[11px]">{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
          )}

          {/* Content Body */}
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose prose-invert prose-sm max-w-none prose-headings:font-semibold prose-headings:text-slate-100 prose-table:border prose-table:border-slate-800 prose-th:bg-slate-800/60 prose-th:p-2 prose-td:p-2 prose-td:border prose-td:border-slate-800 prose-code:text-indigo-300 prose-code:bg-slate-800/70 prose-code:px-1 prose-code:py-0.5 prose-code:rounded">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}

          {/* Source Citations */}
          {!isUser && message.sources && message.sources.length > 0 && (
            <SourceCitations sources={message.sources} />
          )}
        </div>
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-xl bg-indigo-600 flex items-center justify-center text-white shrink-0 mt-0.5 shadow-sm">
          <User className="w-4 h-4" />
        </div>
      )}
    </div>
  );
}
