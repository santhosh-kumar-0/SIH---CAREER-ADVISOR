// AI Speaker functionality
document.addEventListener('DOMContentLoaded', function() {
    const aiSpeakerBtn = document.querySelector('.ai-speaker-btn');
    const aiSpeaker = document.querySelector('.ai-speaker');
    const aiClose = document.querySelector('.ai-close');
    const aiInput = document.querySelector('.ai-input input');
    const aiSendBtn = document.querySelector('.ai-input button');
    const aiConversation = document.querySelector('.ai-conversation');
    
    // Toggle AI Speaker
    aiSpeakerBtn.addEventListener('click', () => {
        aiSpeaker.style.display = 'flex';
    });
    
    aiClose.addEventListener('click', () => {
        aiSpeaker.style.display = 'none';
    });
    
    // Send message function
    function sendMessage() {
        const message = aiInput.value.trim();
        if (message === '') return;
        
        // Add user message
        addMessage(message, 'user');
        aiInput.value = '';
        
        // Simulate AI response after a short delay
        setTimeout(() => {
            const aiResponse = generateAIResponse(message);
            addMessage(aiResponse, 'ai');
            // Scroll to bottom of conversation
            aiConversation.scrollTop = aiConversation.scrollHeight;
        }, 1000);
    }
    
    // Send message on button click or Enter key
    aiSendBtn.addEventListener('click', sendMessage);
    aiInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
    
    // Add message to conversation
    function addMessage(text, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add(sender === 'ai' ? 'ai-message' : 'user-message');
        
        if (sender === 'ai') {
            messageDiv.innerHTML = `
                <div class="ai-avatar">
                    <img src="{{ url_for('static', filename='images/ai-avatar.png') }}" alt="AI Avatar">
                </div>
                <div class="message-content">
                    <p>${text}</p>
                </div>
            `;
        } else {
            messageDiv.innerHTML = `
                <div class="message-content" style="margin-left: auto; background-color: #4361ee; color: white;">
                    <p>${text}</p>
                </div>
            `;
        }
        
        aiConversation.appendChild(messageDiv);
        // Scroll to bottom of conversation
        aiConversation.scrollTop = aiConversation.scrollHeight;
    }
    
    // Generate AI response based on user input
    function generateAIResponse(message) {
        const lowerMessage = message.toLowerCase();
        
        if (lowerMessage.includes('career') || lowerMessage.includes('job')) {
            return "I can help you explore career options based on your skills and interests. Would you like to take our career assessment?";
        } else if (lowerMessage.includes('education') || lowerMessage.includes('course') || lowerMessage.includes('degree')) {
            return "I can recommend courses and educational paths. What field are you interested in?";
        } else if (lowerMessage.includes('skill') || lowerMessage.includes('learn')) {
            return "I can analyze your skill gaps and create a learning roadmap. Which career are you targeting?";
        } else if (lowerMessage.includes('college') || lowerMessage.includes('university')) {
            return "I can help you find colleges based on your preferences. What's your budget and preferred location?";
        } else if (lowerMessage.includes('hello') || lowerMessage.includes('hi') || lowerMessage.includes('hey')) {
            return "Hello! I'm your CareerPath assistant. How can I help you with your career and education journey?";
        } else {
            return "I'm here to help with your career and education decisions. You can ask me about career recommendations, education paths, skill development, or college search.";
        }
    }
});