let currentConversationId = null;
let conversations = [];

marked.use({
    breaks: true
});

document.addEventListener('DOMContentLoaded', async () => {
    await loadConversations();

    const newChatBtn = document.querySelector('.new-chat-btn');
    if (newChatBtn) {
        newChatBtn.addEventListener('click', startNewChat);
    }

    const inputField = document.getElementById('user-input');
    if (inputField) {
        inputField.addEventListener('keypress', function (event) {
            if (event.key === 'Enter') {
                event.preventDefault();
                sendMessage();
            }
        });
    }
});

async function loadConversations() {
    try {
        const response = await fetch('/api/conversations');
        const data = await response.json();
        conversations = data.conversations || [];

        renderConversationHistory();

        if (conversations.length > 0 && !currentConversationId) {
            await loadConversation(conversations[0]._id);
        }
    } catch (error) {
        console.error('Error loading conversations:', error);
    }
}

function renderConversationHistory() {
    const historyList = document.querySelector('.history-list');
    if (!historyList) return;

    historyList.innerHTML = '';

    if (!conversations || conversations.length === 0) {
        historyList.innerHTML = '<div class="history-empty">No chats yet</div>';
        return;
    }

    const now = new Date();
    const todayDate = now.toDateString();
    const yesterdayDate = new Date(now - 86400000).toDateString();

    const sections = {
        'Today': [],
        'Yesterday': [],
        'Previous 7 Days': []
    };

    conversations.forEach(conv => {
        const convDate = new Date(conv.created_at).toDateString();

        if (convDate === todayDate) {
            sections.Today.push(conv);
        } else if (convDate === yesterdayDate) {
            sections.Yesterday.push(conv);
        } else {
            sections['Previous 7 Days'].push(conv);
        }
    });

    Object.keys(sections).forEach(title => {
        if (sections[title].length === 0) return;

        const titleEl = document.createElement('small');
        titleEl.className = 'text-muted d-block mt-3 mb-1';
        titleEl.textContent = title;
        historyList.appendChild(titleEl);

        sections[title].forEach(conv => {
            historyList.appendChild(createHistoryItem(conv));
        });
    });
}

function createHistoryItem(conversation) {
    const div = document.createElement('div');
    div.className = 'history-item';
    div.dataset.conversationId = conversation._id;

    if (conversation._id === currentConversationId) {
        div.classList.add('active');
    }

    const titleSpan = document.createElement('span');
    titleSpan.className = 'history-title';
    titleSpan.textContent = conversation.title || 'New conversation';

    const deleteBtn = document.createElement('span');
    deleteBtn.className = 'history-delete';
    deleteBtn.innerHTML = '<i class="fa-solid fa-trash-can"></i>';
    deleteBtn.title = 'Delete conversation';

    div.appendChild(titleSpan);
    div.appendChild(deleteBtn);

    div.addEventListener('click', () => loadConversation(conversation._id));

    deleteBtn.addEventListener('click', async (event) => {
        event.stopPropagation();
        if (confirm('Delete this conversation?')) {
            await deleteConversation(conversation._id);
        }
    });

    return div;
}

async function loadConversation(conversationId) {
    try {
        currentConversationId = conversationId;
        const chatBox = document.getElementById('chat-box');
        chatBox.innerHTML = '';

        const loadingId = addMessage('Loading conversation...', 'bot', true);
        const response = await fetch(`/api/conversations/${conversationId}/messages`);
        const data = await response.json();

        removeMessage(loadingId);
        chatBox.innerHTML = '';

        if (!data.messages || data.messages.length === 0) {
            addMessage('This conversation is empty. Ask me anything about hypertension-friendly eating.', 'bot');
        } else {
            data.messages.forEach(msg => {
                const sender = msg.role === 'user' ? 'user' : 'bot';
                addMessage(msg.content, sender, false);
            });
        }

        renderConversationHistory();
    } catch (error) {
        console.error('Error loading conversation:', error);
        addMessage('Unable to load this conversation. Please try again.', 'bot');
    }
}

async function deleteConversation(conversationId) {
    try {
        await fetch(`/api/conversations/${conversationId}`, {
            method: 'DELETE'
        });

        if (conversationId === currentConversationId) {
            currentConversationId = null;
            startNewChat();
        }

        await loadConversations();
    } catch (error) {
        console.error('Error deleting conversation:', error);
        alert('Error deleting conversation');
    }
}

function startNewChat() {
    currentConversationId = null;
    const chatBox = document.getElementById('chat-box');
    chatBox.innerHTML = '';

    addMessage('Welcome to EatWise.AI. Ask me about hypertension-friendly meals, food alternatives, or lifestyle tips based on your health profile.', 'bot');
    renderConversationHistory();

    const inputField = document.getElementById('user-input');
    if (inputField) inputField.focus();
}

async function sendMessage() {
    const inputField = document.getElementById('user-input');
    const userMessage = inputField.value.trim();

    if (!userMessage) return;

    addMessage(userMessage, 'user');
    inputField.value = '';
    inputField.focus();

    const loadingId = addMessage('', 'bot', true);

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: userMessage,
                conversation_id: currentConversationId
            })
        });

        const data = await response.json();

        if (data.conversation_id && !currentConversationId) {
            currentConversationId = data.conversation_id;
            await loadConversations();
        }

        removeMessage(loadingId);
        addMessage(data.reply || 'No response received from the chatbot.', 'bot');
    } catch (error) {
        removeMessage(loadingId);
        addMessage('Sorry, I could not process your message right now. Please try again.', 'bot');
        console.error('Error:', error);
    }
}

function addMessage(text, sender, isLoading = false) {
    const chatBox = document.getElementById('chat-box');

    const wrapper = document.createElement('div');
    wrapper.className = `message-row ${sender === 'user' ? 'user' : 'bot'}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = sender === 'user'
        ? '<i class="fa-solid fa-user"></i>'
        : '<i class="fa-solid fa-robot"></i>';

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';

    if (isLoading) {
        bubble.innerHTML = `
            <span class="typing-indicator">
                Typing
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
            </span>
        `;
        wrapper.id = `loading-bubble-${Date.now()}`;
    } else {
        bubble.innerHTML = marked.parse(text || '');
    }

    wrapper.appendChild(avatar);
    wrapper.appendChild(bubble);
    chatBox.appendChild(wrapper);
    chatBox.scrollTop = chatBox.scrollHeight;

    return wrapper.id;
}

function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}
