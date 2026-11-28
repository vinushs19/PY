import React, { useState } from 'react';
import {
  UploadCloud, Trash2, RefreshCw, FileText, CheckCircle2,
  AlertCircle, Clock, MessageSquarePlus, FileSpreadsheet,
  File, FilePieChart, FileJson,
} from 'lucide-react';
import { api } from '../services/api';

function fileIcon(fileType) {
  if (!fileType) return <FileText className="w-4 h-4 text-slate-400" />;
  const t = fileType.toLowerCase();
  if (t === 'pdf') return <FilePieChart className="w-4 h-4 text-rose-400" />;
  if (t === 'xlsx' || t === 'xls' || t === 'csv')
    return <FileSpreadsheet className="w-4 h-4 text-emerald-400" />;
  if (t === 'docx' || t === 'doc')
    return <FileText className="w-4 h-4 text-blue-400" />;
  if (t === 'json') return <FileJson className="w-4 h-4 text-yellow-400" />;
  return <File className="w-4 h-4 text-slate-400" />;
}

function formatSize(bytes) {
  if (!bytes) return '—';
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function formatDate(isoStr) {
  if (!isoStr) return '—';
  const d = new Date(isoStr);
  return d.toLocaleString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  });
}

export default function DocumentUploadPanel({ documents = [], onDocumentsChanged, onStartChat }) {
  const [isUploading, setIsUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);
  const [processingId, setProcessingId] = useState(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleFileUpload = async (files) => {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    setStatusMsg(null);
    let uploaded = [];
    let errors = [];

    for (let i = 0; i < files.length; i++) {
      try {
        await api.uploadDocument(files[i]);
        uploaded.push(files[i].name);
      } catch (err) {
        errors.push(`${files[i].name}: ${err.response?.data?.detail || err.message}`);
      }
    }

    setIsUploading(false);

    if (uploaded.length > 0) {
      setStatusMsg({ type: 'success', text: `✅ Uploaded: ${uploaded.join(', ')}` });
      // Notify parent with last uploaded filename for chat event
      onDocumentsChanged(uploaded[uploaded.length - 1]);
    }
    if (errors.length > 0) {
      setStatusMsg({ type: 'error', text: errors.join(' | ') });
    }
  };

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Delete '${filename}'? This removes all vector embeddings too.`)) return;
    try {
      await api.deleteDocument(docId);
      onDocumentsChanged(null);
      setStatusMsg({ type: 'success', text: `Deleted '${filename}'` });
    } catch (err) {
      setStatusMsg({ type: 'error', text: `Delete failed: ${err.response?.data?.detail || err.message}` });
    }
  };

  const handleReprocess = async (docId, filename) => {
    setProcessingId(docId);
    try {
      await api.reprocessDocument(docId);
      onDocumentsChanged(null);
      setStatusMsg({ type: 'success', text: `Reprocessed '${filename}'` });
    } catch (err) {
      setStatusMsg({ type: 'error', text: `Reprocess failed: ${err.response?.data?.detail || err.message}` });
    } finally {
      setProcessingId(null);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950">
      {/* Header */}
      <div className="h-14 border-b border-slate-800 bg-slate-900/40 backdrop-blur px-6 flex items-center justify-between shrink-0">
        <div className="flex items-center space-x-2.5">
          <span className="w-2 h-2 rounded-full bg-indigo-500" />
          <h2 className="text-xs font-semibold text-slate-200">Knowledge Base — Upload Documents</h2>
        </div>
        <button
          onClick={onStartChat}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium transition shadow shadow-indigo-600/20"
        >
          <MessageSquarePlus className="w-3.5 h-3.5" />
          <span>Start Chat</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-6 max-w-4xl mx-auto w-full space-y-6">

        {/* Status banner */}
        {statusMsg && (
          <div className={`p-3 rounded-xl text-xs flex items-start space-x-2 ${
            statusMsg.type === 'success'
              ? 'bg-emerald-950/50 border border-emerald-800 text-emerald-300'
              : 'bg-rose-950/50 border border-rose-800 text-rose-300'
          }`}>
            {statusMsg.type === 'success'
              ? <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              : <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />}
            <span>{statusMsg.text}</span>
          </div>
        )}

        {/* Upload Zone */}
        <div
          onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
          onDragLeave={() => setIsDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragOver(false);
            handleFileUpload(e.dataTransfer.files);
          }}
          onClick={() => document.getElementById('panelFileInput').click()}
          className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all ${
            isDragOver
              ? 'border-indigo-400 bg-indigo-950/30 scale-[1.01]'
              : 'border-slate-700 hover:border-indigo-500 bg-slate-900/40 hover:bg-slate-900/60'
          }`}
        >
          <input
            type="file" id="panelFileInput" className="hidden" multiple
            accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.pptx,.txt,.md,.json"
            onChange={(e) => handleFileUpload(e.target.files)}
          />
          <UploadCloud className={`w-12 h-12 mx-auto mb-3 transition-colors ${
            isDragOver ? 'text-indigo-400' : 'text-slate-500'
          }`} />
          <p className="text-sm font-semibold text-slate-200 mb-1">
            {isDragOver ? 'Drop files here' : 'Click or drag & drop files to upload'}
          </p>
          <p className="text-[11px] text-slate-500">
            PDF · Word (.docx) · Excel (.xlsx, .csv) · PowerPoint (.pptx) · Text · Markdown · JSON
          </p>
          {isUploading && (
            <div className="mt-4 text-indigo-400 text-xs font-medium flex items-center justify-center space-x-2">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Parsing, chunking & generating embeddings…</span>
            </div>
          )}
        </div>

        {/* Document List */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Indexed Documents
            </h3>
            <span className="text-[11px] text-slate-500">
              {documents.length} file{documents.length !== 1 ? 's' : ''} in knowledge base
            </span>
          </div>

          {documents.length === 0 ? (
            <div className="border border-slate-800 rounded-2xl p-10 text-center bg-slate-900/30">
              <FileText className="w-10 h-10 text-slate-700 mx-auto mb-3" />
              <p className="text-xs text-slate-500">No documents uploaded yet.</p>
              <p className="text-[11px] text-slate-600 mt-1">
                Upload files above, then click <span className="text-indigo-400 font-medium">Start Chat</span> to begin.
              </p>
            </div>
          ) : (
            <div className="border border-slate-800 rounded-2xl overflow-hidden bg-slate-900/30">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="p-3">Document</th>
                    <th className="p-3">Size</th>
                    <th className="p-3">Chunks</th>
                    <th className="p-3">Uploaded</th>
                    <th className="p-3">Status</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-slate-300">
                  {documents.map((doc) => (
                    <tr key={doc.id} className="hover:bg-slate-800/30 transition">
                      <td className="p-3">
                        <div className="flex items-center space-x-2 min-w-0">
                          {fileIcon(doc.file_type)}
                          <span className="font-medium text-slate-200 truncate max-w-[200px]" title={doc.filename}>
                            {doc.filename}
                          </span>
                        </div>
                      </td>
                      <td className="p-3 text-slate-400">{formatSize(doc.file_size)}</td>
                      <td className="p-3 font-mono text-slate-400">{doc.total_chunks || 0}</td>
                      <td className="p-3 text-slate-400 whitespace-nowrap">
                        {formatDate(doc.created_at || doc.uploaded_at)}
                      </td>
                      <td className="p-3">
                        <span className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium ${
                          doc.processing_status === 'completed'
                            ? 'bg-emerald-950/80 text-emerald-300 border border-emerald-800'
                            : doc.processing_status === 'processing'
                            ? 'bg-indigo-950/80 text-indigo-300 border border-indigo-800 animate-pulse'
                            : 'bg-rose-950/80 text-rose-300 border border-rose-800'
                        }`}>
                          {doc.processing_status === 'completed' && <CheckCircle2 className="w-2.5 h-2.5" />}
                          {doc.processing_status === 'processing' && <Clock className="w-2.5 h-2.5" />}
                          {doc.processing_status === 'failed' && <AlertCircle className="w-2.5 h-2.5" />}
                          <span className="capitalize">{doc.processing_status}</span>
                        </span>
                      </td>
                      <td className="p-3 text-right space-x-3">
                        <button
                          onClick={() => handleReprocess(doc.id, doc.filename)}
                          disabled={processingId === doc.id}
                          className="text-slate-400 hover:text-indigo-400 transition"
                          title="Reprocess"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${processingId === doc.id ? 'animate-spin' : ''}`} />
                        </button>
                        <button
                          onClick={() => handleDelete(doc.id, doc.filename)}
                          className="text-slate-400 hover:text-rose-400 transition"
                          title="Delete"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* CTA */}
        {documents.length > 0 && (
          <div className="text-center pt-2 pb-6">
            <button
              onClick={onStartChat}
              className="inline-flex items-center space-x-2 px-6 py-3 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold transition shadow-lg shadow-indigo-600/25"
            >
              <MessageSquarePlus className="w-4 h-4" />
              <span>Start Chatting with Your Documents</span>
            </button>
            <p className="text-[11px] text-slate-500 mt-2">
              You can also upload more documents at any time during the conversation.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
