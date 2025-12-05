class ConversationList {
    constructor() {
        this.conversations = [];
        this.activeSession = null;
        this.init();
        this.setupEventListeners();
    }

    async init() {
        await this.fetchConversations();
        this.render();
    }

    setupEventListeners() {
        // Handle initial input submission
        const initialSendButton = document.getElementById('initial-sendButton');
        const initialUserInput = document.getElementById('initialUserInput');

        const chatSendButton = document.getElementById('sendButton');
        const chatUserInput = document.getElementById('chatUserInput');

        initialSendButton.addEventListener('click', () => {
            this.handleInitialMessage(initialUserInput.value);
        });

        initialUserInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.handleInitialMessage(initialUserInput.value);
            }
        });

        chatSendButton.addEventListener('click', () => {
            this.handleChatMessage(chatUserInput.value);
        });

        chatUserInput.addEventListener('keypress',  (e)=> {
            if (e.key === 'Enter') {
                this.handleChatMessage(chatUserInput.value);
            }
        });
    }

    async handleInitialMessage(message) {

        if (!message.trim()) return;

        console.log("Handling initial message:", message); // Debugging

        const selectedCategory = document.getElementById('categoryDropdown').value;
        const sessionId = sessionStorage.getItem('session_id');

        // Switch to chat layout
        this.switchToChatLayout();
        
        // Clear the input
        document.getElementById('initialUserInput').value = '';

        // User message
        $("#messages").append(`
            <div class="message user">
                <i class="fas fa-user-circle user-icon"></i>
                <span>${message}</span>
                <button class="source-button-chat" onclick="showSourcePopup(this)" style="display:none">
                    <i class="fa fa-book"></i> View Sources
                </button>
            </div>
        `);
        
        const botMessageId = `bot-message-${Date.now()}`;
        $("#messages").append(`
            <div class="message bot" id="${botMessageId}">
                <div class="message-header">
                    <i class="fas fa-robot bot-icon"></i>
                    <span class="message-content bot-response"></span>
                </div>
                <div class="spinner loading-circle"></div>
                <button class="source-button-chat" onclick="showSourcePopup(this)" style="display:none">
                    <i class="fa fa-book"></i> View Sources
                </button>
                <div class="source-popup hidden">
                    <div class="source-popup-content">
                        <div class="source-popup-header">
                            <h3>Source Citations</h3>
                            <button class="close-popup" onclick="closeSourcePopup(this)">&times;</button>
                        </div>
                        <div class="source-popup-body"></div>
                    </div>
                </div>
            </div>
        `);
        

        // $("#messages").append(`
        //     <div class="message bot" id="${botMessageId}">
        //         <i class="fas fa-robot bot-icon"></i>
        //         <span class="bot-response"></span>
        //         <div class="spinner loading-circle"></div>
        //         <button class="source-button" onclick="showSourcePopup(this)">
        //             <i class="fas fa-quote-right"></i> View Sources
        //         </button>
        //         <div class="source-popup hidden">
        //             <div class="source-popup-content">
        //                 <div class="source-popup-header">
        //                     <h3>Source Citations</h3>
        //                     <button class="close-popup" onclick="closeSourcePopup(this)">&times;</button>
        //                 </div>
        //                 <div class="source-popup-body"></div>
        //             </div>
        //         </div>
        //     </div>
        // `);
        // Store reference to this for use in callback
        const self = this;
        
        // Handle the message send (your existing send message logic)
        $.ajax({
            url: "/chat",
            type: "POST",
            contentType: "application/json",
            data: JSON.stringify({ 
                message: message ,
                category:selectedCategory,
                session_id: sessionId 
            }),
            success: async function (data) {
                console.log("Response received:", data);
                const formattedResponse = processMarkdown(data.response);
                $(`#${botMessageId} .bot-response`).html(formattedResponse);
                $(`#${botMessageId} .spinner`).remove();
                $(`#${botMessageId} .source-button-chat`).css('display', 'inline-flex');
                $(`#${botMessageId} .source-popup-body`).data('citations', data.citations);


                // Refresh conversation list
                await self.fetchConversations();
                self.render();
            },
            error: function () {
                console.error("Error sending message.");
                // $(`#${botMessageId} .bot-response`).html("Error: Unable to get a response.");
                $(`#${botMessageId} .bot-response`).html("I couldn't find the key information to answer your question. Please try rephrasing it.");
                $(`#${botMessageId} .spinner`).remove();
            },
        });
    }

    async handleChatMessage(message) {

        if (!message.trim()) return;

        console.log("Handling chat message:", message); // Debugging

        const selectedCategory = document.getElementById('categoryDropdown').value;
        const sessionId = sessionStorage.getItem('session_id');

        // Clear the input
        document.getElementById('chatUserInput').value = '';

        // User message
        $("#messages").append(`
            <div class="message user">
                <i class="fas fa-user-circle user-icon"></i>
                <span>${message}</span>
            </div>
        `);
        
        // Bot message with spinner
        const botMessageId = `bot-message-${Date.now()}`;
        $("#messages").append(`
            <div class="message bot" id="${botMessageId}">
                <div class="message-header">
                    <i class="fas fa-robot bot-icon"></i>
                    <span class="message-content bot-response"></span>
                </div>
                <div class="spinner loading-circle"></div>
                <button class="source-button-chat" onclick="showSourcePopup(this)" style="display:none">
                    <i class="fa fa-book"></i> View Sources
                </button>
                <div class="source-popup hidden">
                    <div class="source-popup-content">
                        <div class="source-popup-header">
                            <h3>Source Citations</h3>
                            <button class="close-popup" onclick="closeSourcePopup(this)">&times;</button>
                        </div>
                        <div class="source-popup-body"></div>
                    </div>
                </div>
            </div>
        `);
        
        $.ajax({
            url: "/chat",
            type: "POST",
            contentType: "application/json",
            data: JSON.stringify({ message: message ,category:selectedCategory,session_id: sessionId }),
            success: function (data) {
                console.log("Response received:", data);
                console.log("Response received:", data.citations);
                const formattedResponse = processMarkdown(data.response);
                $(`#${botMessageId} .bot-response`).html(formattedResponse);
                $(`#${botMessageId} .bot-response-citation`).html(data.citations);
                $(`#${botMessageId} .spinner`).remove();
                $(`#${botMessageId} .source-button-chat`).css('display', 'inline-flex');
                $(`#${botMessageId} .source-popup-body`).data('citations', data.citations);

            },
            error: function () {
                console.error("Error sending message.");
                // $(`#${botMessageId} .bot-response`).html("Error: Unable to get a response.");
                $(`#${botMessageId} .bot-response`).html("I couldn't find the key information to answer your question. Please try rephrasing it.");
                $(`#${botMessageId} .spinner`).remove();
            },
        });
    }

    switchToChatLayout() {
        const initialLayout = document.getElementById('initial-layout');
        const chatLayout = document.getElementById('chat-layout');

        // Fade out initial layout
        initialLayout.classList.add('fade-out');
        
        setTimeout(() => {
            initialLayout.style.display = 'none';
            chatLayout.style.display = 'block';
            
            // Trigger reflow
            void chatLayout.offsetWidth;
            
            // Fade in chat layout
            chatLayout.classList.add('fade-in');
        }, 300);
    }

    async handleConversationClick(sessionId) {
        this.activeSession = sessionId;
        sessionStorage.setItem('session_id', sessionId);
        
        // Switch to chat layout first
        this.switchToChatLayout();
        
        try {
            const response = await fetch(`/chat_history/${sessionId}`);
            const messages = await response.json();
            
            // Clear existing messages and display historical ones
            const messagesContainer = document.getElementById('messages');
            messagesContainer.innerHTML = '';
            
            messages.forEach(message => {
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${message.message_type === 'user' ? 'user' : 'bot'}`;
                
                // Create message header container
                const messageHeader = document.createElement('div');
                messageHeader.className = 'message-header';

                const iconElement = document.createElement('i');
                iconElement.className = message.message_type === 'user' 
                    ? 'fas fa-user-circle user-icon' 
                    : 'fas fa-robot bot-icon';
                
                const messageContent = document.createElement('span');
                messageContent.innerHTML = message.message_type === 'bot' 
                    ? processMarkdown(message.message)
                    : message.message;
                
                messageDiv.appendChild(iconElement);
                messageDiv.appendChild(messageContent);
                messageDiv.appendChild(messageHeader)

                if (message.message_type === 'ai' && message.message_source) {
                    try {
                        // Parse the stored JSON string
                        const sourceData = JSON.parse(message.message_source);
                        
                        // Create container for source button
                        const sourceButtonContainer = document.createElement('div');
                        sourceButtonContainer.className = 'source-button-container';
                        
                        // Create source button and popup container
                        const sourceButton = document.createElement('button');
                        sourceButton.className = 'source-button';
                        sourceButton.innerHTML = '<i class="fa fa-book"></i> View Sources';
                        sourceButton.onclick = () => showSourcePopup(sourceButton);

                        sourceButtonContainer.appendChild(sourceButton);
                        messageDiv.appendChild(sourceButtonContainer);

                        const popupDiv = document.createElement('div');
                        popupDiv.className = 'source-popup hidden';
                        popupDiv.innerHTML = `
                            <div class="source-popup-content">
                                <div class="source-popup-header">
                                    <h3>Source Citations</h3>
                                    <button class="close-popup" onclick="closeSourcePopup(this)">&times;</button>
                                </div>
                                <div class="source-popup-body"></div>
                            </div>
                        `;

                        // Store the citations data
                        const popupBody = popupDiv.querySelector('.source-popup-body');
                        $(popupBody).data('citations', sourceData);

                        messageDiv.appendChild(sourceButton);
                        messageDiv.appendChild(popupDiv);
                    } catch (e) {
                        console.error('Error parsing message source:', e);
                    }
                }
                messagesContainer.appendChild(messageDiv);
            });

            // Update active states in the conversation list
            this.conversations.forEach(conv => {
                conv.isActive = conv.session_id === sessionId;
            });
            this.render();
        } catch (error) {
            console.error('Error loading conversation:', error);
        }
    }

    async handleNewChat() {
        try {
            const response = await fetch('/new_chat', {
                method: 'POST',
            });
            const data = await response.json();
            
            // Clear messages and update session
            document.getElementById('messages').innerHTML = '';
            sessionStorage.setItem('session_id', data.session_id);
            
            // Switch back to initial layout
            const initialLayout = document.getElementById('initial-layout');
            const chatLayout = document.getElementById('chat-layout');
            
            chatLayout.classList.remove('fade-in');
            chatLayout.style.display = 'none';
            initialLayout.style.display = 'flex';
            initialLayout.classList.remove('fade-out');
            
            // Refresh conversation list
            await this.fetchConversations();
            this.render();
        } catch (error) {
            console.error('Error creating new chat:', error);
        }
    }

    async fetchConversations() {
        try {
            const response = await fetch('/chat_history');
            const data = await response.json();
            
            // Process and group conversations
            this.conversations = data.map(conv => ({
                session_id: conv.session_id,
                timestamp: new Date(conv.timestamp),
                formattedDate: new Date(conv.timestamp).toLocaleDateString(),
                isActive: sessionStorage.getItem('session_id') === conv.session_id,
                title: conv.first_message
            }));

            // Sort by most recent first
            this.conversations.sort((a, b) => b.timestamp - a.timestamp);
        } catch (error) {
            console.error('Error fetching conversations:', error);
        }
    }

    //Show the conversations in the side bar
    render() {
        const sideNav = document.getElementById('mySidenav');
        
        // Clear existing conversations but keep the close button
        const closeBtn = sideNav.querySelector('.closebtn');
        sideNav.innerHTML = '';
        sideNav.appendChild(closeBtn);

        // Add new chat button
        const newChatBtn = document.createElement('button');
        newChatBtn.className = 'new-chat';
        newChatBtn.innerHTML = 'New Chat &nbsp;  &nbsp;  <i class="far fa-comment"></i>';
        newChatBtn.onclick = () => this.handleNewChat();
        sideNav.appendChild(newChatBtn);

        // Add conversations
        const conversationsContainer = document.createElement('div');
        conversationsContainer.className = 'conversations-list';
        
        this.conversations.forEach(conv => {
            const convDiv = document.createElement('div');
            convDiv.className = `conversation-item ${conv.isActive ? 'active' : ''}`;
            convDiv.onclick = () => this.handleConversationClick(conv.session_id);
            
            convDiv.innerHTML = `
                <div class="conversation-date">${conv.formattedDate}</div>
                <div class="conversation-title">${conv.title.length > 30 ? conv.title.substring(0, 30) + '...' : conv.title}</div>
                <button class="delete-btn" title="Delete conversation"><i class="fas fa-trash"></i></button>
            `;

            const deleteBtn = convDiv.querySelector('.delete-btn');
            deleteBtn.onclick = (e) => this.deleteConversation(conv.session_id, e);
            
            conversationsContainer.appendChild(convDiv);
        });

        sideNav.appendChild(conversationsContainer);
    }

    async deleteConversation(sessionId, event) {
        event.stopPropagation();

        const panel = document.getElementById('deleteOneListConfirm');
        const confirmBtn = document.getElementById('delete-confirm-confirmDelete');
        const cancelBtn = document.getElementById('delete-confirm-cancelDelete');
        
        panel.style.display = "block";

        cancelBtn.onclick = function() {
            panel.style.display = "none";
        }

        confirmBtn.onclick = async () => {  // Changed to arrow function to preserve 'this' context
            panel.style.display = "none";
    
            try {
                const response = await fetch(`/delete_chat/${sessionId}`, {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                });
                
                if (response.ok) {
                    // Remove from local array
                    this.conversations = this.conversations.filter(conv => conv.session_id !== sessionId);
                    
                    // If deleted active conversation, create new chat
                    if (sessionStorage.getItem('session_id') === sessionId) {
                        await this.handleNewChat();
                    }
                    
                    // Re-render the list
                    this.render();
                    
                    console.log('Conversation deleted successfully');
                } else {
                    console.error('Failed to delete conversation:', response.status);
                    alert('Failed to delete conversation. Please try again.');
                }
            } catch (error) {
                console.error('Error deleting conversation:', error);
                alert('An error occurred while deleting the conversation.');
            }
        }
    }
}

function processMarkdown(text) {
    // Replace **bold** with <strong>bold</strong>
    text = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    // Replace *italic* with <em>italic</em>
    text = text.replace(/\*(.*?)\*/g, "<em>$1</em>");
    // Replace newlines (\n) with <br>
    text = text.replace(/\n/g, "<br>");
    return text;
}

function showCurrentSourcePopup(button) {

    const popup = button.parentElement.querySelector('.source-popup');
    const popupBody = popup.querySelector('.source-popup-body');
    const citations = $(popupBody).data('citations');

    // Clear previous content
    popupBody.innerHTML = '';

    // Add citations to popup
    if (citations && citations.length > 0) {
        citations.forEach((citation, index) => {
            const citationDiv = document.createElement('div');
            citationDiv.className = 'citation-item';
            citationDiv.innerHTML = `
                <h4>${citation.title || `Source ${index + 1}`}</h4>
                <p>${citation.content}</p>
            `;
            popupBody.appendChild(citationDiv);
        });
    } else {
        popupBody.innerHTML = '<p class="no-sources">No source citations available.</p>';
    }

    // Show popup
    popup.classList.remove('hidden');
}

function showSourcePopup(button) {
    const popup = button.parentElement.querySelector('.source-popup');
    const popupBody = popup.querySelector('.source-popup-body');
    const citations = $(popupBody).data('citations');

    // Clear previous content
    popupBody.innerHTML = '';

    // Add citations to popup
    if (citations && citations.length > 0) {
        citations.forEach((citation, index) => {
            const citationDiv = document.createElement('div');
            citationDiv.className = 'citation-item';
            citationDiv.innerHTML = `
                <h4>${citation.title || `Source ${index + 1}`}</h4>
                <p>${citation.content}</p>
            `;
            popupBody.appendChild(citationDiv);
        });
    } else {
        popupBody.innerHTML = '<p class="no-sources">No source citations available.</p>';
    }

    // Show popup
    popup.classList.remove('hidden');
}

function closeSourcePopup(button) {
    const popup = button.closest('.source-popup');
    popup.classList.add('hidden');
}
