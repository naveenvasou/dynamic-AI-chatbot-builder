function Carousel({ items, onAction }) {
  const handleButtonClick = (item) => {
    if (item.button) {
      onAction(item.button.action, { title: item.title });
    }
  };

  return (
    <div className="flex gap-3 overflow-x-auto p-2 bg-gray-50 rounded-lg scrollbar-thin">
      {items.map((item, index) => (
        <div
          key={index}
          className="flex-shrink-0 w-64 bg-white border border-gray-200 rounded-lg overflow-hidden shadow-sm"
        >
          <img src={item.imageUrl} alt={item.title} className="w-full h-40 object-cover" />
          <div className="p-3">
            <h4 className="font-semibold text-gray-800 mb-1 text-sm">{item.title}</h4>
            <p className="text-gray-600 text-xs mb-2 line-clamp-2">{item.description}</p>
            {item.button && (
              <button
                onClick={() => handleButtonClick(item)}
                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-1 rounded text-xs font-medium transition-colors w-full"
              >
                {item.button.text}
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

export default Carousel;
