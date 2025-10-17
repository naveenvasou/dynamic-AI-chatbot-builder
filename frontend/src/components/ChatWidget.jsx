import { useState } from 'react';
import ChatToggleButton from './ChatToggleButton';
import ChatContainer from './ChatContainer';

function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);

  const toggleWidget = () => {
    setIsOpen((prev) => !prev);
  };

  return (
    <div className="fixed bottom-5 right-5 z-[9999]">
      {isOpen ? (
        <ChatContainer onClose={toggleWidget} />
      ) : (
        <ChatToggleButton onClick={toggleWidget} />
      )}
    </div>
  );
}

export default ChatWidget;
