import axios from 'axios';

const API_BASE = '/api';

const client = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  // System APIs
  getHealth: async () => {
    const res = await client.get('/health');
    return res.data;
  },
  getSettings: async () => {
    const res = await client.get('/settings');
    return res.data;
  },
  updateSettings: async (settings) => {
    const res = await client.post('/settings', settings);
    return res.data;
  },
  resetTokenUsage: async () => {
    const res = await client.post('/settings/reset-tokens');
    return res.data;
  },
  testApiKey: async ({ slot, apiKey }) => {
    const res = await client.post('/settings/test-key', { slot, api_key: apiKey });
    return res.data;
  },
  getModelStatus: async () => {
    const res = await client.get('/models/status');
    return res.data;
  },

  // Document APIs
  getDocuments: async () => {
    const res = await client.get('/documents');
    return res.data.documents || [];
  },
  getDocumentDetails: async (id) => {
    const res = await client.get(`/documents/${id}`);
    return res.data;
  },
  uploadDocument: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await client.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return res.data;
  },
  deleteDocument: async (id) => {
    const res = await client.delete(`/documents/${id}`);
    return res.data;
  },
  reprocessDocument: async (id) => {
    const res = await client.post(`/documents/${id}/reprocess`);
    return res.data;
  },

  // Chat APIs
  sendMessage: async ({ query, conversationId, documentId }) => {
    const res = await client.post('/chat', {
      query,
      conversation_id: conversationId || null,
      document_id: documentId || null,
    });
    return res.data;
  },
  getConversations: async () => {
    const res = await client.get('/chat/history');
    return res.data.conversations || [];
  },
  getConversationHistory: async (id) => {
    const res = await client.get(`/chat/${id}`);
    return res.data;
  },
  deleteConversation: async (id) => {
    const res = await client.delete(`/chat/${id}`);
    return res.data;
  },
};
