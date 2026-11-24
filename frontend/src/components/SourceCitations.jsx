import React, { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, FileText, CheckCircle2 } from 'lucide-react';

export default function SourceCitations({ sources = [] }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-4 pt-3 border-t border-slate-800/80">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center justify-between w-full text-xs font-medium text-slate-400 hover:text-indigo-400 transition select-none group"
      >
        <div className="flex items-center space-x-2">
          <BookOpen className="w-3.5 h-3.5 text-indigo-400" />
          <span>
            Cited {sources.length} document source{sources.length > 1 ? 's' : ''}
          </span>
        </div>
        {isOpen ? (
          <ChevronUp className="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 transition" />
        ) : (
          <ChevronDown className="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 transition" />
        )}
      </button>

      {isOpen && (
        <div className="mt-3 space-y-2.5 animate-fadeIn">
          {sources.map((src, idx) => (
            <div
              key={idx}
              className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 text-xs hover:border-slate-700 transition"
            >
              <div className="flex items-center justify-between mb-1.5 flex-wrap gap-1">
                <div className="flex items-center space-x-1.5">
                  <FileText className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                  <span className="font-semibold text-slate-200 truncate max-w-xs">
                    {src.filename || 'Document'}
                  </span>
                </div>
                <div className="flex items-center space-x-2 text-[11px]">
                  <span className="px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                    {src.source_location || 'Body'}
                  </span>
                  {src.relevance_score !== undefined && (
                    <span className="text-emerald-400 font-mono" title="Relevance confidence">
                      {Math.round(src.relevance_score * 100)}% match
                    </span>
                  )}
                </div>
              </div>
              {src.snippet && (
                <p className="text-slate-400 font-mono text-[11px] leading-relaxed line-clamp-3 bg-slate-900/60 p-2 rounded-lg border border-slate-800/60">
                  "{src.snippet}"
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
