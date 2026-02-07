document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('pdf-upload');
    const statusMsg = document.getElementById('status-msg');

    const chatHistory = document.getElementById('chat-history');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const uploadLabel = document.getElementById('upload-btn-label');

    // Add typing indicator
    function showTyping() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'typing-indicator message bot-message';
        typingDiv.id = 'typing-indicator';
        typingDiv.innerHTML = `
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
        `;
        chatHistory.appendChild(typingDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    // Remove typing indicator
    function removeTyping() {
        const typingDiv = document.getElementById('typing-indicator');
        if (typingDiv) typingDiv.remove();
    }

    // Add message to chat
    function addMessage(text, isUser = false) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;

        if (isUser) {
            msgDiv.textContent = text;
        } else {
            // Check if 'marked' is available
            if (typeof marked !== 'undefined') {
                msgDiv.innerHTML = marked.parse(text);
            } else {
                msgDiv.textContent = text;
            }
        }

        chatHistory.appendChild(msgDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    // Handle File Upload
    fileInput.addEventListener('change', async () => {
        if (fileInput.files.length === 0) return;

        const file = fileInput.files[0];
        const formData = new FormData();
        formData.append('file', file);

        statusMsg.textContent = `Uploading ${file.name}...`;
        statusMsg.classList.add('visible');
        uploadLabel.style.opacity = '0.5';
        uploadLabel.style.pointerEvents = 'none';

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            const result = await response.json();

            if (response.ok) {
                statusMsg.textContent = 'PDF Ready!';
                statusMsg.style.color = '#10b981';
                setTimeout(() => {
                    statusMsg.classList.remove('visible');
                    statusMsg.textContent = '';
                }, 3000);
                addMessage(`I've analyzed **${file.name}**. Ask me anything about it!`, false);
            } else {
                statusMsg.textContent = `Error: ${result.error}`;
                statusMsg.style.color = '#ef4444';
            }
        } catch (error) {
            statusMsg.textContent = 'Upload failed.';
            console.error(error);
        } finally {
            uploadLabel.style.opacity = '1';
            uploadLabel.style.pointerEvents = 'auto';
            fileInput.value = ''; // Reset input to allow re-uploading same file
        }
    });

    // Handle Chat
    async function sendMessage() {
        const text = userInput.value.trim();
        if (!text) return;

        addMessage(text, true);
        userInput.value = '';
        showTyping();

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question: text })
            });

            removeTyping();

            const result = await response.json();

            if (result.answer) {
                addMessage(result.answer, false);
            } else if (result.error) {
                addMessage(`Error: ${result.error}`, false);
            } else {
                addMessage("Sorry, I couldn't get an answer.", false);
            }
        } catch (error) {
            removeTyping();
            addMessage("Error connecting to server.", false);
            console.error(error);
        }
    }

    sendBtn.addEventListener('click', sendMessage);

    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
});
