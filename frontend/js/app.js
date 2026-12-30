
// ========================================
// DOCUMIND AI - FRONTEND CONFIGURATION
// ========================================

const API_BASE_URL = window.location.origin;

let uploadedDocuments = [];
let conversations = [];
let currentConversationId = null;
let isSending = false;


// ========================================
// HTML ELEMENTS
// ========================================

const fileInput = document.getElementById("fileInput");
const dropZone = document.getElementById("dropZone");
const uploadMessage = document.getElementById("uploadMessage");

const documentList = document.getElementById("documentList");
const documentCount = document.getElementById("documentCount");
const sidebarDocuments = document.getElementById("sidebarDocuments");

const questionInput = document.getElementById("questionInput");
const sendButton = document.getElementById("sendButton");
const chatMessages = document.getElementById("chatMessages");

const conversationList = document.getElementById("conversationList");
const newChatButton = document.getElementById("newChatButton");

const chatTitle = document.getElementById("chatTitle");
const chatSubtitle = document.getElementById("chatSubtitle");


// ========================================
// HELPER FUNCTIONS
// ========================================

function escapeHTML(value) {

    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);

}


function showUploadMessage(message, type) {

    uploadMessage.textContent = message;
    uploadMessage.className = "message " + type;

}


function showWelcomeMessage() {

    chatMessages.innerHTML = `
        <div class="welcome-message">
            <div class="bot-avatar">✦</div>
            <div>
                <strong>Welcome to DocuMind AI!</strong>
                <p>
                    Upload a document and ask me anything about its content.
                </p>
            </div>
        </div>
    `;

}


// ========================================
// DOCUMENT UPLOAD
// ========================================

fileInput.addEventListener("change", function () {

    if (this.files.length > 0) {
        uploadDocument(this.files[0]);
    }

});


dropZone.addEventListener("dragover", function (event) {

    event.preventDefault();
    dropZone.classList.add("drag-over");

});


dropZone.addEventListener("dragleave", function () {

    dropZone.classList.remove("drag-over");

});


dropZone.addEventListener("drop", function (event) {

    event.preventDefault();

    dropZone.classList.remove("drag-over");

    const file = event.dataTransfer.files[0];

    if (file) {
        uploadDocument(file);
    }

});


async function uploadDocument(file) {

    const allowedExtensions = [".pdf", ".docx", ".txt"];

    const extension = "." + file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {

        showUploadMessage(
            "Please upload a PDF, DOCX or TXT file.",
            "error"
        );

        return;
    }

    if (file.size > 15 * 1024 * 1024) {

        showUploadMessage(
            "File size must not exceed 15 MB.",
            "error"
        );

        return;
    }

    showUploadMessage(
        "Uploading and processing your document...",
        ""
    );

    const formData = new FormData();

    formData.append("file", file);

    try {

        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Document upload failed.");
        }

        await loadDocuments();

        showUploadMessage(
            `${file.name} uploaded and processed successfully!`,
            "success"
        );

    } catch (error) {

        showUploadMessage(error.message, "error");

        console.error("Upload error:", error);

    } finally {

        fileInput.value = "";

    }

}


// ========================================
// LOAD DOCUMENTS
// ========================================

async function loadDocuments() {

    try {

        const response = await fetch(`${API_BASE_URL}/documents`);

        if (!response.ok) {
            throw new Error("Unable to load saved documents.");
        }

        const data = await response.json();

        uploadedDocuments = data.documents.map(doc => ({
            id: doc.document_id,
            name: doc.filename,
            uploadedAt: doc.uploaded_at,
            chunks: doc.chunks_stored
        }));

        updateDocumentList();

    } catch (error) {

        console.error("Document loading error:", error);

        showUploadMessage(error.message, "error");

    }

}


// ========================================
// UPDATE DOCUMENT LIST
// ========================================

function updateDocumentList() {

    documentCount.textContent = `${uploadedDocuments.length} files`;

    if (uploadedDocuments.length === 0) {

        documentList.innerHTML = `
            <div class="empty-state">
                <div>▤</div>
                <p>No documents uploaded yet.</p>
            </div>
        `;

        sidebarDocuments.innerHTML = `
            <p class="empty-sidebar">No documents uploaded yet</p>
        `;

        return;
    }

    documentList.innerHTML = uploadedDocuments.map(doc => `

        <div class="document-item">

            <div class="document-info">

                <div class="document-icon">▤</div>

                <div>
                    <div class="document-name">
                        ${escapeHTML(doc.name)}
                    </div>

                    <div class="document-status">
                        ✓ Processed successfully
                    </div>
                </div>

            </div>

            <button
                class="delete-document"
                data-id="${escapeHTML(doc.id)}"
                type="button"
            >
                Delete
            </button>

        </div>

    `).join("");


    sidebarDocuments.innerHTML = uploadedDocuments.map(doc => `

        <button
            class="nav-item"
            title="${escapeHTML(doc.name)}"
            type="button"
            data-document-id="${escapeHTML(doc.id)}"
        >
            <span>▤</span>
            ${escapeHTML(doc.name)}
        </button>

    `).join("");

}


// ========================================
// DELETE DOCUMENT
// ========================================

documentList.addEventListener("click", function (event) {

    const button = event.target.closest(".delete-document");

    if (button) {
        deleteDocument(button.dataset.id);
    }

});


async function deleteDocument(documentId) {

    const confirmed = confirm(
        "Are you sure you want to delete this document?"
    );

    if (!confirmed) return;

    try {

        const response = await fetch(
            `${API_BASE_URL}/documents/${encodeURIComponent(documentId)}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to delete document.");
        }

        await loadDocuments();
        await loadConversations();

        if (currentConversationId) {

            const activeConversation = conversations.find(
                item => item.conversation_id === currentConversationId
            );

            if (
                !activeConversation ||
                activeConversation.document_ids.length === 0
            ) {

                currentConversationId = null;
                showWelcomeMessage();

            }

        }

        showUploadMessage(
            "Document deleted successfully.",
            "success"
        );

    } catch (error) {

        showUploadMessage(error.message, "error");

    }

}


// ========================================
// NEW CONVERSATION
// ========================================

async function createNewConversation() {

    if (uploadedDocuments.length === 0) {

        alert("Please upload at least one document before starting a conversation.");

        document.getElementById("uploadSection").scrollIntoView({
            behavior: "smooth"
        });

        return;

    }

    try {

        const documentIds = uploadedDocuments.map(doc => doc.id);

        const response = await fetch(
            `${API_BASE_URL}/conversations`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    document_ids: documentIds
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to create conversation.");
        }

        currentConversationId = data.conversation_id;

        await loadConversations();

        showWelcomeMessage();

        chatTitle.textContent = "New Chat";

        chatSubtitle.textContent =
            "Ask questions about your selected documents.";

        questionInput.value = "";

        document.getElementById("chatSection").scrollIntoView({
            behavior: "smooth"
        });

        questionInput.focus();

    } catch (error) {

        console.error("New conversation error:", error);

        alert(error.message);

    }

}


newChatButton.addEventListener("click", createNewConversation);


// ========================================
// LOAD ALL CONVERSATIONS
// ========================================

async function loadConversations() {

    try {

        const response = await fetch(
            `${API_BASE_URL}/conversations`
        );

        if (!response.ok) {
            throw new Error("Unable to load conversations.");
        }

        const data = await response.json();

        conversations = data.conversations || [];

        updateConversationList();

    } catch (error) {

        console.error("Conversation loading error:", error);

    }

}


// ========================================
// DISPLAY CONVERSATION LIST
// ========================================

function updateConversationList() {

    if (conversations.length === 0) {

        conversationList.innerHTML = `
            <p class="empty-sidebar">No conversations yet</p>
        `;

        return;
    }

    conversationList.innerHTML = conversations.map(conversation => `

        <div class="conversation-item ${
            conversation.conversation_id === currentConversationId
                ? "active"
                : ""
        }">

            <button
                class="conversation-open"
                type="button"
                data-id="${escapeHTML(conversation.conversation_id)}"
                title="${escapeHTML(conversation.title)}"
            >
                <span>✦</span>
                <span class="conversation-title">
                    ${escapeHTML(conversation.title)}
                </span>
            </button>

            <button
                class="delete-conversation"
                type="button"
                data-id="${escapeHTML(conversation.conversation_id)}"
                title="Delete conversation"
            >
                ×
            </button>

        </div>

    `).join("");

}


// ========================================
// CONVERSATION LIST CLICK EVENTS
// ========================================

conversationList.addEventListener("click", function (event) {

    const deleteButton = event.target.closest(".delete-conversation");

    if (deleteButton) {

        deleteConversation(deleteButton.dataset.id);

        return;

    }

    const openButton = event.target.closest(".conversation-open");

    if (openButton) {

        openConversation(openButton.dataset.id);

    }

});


// ========================================
// OPEN EXISTING CONVERSATION
// ========================================

async function openConversation(conversationId) {

    try {

        const response = await fetch(
            `${API_BASE_URL}/conversations/${encodeURIComponent(conversationId)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to open conversation.");
        }

        currentConversationId = conversationId;

        chatTitle.textContent = data.title;

        chatSubtitle.textContent =
            "Continue your previous document conversation.";

        chatMessages.innerHTML = "";

        if (!data.messages || data.messages.length === 0) {

            showWelcomeMessage();

        } else {

            data.messages.forEach(message => {

                addChatMessage(
                    message.role === "user" ? "user" : "bot",
                    message.content
                );

            });

        }

        updateConversationList();

        document.getElementById("chatSection").scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        console.error("Open conversation error:", error);

        alert(error.message);

    }

}


// ========================================
// DELETE CONVERSATION
// ========================================

async function deleteConversation(conversationId) {

    const confirmed = confirm(
        "Are you sure you want to delete this conversation and its messages?"
    );

    if (!confirmed) return;

    try {

        const response = await fetch(
            `${API_BASE_URL}/conversations/${encodeURIComponent(conversationId)}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to delete conversation.");
        }

        if (currentConversationId === conversationId) {

            currentConversationId = null;

            showWelcomeMessage();

            chatTitle.textContent = "Ask your documents";

            chatSubtitle.textContent =
                "Get answers based on the content of your uploaded files.";

        }

        await loadConversations();

    } catch (error) {

        console.error("Delete conversation error:", error);

        alert(error.message);

    }

}


// ========================================
// CHAT WITH DOCUMENTS
// ========================================

sendButton.addEventListener("click", sendQuestion);


questionInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendQuestion();

    }

});


async function sendQuestion() {

    if (isSending) return;

    const question = questionInput.value.trim();

    if (!question) return;

    if (uploadedDocuments.length === 0) {

        addChatMessage(
            "bot",
            "Please upload a document first so I can answer your questions."
        );

        return;

    }

    // Automatically create a conversation if none is active.
    if (!currentConversationId) {

        await createNewConversation();

        if (!currentConversationId) return;

    }

    const activeConversation = conversations.find(
        item => item.conversation_id === currentConversationId
    );

    if (
        activeConversation &&
        activeConversation.document_ids.length === 0
    ) {

        alert("This conversation has no available documents. Please start a new chat.");

        return;

    }

    isSending = true;

    addChatMessage("user", question);

    questionInput.value = "";

    sendButton.disabled = true;

    sendButton.textContent = "Thinking...";

    const loadingMessage = addChatMessage(
        "bot",
        "Reading your documents and generating an answer..."
    );

    try {

        const response = await fetch(
            `${API_BASE_URL}/chat`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    conversation_id: currentConversationId,
                    question: question
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to generate an answer.");
        }

        // Extract actual text from backend response.
        const answer = extractAnswerText(
            data.answer ?? data.response
        );

        // Display source information.
        let sources = "";

        if (Array.isArray(data.sources) && data.sources.length > 0) {

            sources = data.sources.map(source => {

                if (typeof source === "string") {
                    return escapeHTML(source);
                }

                const filename = escapeHTML(
                    source.document ||
                    source.source ||
                    source.filename ||
                    "Document"
                );

                const page = source.page
                    ? `, Page ${escapeHTML(source.page)}`
                    : "";

                return `${filename}${page}`;

            }).join("<br>");

        }

        loadingMessage.innerHTML = `
            <div class="message-bubble">
                ${escapeHTML(answer)}
            </div>

            ${sources ? `
                <div class="sources">
                    <strong>Sources:</strong><br>
                    ${sources}
                </div>
            ` : ""}
        `;

        await loadConversations();

        const active = conversations.find(
            item => item.conversation_id === currentConversationId
        );

        if (active) {
            chatTitle.textContent = active.title;
        }

    } catch (error) {

        loadingMessage.textContent = error.message;

        console.error("Chat error:", error);

    } finally {

        isSending = false;

        sendButton.disabled = false;

        sendButton.textContent = "Send ↑";

        chatMessages.scrollTop = chatMessages.scrollHeight;

    }

}


// ========================================
// EXTRACT ANSWER TEXT
// ========================================

function extractAnswerText(value) {

    if (typeof value === "string") {
        return value;
    }

    if (value === null || value === undefined) {
        return "No answer was returned.";
    }

    if (typeof value === "object") {

        if (typeof value.content === "string") {
            return value.content;
        }

        if (typeof value.text === "string") {
            return value.text;
        }

        if (typeof value.answer === "string") {
            return value.answer;
        }

        if (typeof value.message === "string") {
            return value.message;
        }

        return JSON.stringify(value, null, 2);

    }

    return String(value);

}


// ========================================
// DISPLAY CHAT MESSAGES
// ========================================

function addChatMessage(type, message) {

    const messageElement = document.createElement("div");

    messageElement.className = `chat-message ${type}`;

    const bubble = document.createElement("div");

    bubble.className = "message-bubble";

    bubble.textContent = extractAnswerText(message);

    messageElement.appendChild(bubble);

    chatMessages.appendChild(messageElement);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return bubble;

}


// ========================================
// SIDEBAR NAVIGATION
// ========================================

document.getElementById("navChat").addEventListener("click", () => {

    document.getElementById("chatSection").scrollIntoView({
        behavior: "smooth"
    });

});


document.getElementById("navDocuments").addEventListener("click", () => {

    document.getElementById("documentsSection").scrollIntoView({
        behavior: "smooth"
    });

});


// ========================================
// INITIALIZE APPLICATION
// ========================================

async function initializeApp() {

    await loadDocuments();

    await loadConversations();

}


initializeApp();
