function ChatHeader({ onMinimize }) {
  return (
    <div className="flex justify-between items-center p-4 bg-blue-600 text-white rounded-t-lg">
      <h2 className="font-semibold text-lg">AI Chat Assistant</h2>
      <button
        onClick={onMinimize}
        className="text-white hover:bg-blue-700 rounded px-3 py-1 transition-colors"
      >
        &#x2212;
      </button>
    </div>
  );
}

export default ChatHeader;
