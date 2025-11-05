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
        
        // Debug: Log the response to see what we're getting
        console.log('API Response:', data);
        console.log('Structured Data:', data.structured_data);
        
        // Add bot response
        // Check if we have structured data to display - only show cards if we have valid data
        if (data.structured_data && data.structured_data.has_recommendations) {
            // Filter out empty comparisons
            const validComparisons = data.structured_data.comparisons.filter(comp => 
                comp && (
                    comp.total_cost > 0 || 
                    (comp.services && Object.keys(comp.services).length > 0) ||
                    (comp.cost_breakdown && Object.keys(comp.cost_breakdown).length > 0)
                )
            );
            
            if (validComparisons.length > 0) {
                console.log('Displaying structured recommendations with', validComparisons.length, 'valid comparisons');
                data.structured_data.comparisons = validComparisons;
                addStructuredRecommendation(data.response, data.structured_data);
            } else {
                console.log('No valid comparisons, displaying plain message');
                addMessage(data.response, 'bot');
            }
        } else {
            console.log('Displaying plain message (no structured data or questions)');
            addMessage(data.response, 'bot');
        }
        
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

// Add structured recommendation display
function addStructuredRecommendation(text, structuredData) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot-message';
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '🤖';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    // Text response - make it collapsible when we have structured data
    const textDiv = document.createElement('div');
    textDiv.className = 'message-text';
    
    // If we have structured recommendations, hide the full text by default
    // Show a summary or "View details" button instead
    if (structuredData.comparisons && structuredData.comparisons.length > 0) {
        const validComparisons = structuredData.comparisons.filter(comp => 
            comp && (
                comp.total_cost > 0 || 
                (comp.services && Object.keys(comp.services).length > 0) ||
                (comp.cost_breakdown && Object.keys(comp.cost_breakdown).length > 0)
            )
        );
        
        if (validComparisons.length > 0) {
            // Hide full text, show a collapsible summary instead
            textDiv.style.display = 'none'; // Hide by default
            textDiv.innerHTML = formatMessage(text);
            
            // Add a toggle button to show/hide full text
            const toggleButton = document.createElement('button');
            toggleButton.className = 'toggle-details-btn';
            toggleButton.textContent = '📋 View Full Details';
            toggleButton.style.cssText = 'margin-bottom: 1rem; padding: 0.5rem 1rem; background: rgba(255,255,255,0.1); border: 1px solid var(--border-color); border-radius: 0.5rem; color: var(--text-primary); cursor: pointer; font-size: 0.9rem;';
            toggleButton.onclick = () => {
                if (textDiv.style.display === 'none') {
                    textDiv.style.display = 'block';
                    toggleButton.textContent = '📋 Hide Details';
                } else {
                    textDiv.style.display = 'none';
                    toggleButton.textContent = '📋 View Full Details';
                }
            };
            contentDiv.appendChild(toggleButton);
        } else {
            textDiv.innerHTML = formatMessage(text);
        }
    } else {
        textDiv.innerHTML = formatMessage(text);
    }
    
    contentDiv.appendChild(textDiv);
    
    // Add structured recommendation cards - only if we have actual data
    // Double-check: filter out empty comparisons
    if (structuredData.comparisons && structuredData.comparisons.length > 0) {
        const validComparisons = structuredData.comparisons.filter(comp => 
            comp && (
                comp.total_cost > 0 || 
                (comp.services && Object.keys(comp.services).length > 0) ||
                (comp.cost_breakdown && Object.keys(comp.cost_breakdown).length > 0)
            )
        );
        
        if (validComparisons.length === 0) {
            // No valid comparisons, just show text response without cards
            // Don't add cards, just return after showing text
            return;
        }
        
        // Use only valid comparisons
        structuredData.comparisons = validComparisons;
        
        const recommendationContainer = document.createElement('div');
        recommendationContainer.className = 'recommendation-container';
        
        // Title
        const title = document.createElement('h3');
        title.className = 'recommendation-title';
        title.textContent = '📊 Cloud Provider Comparison';
        recommendationContainer.appendChild(title);
        
        // Comparison cards
        const cardsContainer = document.createElement('div');
        cardsContainer.className = 'comparison-cards';
        
        structuredData.comparisons.forEach(comparison => {
            const card = createComparisonCard(comparison);
            cardsContainer.appendChild(card);
        });
        
        recommendationContainer.appendChild(cardsContainer);
        
        // Final recommendation - show full text with better formatting
        if (structuredData.final_recommendation) {
            const finalRecDiv = document.createElement('div');
            finalRecDiv.className = 'final-recommendation';
            finalRecDiv.innerHTML = `
                <div class="final-rec-header">
                    <span class="final-rec-icon">⭐</span>
                    <strong>Our Final Recommendation</strong>
                </div>
                <div class="final-rec-text">${formatMessage(structuredData.final_recommendation)}</div>
            `;
            recommendationContainer.appendChild(finalRecDiv);
        }
        
        // Also show tradeoffs if available
        if (structuredData.tradeoffs) {
            const tradeoffsDiv = document.createElement('div');
            tradeoffsDiv.className = 'final-recommendation';
            tradeoffsDiv.style.marginTop = '1rem';
            tradeoffsDiv.style.background = 'rgba(255, 255, 255, 0.05)';
            tradeoffsDiv.style.borderColor = 'var(--border-color)';
            tradeoffsDiv.innerHTML = `
                <div class="final-rec-header">
                    <span class="final-rec-icon">⚖️</span>
                    <strong>Tradeoffs & Considerations</strong>
                </div>
                <div class="final-rec-text" style="font-size: 1rem; font-weight: 400;">${formatMessage(structuredData.tradeoffs)}</div>
            `;
            recommendationContainer.appendChild(tradeoffsDiv);
        }
        
        contentDiv.appendChild(recommendationContainer);
    }
    
    const timeDiv = document.createElement('div');
    timeDiv.className = 'message-time';
    timeDiv.textContent = getTimeString();
    
    contentDiv.appendChild(timeDiv);
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// Create comparison card for a cloud provider
function createComparisonCard(comparison) {
    console.log('Creating comparison card for:', comparison);
    const card = document.createElement('div');
    card.className = 'comparison-card';
    
    // Provider colors and icons
    const providerColors = {
        'AWS': { bg: '#FF9900', light: 'rgba(255, 153, 0, 0.15)', icon: '☁️', name: 'AWS' },
        'Azure': { bg: '#0078D4', light: 'rgba(0, 120, 212, 0.15)', icon: '🔷', name: 'Azure' },
        'GCP': { bg: '#4285F4', light: 'rgba(66, 133, 244, 0.15)', icon: '🌈', name: 'GCP' }
    };
    
    const colors = providerColors[comparison.provider] || { bg: '#6366f1', light: 'rgba(99, 102, 241, 0.1)', icon: '☁️', name: comparison.provider };
    
    card.style.borderColor = colors.bg;
    card.style.borderWidth = '3px';
    card.style.background = colors.light;
    
    let html = `
        <div class="card-header">
            <div class="provider-logo" style="color: ${colors.bg}; font-size: 2.5rem;">
                ${colors.icon}
            </div>
            <h4 class="provider-name" style="color: ${colors.bg};">${colors.name}</h4>
        </div>
        <div class="card-body">
    `;
    
    // Cost section - make it prominent
    if (comparison.total_cost && comparison.total_cost > 0) {
        html += `
            <div class="cost-section">
                <div class="cost-label">Estimated Monthly Cost</div>
                <div class="cost-value" style="color: ${colors.bg};">$${comparison.total_cost.toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}</div>
            </div>
        `;
    }
    
    // Services section - show specific services with pricing
    if (comparison.services && Object.keys(comparison.services).length > 0) {
        html += '<div class="services-section"><strong>Recommended Services:</strong><ul>';
        for (const [serviceType, serviceName] of Object.entries(comparison.services)) {
            if (serviceName && serviceName.trim()) {
                // Map service types to cost breakdown keys
                const costKeyMap = {
                    'Container Service': ['Containers', 'Container', 'Compute'],
                    'DB Service': ['PostgreSQL', 'Postgres', 'Databases', 'Database', 'DB'],
                    'Cassandra Service': ['Cassandra'],
                    'Redis Service': ['Redis', 'Cache'],
                    'Load Balancer': ['Load Balancer', 'Load Balancer'],
                    'ML Service': ['ML Inference', 'ML', 'Inference'],
                    'CDN Service': ['CDN', 'Frontend', 'Storage']
                };
                
                // Find matching cost in breakdown
                let serviceCost = '';
                if (comparison.cost_breakdown && Object.keys(comparison.cost_breakdown).length > 0) {
                    const possibleKeys = costKeyMap[serviceType] || [];
                    for (const key of Object.keys(comparison.cost_breakdown)) {
                        // Check if key matches any of our possible keys
                        const keyLower = key.toLowerCase();
                        const matches = possibleKeys.some(possible => 
                            keyLower.includes(possible.toLowerCase()) || 
                            possible.toLowerCase().includes(keyLower)
                        );
                        
                        if (matches) {
                            const cost = comparison.cost_breakdown[key];
                            if (cost > 0) {
                                serviceCost = ` ($${cost.toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                            }
                            break;
                        }
                    }
                    
                    // If still no cost found, try direct matching by service name
                    if (!serviceCost) {
                        const serviceNameLower = serviceName.toLowerCase();
                        // Check if service name contains keywords that match cost breakdown keys
                        if ((serviceNameLower.includes('load') || serviceNameLower.includes('balancer') || serviceNameLower.includes('alb') || serviceNameLower.includes('gateway')) && comparison.cost_breakdown['Load Balancer']) {
                            serviceCost = ` ($${comparison.cost_breakdown['Load Balancer'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('ml') || serviceNameLower.includes('sagemaker') || serviceNameLower.includes('vertex') || serviceNameLower.includes('inference')) && comparison.cost_breakdown['ML Inference']) {
                            serviceCost = ` ($${comparison.cost_breakdown['ML Inference'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('cassandra') || serviceNameLower.includes('keyspaces')) && comparison.cost_breakdown['Cassandra']) {
                            serviceCost = ` ($${comparison.cost_breakdown['Cassandra'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('redis') || serviceNameLower.includes('elasticache') || serviceNameLower.includes('cache')) && comparison.cost_breakdown['Redis']) {
                            serviceCost = ` ($${comparison.cost_breakdown['Redis'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('postgres') || serviceNameLower.includes('rds') || serviceNameLower.includes('sql')) && comparison.cost_breakdown['PostgreSQL']) {
                            serviceCost = ` ($${comparison.cost_breakdown['PostgreSQL'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('container') || serviceNameLower.includes('fargate') || serviceNameLower.includes('cloud run') || serviceNameLower.includes('container apps')) && comparison.cost_breakdown['Containers']) {
                            serviceCost = ` ($${comparison.cost_breakdown['Containers'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        } else if ((serviceNameLower.includes('cdn') || serviceNameLower.includes('cloudfront') || serviceNameLower.includes('s3') || serviceNameLower.includes('blob') || serviceNameLower.includes('storage')) && comparison.cost_breakdown['CDN']) {
                            serviceCost = ` ($${comparison.cost_breakdown['CDN'].toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0})}/mo)`;
                        }
                    }
                }
                
                // Display service type nicely
                const displayServiceType = serviceType.replace(' Service', '');
                html += `<li><strong>${displayServiceType}:</strong> <span style="color: var(--text-primary);">${serviceName}</span><span style="color: ${colors.bg}; font-weight: 700; margin-left: 0.5rem;">${serviceCost}</span></li>`;
            }
        }
        html += '</ul></div>';
    }
    
    // Strengths section
    if (comparison.strengths && comparison.strengths.length > 0) {
        html += '<div class="strengths-section"><strong>Strengths:</strong><ul>';
        comparison.strengths.forEach(strength => {
            if (strength && strength.trim()) {
                html += `<li>${strength.trim()}</li>`;
            }
        });
        html += '</ul></div>';
    }
    
    // Considerations section
    if (comparison.considerations && comparison.considerations.length > 0) {
        html += '<div class="considerations-section"><strong>Considerations:</strong><ul>';
        comparison.considerations.forEach(consideration => {
            if (consideration && consideration.trim()) {
                html += `<li>${consideration.trim()}</li>`;
            }
        });
        html += '</ul></div>';
    }
    
    html += '</div>';
    card.innerHTML = html;
    
    return card;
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

