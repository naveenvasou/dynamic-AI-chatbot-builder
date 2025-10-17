function ChatToggleButton({ onClick }) {
  return (
    <button
      onClick={onClick}
      className="w-16 h-16 rounded-full bg-blue-600 hover:bg-blue-700 shadow-lg hover:shadow-xl transition-all duration-200 flex items-center justify-center text-white text-3xl"
      aria-label="Open chat"
    >
      💬
    </button>
  );
}

export default ChatToggleButton;
