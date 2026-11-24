import React, { useState } from 'react';
import { X, UploadCloud, Trash2, RefreshCw, FileText, CheckCircle2, AlertCircle, Clock } from 'lucide-react';
import { api } from '../services/api';

export default function DocumentManagerModal({ isOpen, onClose, documents = [], onDocumentsChanged }) {
  const [isUploading, setIsUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);
  const [processingId, setProcessingId] = useState(null);

  if (!isOpen) return null;

  const handleFileUpload = async (files) => {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    setStatusMsg(null);

    for (let i = 0; i < files.length; i++) {
      try {
        await api.uploadDocument(files[i]);
      } catch (err) {
        setStatusMsg({
          type: 'error',
          text: `Error uploading '${files[i].name}': ${err.response?.data?.detail || err.message}`,
        });
      }
    }

    setIsUploading(false);
    if (onDocumentsChanged) onDocumentsChanged();
  };

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Are you sure you want to delete '${filename}'? This will remove all associated vector embeddings.`)) {
      return;
    }
    try {
      await api.deleteDocument(docId);
      if (onDocumentsChanged) onDocumentsChanged();
    } catch (err) {
      alert(`Delete failed: ${err.response?.data?.detail || err.message}`);
    }
  };

  const handleReprocess = async (docId) => {
    setProcessingId(docId);
    try {
      await api.reprocessDocument(docId);
      if (onDocumentsChanged) onDocumentsChanged();
    } catch (err) {
      alert(`Reprocess failed: ${err.response?.data?.detail || err.message}`);
    } finally {
      setProcessingId(null);
    }
  };

  const formatSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-3xl p-6 shadow-2xl relative flex flex-col max-h-[85vh]">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-white transition"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center space-x-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center">
            <UploadCloud className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-white">Document Knowledge Base</h3>
            <p className="text-xs text-slate-400">
              Manage personal documents indexed into SQLite &amp; ChromaDB
            </p>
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

        {/* Upload Zone */}
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            handleFileUpload(e.dataTransfer.files);
          }}
          className="border-2 border-dashed border-slate-700 hover:border-indigo-500 rounded-xl p-5 text-center cursor-pointer transition bg-slate-950/40 group mb-4"
          onClick={() => document.getElementById('modalFileInput').click()}
        >
          <input
            type="file"
            id="modalFileInput"
            className="hidden"
            multiple
            accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.pptx,.txt,.md,.json"
            onChange={(e) => handleFileUpload(e.target.files)}
          />
          <UploadCloud className="w-8 h-8 text-slate-500 group-hover:text-indigo-400 transition mx-auto mb-2" />
          <p className="text-xs text-slate-200 font-medium">Click or drag &amp; drop files to upload</p>
          <p className="text-[11px] text-slate-500 mt-1">
            Supported: PDF, Word (.docx), Excel (.xlsx, .csv), PowerPoint (.pptx), Text, Markdown
          </p>
          {isUploading && (
            <div className="mt-2 text-indigo-400 text-xs font-semibold flex items-center justify-center space-x-1.5">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Parsing, chunking, and generating vector embeddings...</span>
            </div>
          )}
        </div>

        {/* Document Table */}
        <div className="flex-1 overflow-y-auto border border-slate-800 rounded-xl bg-slate-950/40">
          {documents.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-500">
              <FileText className="w-8 h-8 text-slate-600 mx-auto mb-2 opacity-50" />
              No documents currently indexed in the knowledge base.
            </div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-800/60 text-slate-400 border-b border-slate-800 font-medium">
                <tr>
                  <th className="p-3">Document</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Size</th>
                  <th className="p-3">Chunks</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-900/60 transition">
                    <td className="p-3 font-medium text-slate-200 truncate max-w-[200px]" title={doc.filename}>
                      {doc.filename}
                    </td>
                    <td className="p-3 uppercase text-[10px] font-mono text-slate-400">{doc.file_type}</td>
                    <td className="p-3 text-slate-400">{formatSize(doc.file_size)}</td>
                    <td className="p-3 font-mono">{doc.total_chunks || 0}</td>
                    <td className="p-3">
                      <span
                        className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-medium ${
                          doc.processing_status === 'completed'
                            ? 'bg-emerald-950/80 text-emerald-300 border border-emerald-800'
                            : doc.processing_status === 'processing'
                            ? 'bg-indigo-950/80 text-indigo-300 border border-indigo-800 animate-pulse'
                            : 'bg-rose-950/80 text-rose-300 border border-rose-800'
                        }`}
                      >
                        {doc.processing_status === 'completed' && <CheckCircle2 className="w-2.5 h-2.5" />}
                        {doc.processing_status === 'processing' && <Clock className="w-2.5 h-2.5" />}
                        {doc.processing_status === 'failed' && <AlertCircle className="w-2.5 h-2.5" />}
                        <span className="capitalize">{doc.processing_status}</span>
                      </span>
                    </td>
                    <td className="p-3 text-right space-x-2">
                      <button
                        onClick={() => handleReprocess(doc.id)}
                        disabled={processingId === doc.id}
                        className="text-slate-400 hover:text-indigo-400 transition"
                        title="Reprocess Document"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${processingId === doc.id ? 'animate-spin' : ''}`} />
                      </button>
                      <button
                        onClick={() => handleDelete(doc.id, doc.filename)}
                        className="text-slate-400 hover:text-rose-400 transition"
                        title="Delete Document & Embeddings"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
