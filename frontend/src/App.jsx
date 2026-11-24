import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import DocumentManagerModal from './components/DocumentManagerModal';
import SettingsModal from './components/SettingsModal';
import { api } from './services/api';

export default function App() {
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [isAiReady, setIsAiReady] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isDocManagerOpen, setIsDocManagerOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      const [convs, docs, health] = await Promise.all([
        api.getConversations(),
        api.getDocuments(),
        api.getHealth(),
      ]);
      setConversations(convs);
      setDocuments(docs);
      setIsAiReady(Boolean(health.ai_configured));
    } catch (err) {
      console.error('Initial load failed:', err);
    }
  };

  const handleSelectConversation = async (convId) => {
    setActiveConversationId(convId);
    try {
      const data = await api.getConversationHistory(convId);
      setMessages(data.messages || []);
    } catch (err) {
      console.error('Failed to load conversation history:', err);
    }
  };

  const handleNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
  };

  const handleDeleteConversation = async (convId) => {
    try {
      await api.deleteConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (activeConversationId === convId) {
        handleNewChat();
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  const handleSendMessage = async (queryText) => {
    setIsLoading(true);

    // Optimistically add user message
    const tempUserMsg = {
      id: Date.now().toString(),
      role: 'user',
      content: queryText,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const response = await api.sendMessage({
        query: queryText,
        conversationId: activeConversationId,
      });

      const assistantMsg = {
        id: response.message_id || (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.answer,
        knowledge_source: response.knowledge_source,
        sources: response.sources || [],
        timestamp: response.timestamp || new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setActiveConversationId(response.conversation_id);

      // Refresh conversations list to update title and order
      const convs = await api.getConversations();
      setConversations(convs);
    } catch (err) {
      const errorMsg = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `**Error:** ${err.response?.data?.detail || err.message}\n\n*Please verify your Gemini API key in Settings.*`,
        knowledge_source: 'general',
        sources: [],
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const refreshDocuments = async () => {
    try {
      const docs = await api.getDocuments();
      setDocuments(docs);
    } catch (err) {
      console.error('Failed to refresh documents:', err);
    }
  };

  const activeTitle =
    conversations.find((c) => c.id === activeConversationId)?.title || 'New Conversation';

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100 font-sans">
      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
        onDeleteConversation={handleDeleteConversation}
        documentsCount={documents.length}
        onOpenDocManager={() => setIsDocManagerOpen(true)}
        onOpenSettings={() => setIsSettingsOpen(true)}
        isAiReady={isAiReady}
      />

      <ChatArea
        messages={messages}
        activeConversationTitle={activeTitle}
        onSendMessage={handleSendMessage}
        isLoading={isLoading}
        onOpenDocManager={() => setIsDocManagerOpen(true)}
        onClearChat={handleNewChat}
      />

      <DocumentManagerModal
        isOpen={isDocManagerOpen}
        onClose={() => setIsDocManagerOpen(false)}
        documents={documents}
        onDocumentsChanged={refreshDocuments}
      />

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSettingsUpdated={loadInitialData}
      />
    </div>
  );
}
