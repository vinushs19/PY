import React, { useState, useEffect, useCallback } from 'react';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import DocumentUploadPanel from './components/DocumentUploadPanel';
import SettingsModal from './components/SettingsModal';
import { api } from './services/api';

export default function App() {
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [isAiReady, setIsAiReady] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  // "upload" = document upload panel, "chat" = conversation view
  const [view, setView] = useState('upload');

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

  // Called after any document upload/delete — refreshes doc list and
  // injects a system event into the active conversation messages.
  const handleDocumentsChanged = useCallback(async (newDocName = null) => {
    try {
      const docs = await api.getDocuments();
      setDocuments(docs);

      // If we're in chat view and a new doc was uploaded, inject a notification
      if (newDocName && view === 'chat') {
        const eventMsg = {
          id: `doc-event-${Date.now()}`,
          role: 'system_event',
          content: newDocName,
          timestamp: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, eventMsg]);
      }
    } catch (err) {
      console.error('Failed to refresh documents:', err);
    }
  }, [view]);

  const handleSelectConversation = async (convId) => {
    setActiveConversationId(convId);
    setView('chat');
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
    setView('chat');
  };

  const handleDeleteConversation = async (convId) => {
    try {
      await api.deleteConversation(convId);
      setConversations((prev) => prev.filter((c) => c.id !== convId));
      if (activeConversationId === convId) {
        setActiveConversationId(null);
        setMessages([]);
        setView('upload');
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  const handleSendMessage = async (queryText) => {
    setIsLoading(true);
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
        documents={documents}
        onOpenUpload={() => setView('upload')}
        onOpenSettings={() => setIsSettingsOpen(true)}
        isAiReady={isAiReady}
        activeView={view}
      />

      <main className="flex-1 overflow-hidden">
        {view === 'upload' ? (
          <DocumentUploadPanel
            documents={documents}
            onDocumentsChanged={handleDocumentsChanged}
            onStartChat={handleNewChat}
          />
        ) : (
          <ChatArea
            messages={messages}
            activeConversationTitle={activeTitle}
            onSendMessage={handleSendMessage}
            isLoading={isLoading}
            onOpenUpload={() => setView('upload')}
            onClearChat={() => { setMessages([]); setActiveConversationId(null); }}
            documents={documents}
          />
        )}
      </main>

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSettingsUpdated={loadInitialData}
      />
    </div>
  );
}
