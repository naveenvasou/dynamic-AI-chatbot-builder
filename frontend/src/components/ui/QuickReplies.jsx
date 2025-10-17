function QuickReplies({ options, onAction }) {
  const handleOptionClick = (option) => {
    onAction(option.action, { selectedOption: option.text });
  };

  return (
    <div className="flex flex-wrap gap-2 p-2">
      {options.map((option, index) => (
        <button
          key={index}
          onClick={() => handleOptionClick(option)}
          className="bg-white border-2 border-blue-600 text-blue-600 hover:bg-blue-50 px-4 py-2 rounded-full text-sm font-medium transition-colors"
        >
          {option.text}
        </button>
      ))}
    </div>
  );
}

export default QuickReplies;
