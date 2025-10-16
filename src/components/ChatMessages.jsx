import { useEffect, useRef } from 'react';
import MessageBubble from './MessageBubble';
import ComponentRenderer from './ComponentRenderer';
import TypingIndicator from './TypingIndicator';

function ChatMessages({ messages, isLoading, onAction }) {
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-50">
      {messages.map((message) => {
        if (message.type === 'component') {
          return (
            <div key={message.id}>
              {message.components.map((component, index) => (
                <div key={`${message.id}-${index}`} className="mb-3">
                  <ComponentRenderer component={component} onAction={onAction} />
                </div>
              ))}
            </div>
          );
        }
        return <MessageBubble key={message.id} message={message} />;
      })}
      {isLoading && <TypingIndicator />}
      <div ref={messagesEndRef} />
    </div>
  );
}

export default ChatMessages;
