function MessageBubble({ message }) {
  const { type, content } = message;

  if (type === 'user') {
    return (
      <div className="flex justify-end">
        <div className="bg-blue-600 text-white rounded-lg px-4 py-2 max-w-[80%]">
          {content}
        </div>
      </div>
    );
  }

  if (type === 'ai') {
    return (
      <div className="flex justify-start">
        <div className="bg-white border border-gray-200 text-gray-800 rounded-lg px-4 py-2 max-w-[80%]">
          {content}
        </div>
      </div>
    );
  }

  if (type === 'error') {
    return (
      <div className="flex justify-center">
        <div className="bg-red-100 text-red-700 border border-red-300 rounded-lg px-4 py-2 max-w-[90%] text-sm">
          {content}
        </div>
      </div>
    );
  }

  return null;
}

export default MessageBubble;
