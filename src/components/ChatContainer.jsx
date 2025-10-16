import { useState } from 'react';
import ChatHeader from './ChatHeader';
import ChatMessages from './ChatMessages';
import ChatInput from './ChatInput';
import { sendMessage, sendAction } from '../services/api';
import { getSessionId } from '../utils/sessionManager';

function ChatContainer({ onClose }) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const handleSendMessage = async (messageText) => {
    // Add user message to chat
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: messageText,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);

    // Set loading state
    setIsLoading(true);

    try {
      // Get session ID and send message to API
      const sessionId = getSessionId();
      const response = await sendMessage(messageText, sessionId);

      // Process response
      processAIResponse(response);
    } catch (error) {
      // Display error message in chat
      const errorMessage = {
        id: Date.now(),
        type: 'error',
        content: error.message,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAction = async (action, data) => {
    // Set loading state
    setIsLoading(true);

    try {
      // Get session ID and send action to API
      const sessionId = getSessionId();
      const response = await sendAction(action, data, sessionId);

      // Process response
      processAIResponse(response);
    } catch (error) {
      // Display error message in chat
      const errorMessage = {
        id: Date.now(),
        type: 'error',
        content: error.message,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const processAIResponse = (response) => {
    const newMessages = [];

    // If response has message text, add it as AI message
    if (response.message && response.message.trim() !== '') {
      newMessages.push({
        id: Date.now(),
        type: 'ai',
        content: response.message,
        timestamp: new Date(),
      });
    }

    // If response has components, add them
    if (response.components && response.components.length > 0) {
      newMessages.push({
        id: Date.now() + 1,
        type: 'component',
        components: response.components,
        timestamp: new Date(),
      });
    }

    setMessages((prev) => [...prev, ...newMessages]);
  };

  return (
    <div className="w-96 h-[600px] bg-white rounded-lg shadow-2xl flex flex-col border border-gray-200">
      <ChatHeader onMinimize={onClose} />
      <ChatMessages messages={messages} isLoading={isLoading} onAction={handleAction} />
      <ChatInput onSendMessage={handleSendMessage} disabled={false} />
    </div>
  );
}

export default ChatContainer;
