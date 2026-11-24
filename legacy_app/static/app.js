// State
let currentConversationId = null;
let isGenerating = false;

// DOM Elements
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const apiKeyStatusBadge = document.getElementById("apiKeyStatusBadge");
const openSettingsBtn = document.getElementById("openSettingsBtn");
const closeSettingsBtn = document.getElementById("closeSettingsBtn");
const settingsModal = document.getElementById("settingsModal");
const apiKeyInput = document.getElementById("apiKeyInput");
const saveApiKeyBtn = document.getElementById("saveApiKeyBtn");

const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const uploadProgress = document.getElementById("uploadProgress");
const uploadStatusMessage = document.getElementById("uploadStatusMessage");
const documentsList = document.getElementById("documentsList");
const docCount = document.getElementById("docCount");
const refreshDocsBtn = document.getElementById("refreshDocsBtn");

const messagesContainer = document.getElementById("messagesContainer");
const welcomeHero = document.getElementById("welcomeHero");
const chatForm = document.getElementById("chatForm");
const queryInput = document.getElementById("queryInput");
const sendBtn = document.getElementById("sendBtn");
const activeChatTitle = document.getElementById("activeChatTitle");
const clearChatBtn = document.getElementById("clearChatBtn");
const newChatBtn = document.getElementById("newChatBtn");
const conversationsList = document.getElementById("conversationsList");

// --- Initialization ---
document.addEventListener("DOMContentLoaded", () => {
  checkStatus();
  loadDocuments();
  loadConversations();
  setupEventListeners();
  autoResizeTextarea(queryInput);
});

function setupEventListeners() {
  // Settings modal
  openSettingsBtn.addEventListener("click", () => settingsModal.classList.remove("hidden"));
  closeSettingsBtn.addEventListener("click", () => settingsModal.classList.add("hidden"));
  saveApiKeyBtn.addEventListener("click", saveApiKey);

  // File upload drag & drop
  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", handleFileSelect);

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("border-indigo-500", "bg-indigo-950/20");
  });
  dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("border-indigo-500", "bg-indigo-950/20");
  });
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("border-indigo-500", "bg-indigo-950/20");
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      uploadFiles(e.dataTransfer.files);
    }
  });

  refreshDocsBtn.addEventListener("click", loadDocuments);
  newChatBtn.addEventListener("click", startNewChat);
  clearChatBtn.addEventListener("click", clearCurrentChat);

  // Chat submit
  chatForm.addEventListener("submit", handleChatSubmit);
  queryInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      chatForm.dispatchEvent(new Event("submit"));
    }
  });

  // Starter prompts
  document.querySelectorAll(".starter-prompt").forEach((btn) => {
    btn.addEventListener("click", () => {
      const text = btn.innerText.replace(/"/g, "").trim();
      queryInput.value = text;
      autoResizeTextarea(queryInput);
      queryInput.focus();
    });
  });
}

function autoResizeTextarea(el) {
  el.addEventListener("input", () => {
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 140) + "px";
  });
}

// --- API Status & Key ---
async function checkStatus() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();
    if (data.has_api_key) {
      statusDot.className = "w-2 h-2 rounded-full bg-emerald-400";
      statusText.innerText = "Gemini AI Ready";
      statusText.className = "text-emerald-400";
    } else {
      statusDot.className = "w-2 h-2 rounded-full bg-amber-400 animate-pulse";
      statusText.innerText = "API Key Needed";
      statusText.className = "text-amber-400";
    }
    docCount.innerText = data.total_documents || "0";
  } catch (err) {
    statusDot.className = "w-2 h-2 rounded-full bg-rose-400";
    statusText.innerText = "Offline";
    statusText.className = "text-rose-400";
  }
}

async function saveApiKey() {
  const key = apiKeyInput.value.trim();
  if (!key) {
    alert("Please enter a valid API key.");
    return;
  }
  try {
    const res = await fetch("/api/settings/api-key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: key })
    });
    if (!res.ok) throw new Error("Failed to save key");
    settingsModal.classList.add("hidden");
    apiKeyInput.value = "";
    checkStatus();
    alert("API Key saved successfully!");
  } catch (err) {
    alert("Error saving API Key: " + err.message);
  }
}

// --- File Upload & Ingestion ---
function handleFileSelect(e) {
  if (e.target.files && e.target.files.length > 0) {
    uploadFiles(e.target.files);
    e.target.value = "";
  }
}

async function uploadFiles(files) {
  uploadProgress.classList.remove("hidden");

  for (let i = 0; i < files.length; i++) {
    const file = files[i];
    uploadStatusMessage.innerText = `Ingesting ${file.name} (${i + 1}/${files.length})...`;
    
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/upload", {
        method: "POST",
        body: formData
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Upload failed");
      }
    } catch (err) {
      alert(`Error uploading ${file.name}: ${err.message}`);
    }
  }

  uploadProgress.classList.add("hidden");
  loadDocuments();
  checkStatus();
}

// --- Documents List ---
async function loadDocuments() {
  try {
    const res = await fetch("/api/documents");
    const data = await res.json();
    renderDocuments(data.documents || []);
    docCount.innerText = (data.documents || []).length;
  } catch (err) {
    console.error("Failed to load documents", err);
  }
}

function getFileIcon(type) {
  switch (type.toLowerCase()) {
    case "pdf":
      return '<i class="fa-solid fa-file-pdf text-rose-400"></i>';
    case "xlsx":
    case "xlsm":
    case "csv":
      return '<i class="fa-solid fa-file-excel text-emerald-400"></i>';
    case "docx":
    case "doc":
      return '<i class="fa-solid fa-file-word text-blue-400"></i>';
    case "json":
      return '<i class="fa-solid fa-file-code text-amber-400"></i>';
    default:
      return '<i class="fa-solid fa-file-lines text-slate-400"></i>';
  }
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function renderDocuments(docs) {
  if (docs.length === 0) {
    documentsList.innerHTML = `
      <div class="text-center py-6 text-slate-500 text-xs">
        <i class="fa-regular fa-folder-open text-2xl mb-2 text-slate-600 block"></i>
        No documents ingested yet.<br/>Upload documents to begin querying.
      </div>
    `;
    return;
  }

  documentsList.innerHTML = docs
    .map(
      (doc) => `
    <div class="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800 hover:border-slate-700 transition flex items-start justify-between space-x-2 group">
      <div class="flex items-start space-x-2 min-w-0">
        <div class="text-base mt-0.5 shrink-0">${getFileIcon(doc.file_type)}</div>
        <div class="min-w-0">
          <p class="text-xs font-medium text-slate-200 truncate" title="${doc.filename}">${doc.filename}</p>
          <div class="flex items-center space-x-2 mt-1 text-[10px] text-slate-400">
            <span>${doc.total_chunks} chunks</span>
            <span>&bull;</span>
            <span>${formatBytes(doc.file_size)}</span>
          </div>
          ${doc.summary ? `<p class="text-[10px] text-slate-500 line-clamp-1 mt-1">${doc.summary}</p>` : ""}
        </div>
      </div>
      <button onclick="deleteDoc('${doc.id}')" class="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 text-xs p-1 transition" title="Delete Document">
        <i class="fa-regular fa-trash-can"></i>
      </button>
    </div>
  `
    )
    .join("");
}

async function deleteDoc(docId) {
  if (!confirm("Are you sure you want to remove this document from the database?")) return;
  try {
    const res = await fetch(`/api/documents/${docId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Delete failed");
    loadDocuments();
    checkStatus();
  } catch (err) {
    alert("Error deleting document: " + err.message);
  }
}

// --- Conversations ---
async function loadConversations() {
  try {
    const res = await fetch("/api/conversations");
    const data = await res.json();
    renderConversations(data.conversations || []);
  } catch (err) {
    console.error("Failed to load conversations", err);
  }
}

function renderConversations(convs) {
  if (convs.length === 0) {
    conversationsList.innerHTML = `<p class="text-[10px] text-slate-500 italic">No previous chats</p>`;
    return;
  }
  conversationsList.innerHTML = convs
    .map(
      (c) => `
    <div onclick="switchConversation('${c.id}', '${escapeHtml(c.title)}')" class="p-1.5 rounded text-xs text-slate-300 hover:bg-slate-800 cursor-pointer flex items-center justify-between group ${c.id === currentConversationId ? "bg-slate-800 text-indigo-300" : ""}">
      <span class="truncate pr-1">${escapeHtml(c.title)}</span>
      <button onclick="deleteConversationItem(event, '${c.id}')" class="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 text-[10px]">
        <i class="fa-solid fa-xmark"></i>
      </button>
    </div>
  `
    )
    .join("");
}

async function switchConversation(id, title) {
  currentConversationId = id;
  activeChatTitle.innerText = title;
  welcomeHero.classList.add("hidden");
  try {
    const res = await fetch(`/api/conversations/${id}/messages`);
    const data = await res.json();
    messagesContainer.innerHTML = "";
    (data.messages || []).forEach((m) => {
      appendMessage(m.role, m.content, m.sources);
    });
    loadConversations();
  } catch (err) {
    console.error("Failed to fetch messages", err);
  }
}

async function deleteConversationItem(e, id) {
  e.stopPropagation();
  try {
    await fetch(`/api/conversations/${id}`, { method: "DELETE" });
    if (currentConversationId === id) {
      startNewChat();
    }
    loadConversations();
  } catch (err) {
    console.error(err);
  }
}

function startNewChat() {
  currentConversationId = null;
  activeChatTitle.innerText = "New Conversation";
  messagesContainer.innerHTML = "";
  messagesContainer.appendChild(welcomeHero);
  welcomeHero.classList.remove("hidden");
  loadConversations();
}

function clearCurrentChat() {
  if (currentConversationId) {
    deleteConversationItem(new Event("click"), currentConversationId);
  } else {
    startNewChat();
  }
}

// --- Chat Handling ---
async function handleChatSubmit(e) {
  e.preventDefault();
  const query = queryInput.value.trim();
  if (!query || isGenerating) return;

  isGenerating = true;
  queryInput.value = "";
  queryInput.style.height = "auto";
  sendBtn.disabled = true;

  welcomeHero.classList.add("hidden");

  // Append user message
  appendMessage("user", query);

  // Create assistant placeholder message
  const assistantMsgEl = appendMessage("assistant", "", [], true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: query,
        conversation_id: currentConversationId
      })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Failed to generate AI response.");
    }

    currentConversationId = data.conversation_id;
    updateAssistantMessage(assistantMsgEl, data.answer, data.sources || []);
    loadConversations();
  } catch (err) {
    updateAssistantMessage(
      assistantMsgEl,
      `**Error:** ${err.message}\n\n*Please ensure your Gemini API key is configured in settings.*`,
      []
    );
  } finally {
    isGenerating = false;
    sendBtn.disabled = false;
    queryInput.focus();
  }
}

function appendMessage(role, content, sources = [], isLoading = false) {
  const msgWrapper = document.createElement("div");
  msgWrapper.className = `flex space-x-3 max-w-4xl mx-auto animate-fade-in ${role === "user" ? "justify-end" : "justify-start"}`;

  if (role === "user") {
    msgWrapper.innerHTML = `
      <div class="bg-indigo-600 text-white rounded-2xl rounded-tr-sm px-4 py-3 max-w-xl text-sm leading-relaxed shadow-sm">
        ${escapeHtml(content)}
      </div>
      <div class="w-8 h-8 rounded-full bg-indigo-700 flex items-center justify-center text-white shrink-0 text-xs">
        <i class="fa-solid fa-user"></i>
      </div>
    `;
  } else {
    const bodyContent = isLoading
      ? `<div class="flex items-center space-x-2 text-slate-400 py-1 text-xs">
           <i class="fa-solid fa-circle-notch fa-spin text-indigo-400"></i>
           <span>Analyzing database & generating response...</span>
         </div>`
      : marked.parse(content);

    const sourcesHtml = buildSourcesHtml(sources);

    msgWrapper.innerHTML = `
      <div class="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-indigo-400 shrink-0 text-xs">
        <i class="fa-solid fa-robot"></i>
      </div>
      <div class="flex-1 bg-slate-900 border border-slate-800 rounded-2xl rounded-tl-sm px-5 py-4 max-w-3xl shadow-sm text-sm">
        <div class="prose-custom">${bodyContent}</div>
        <div class="sources-container">${sourcesHtml}</div>
      </div>
    `;
  }

  messagesContainer.appendChild(msgWrapper);
  messagesContainer.scrollTop = messagesContainer.scrollHeight;
  return msgWrapper;
}

function updateAssistantMessage(wrapperEl, content, sources) {
  const proseEl = wrapperEl.querySelector(".prose-custom");
  const sourcesEl = wrapperEl.querySelector(".sources-container");
  if (proseEl) {
    proseEl.innerHTML = marked.parse(content);
  }
  if (sourcesEl) {
    sourcesEl.innerHTML = buildSourcesHtml(sources);
  }
  messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function buildSourcesHtml(sources) {
  if (!sources || sources.length === 0) return "";

  const uniqueDocs = [...new Set(sources.map((s) => s.filename))];

  return `
    <div class="mt-4 pt-3 border-t border-slate-800/80">
      <details class="group">
        <summary class="flex items-center justify-between text-[11px] font-medium text-slate-400 cursor-pointer hover:text-indigo-400 select-none">
          <span class="flex items-center space-x-1.5">
            <i class="fa-solid fa-quote-left text-[10px]"></i>
            <span>Retrieved from ${uniqueDocs.length} document(s) &bull; ${sources.length} matching section(s)</span>
          </span>
          <i class="fa-solid fa-chevron-down text-[10px] transition-transform group-open:rotate-180"></i>
        </summary>
        <div class="mt-2.5 space-y-2">
          ${sources
            .map(
              (src, idx) => `
            <div class="p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/70 text-[11px]">
              <div class="flex items-center justify-between text-slate-300 font-medium mb-1">
                <span class="text-indigo-300 font-semibold">[${idx + 1}] ${escapeHtml(src.filename)}</span>
                <span class="text-slate-500 text-[10px]">${escapeHtml(src.section || "Section")}</span>
              </div>
              <p class="text-slate-400 italic font-mono text-[10.5px] line-clamp-3 leading-relaxed">
                "${escapeHtml(src.snippet || "")}"
              </p>
            </div>
          `
            )
            .join("")}
        </div>
      </details>
    </div>
  `;
}

function escapeHtml(str) {
  if (!str) return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
