// Chat Interface - Connects to CloudAdvisor AI API

const API_BASE_URL = 'http://localhost:8000';
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const typingIndicator = document.getElementById('typingIndicator');

// Generate unique thread ID for this session
let threadId = 'demo-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);

// Send message to the API
async function sendMessage(event) {
    event.preventDefault();
    
    const message = messageInput.value.trim();
    if (!message) return;
    
    // Add user message to chat
    addMessage(message, 'user');
    
    // Clear input
    messageInput.value = '';
    
    // Disable send button
    sendButton.disabled = true;
    
    // Show typing indicator
    typingIndicator.style.display = 'flex';
    
    // Scroll to bottom
    scrollToBottom();
    
    try {
        // Call the API
        const response = await fetch(`${API_BASE_URL}/cloud-advisor`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                thread_id: threadId
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Hide typing indicator
        typingIndicator.style.display = 'none';
        
        // Add bot response
        addMessage(data.response, 'bot');
        
    } catch (error) {
        console.error('Error:', error);
        
        // Hide typing indicator
        typingIndicator.style.display = 'none';
        
        // Show error message
        addMessage(
            'Sorry, I encountered an error. Please make sure the server is running at ' + API_BASE_URL + '. Error: ' + error.message,
            'bot',
            true
        );
    } finally {
        // Re-enable send button
        sendButton.disabled = false;
        
        // Focus input
        messageInput.focus();
        
        // Scroll to bottom
        scrollToBottom();
    }
}

// Add message to chat
function addMessage(text, sender, isError = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = sender === 'user' ? '👤' : '🤖';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    const textDiv = document.createElement('div');
    textDiv.className = 'message-text';
    
    // Format the text (preserve line breaks and basic markdown)
    const formattedText = formatMessage(text);
    textDiv.innerHTML = formattedText;
    
    if (isError) {
        textDiv.style.background = 'rgba(239, 68, 68, 0.1)';
        textDiv.style.borderColor = 'rgba(239, 68, 68, 0.3)';
    }
    
    const timeDiv = document.createElement('div');
    timeDiv.className = 'message-time';
    timeDiv.textContent = getTimeString();
    
    contentDiv.appendChild(textDiv);
    contentDiv.appendChild(timeDiv);
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// Format message text (basic markdown support)
function formatMessage(text) {
    // Convert line breaks
    let formatted = text.replace(/\n/g, '<br>');
    
    // Bold text (**text**)
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // Headers (##)
    formatted = formatted.replace(/^## (.*?)$/gm, '<h3 style="margin: 1rem 0 0.5rem; font-size: 1.25rem; font-weight: 700;">$1</h3>');
    formatted = formatted.replace(/^### (.*?)$/gm, '<h4 style="margin: 0.75rem 0 0.5rem; font-size: 1.1rem; font-weight: 600;">$1</h4>');
    
    // Code blocks (`)
    formatted = formatted.replace(/`([^`]+)`/g, '<code style="background: rgba(255,255,255,0.1); padding: 0.2rem 0.4rem; border-radius: 0.25rem; font-family: monospace;">$1</code>');
    
    // Lists (-)
    formatted = formatted.replace(/^- (.*?)$/gm, '• $1');
    
    return formatted;
}

// Get current time string
function getTimeString() {
    const now = new Date();
    return now.toLocaleTimeString('en-US', { 
        hour: 'numeric', 
        minute: '2-digit',
        hour12: true 
    });
}

// Scroll chat to bottom
function scrollToBottom() {
    setTimeout(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }, 100);
}

// Reset chat
function resetChat() {
    // Generate new thread ID
    threadId = 'demo-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
    
    // Clear messages except the initial one
    chatMessages.innerHTML = `
        <div class="message bot-message">
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-text">
                    Hi! I'm CloudAdvisor AI. I'll help you choose the right cloud services for your project.
                    <br><br>
                    Tell me about your project - what are you building? How many microservices do you have? What's your expected traffic?
                </div>
                <div class="message-time">Just now</div>
            </div>
        </div>
    `;
    
    // Clear input
    messageInput.value = '';
    messageInput.focus();
}

// Use example message
function useExample(text) {
    messageInput.value = text;
    messageInput.focus();
}

// Enter key to send
messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (messageInput.value.trim()) {
            sendMessage(e);
        }
    }
});

// Auto-focus input on page load
window.addEventListener('load', () => {
    messageInput.focus();
});

// Console message
console.log('%c CloudAdvisor AI Chat ', 'background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; font-size: 16px; padding: 8px; border-radius: 4px;');
console.log(`%c Thread ID: ${threadId}`, 'color: #6366f1; font-size: 12px;');
console.log(`%c API: ${API_BASE_URL}`, 'color: #8b5cf6; font-size: 12px;');

