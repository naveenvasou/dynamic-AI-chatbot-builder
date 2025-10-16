function Card({ title, description, imageUrl, button, onAction }) {
  const handleButtonClick = () => {
    if (button) {
      onAction(button.action, { title });
    }
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden shadow-sm hover:shadow-md transition-shadow">
      {imageUrl && (
        <img src={imageUrl} alt={title} className="w-full h-48 object-cover" />
      )}
      <div className="p-4">
        <h3 className="font-semibold text-lg text-gray-800 mb-2">{title}</h3>
        <p className="text-gray-600 text-sm mb-3">{description}</p>
        {button && (
          <button
            onClick={handleButtonClick}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-medium transition-colors mt-3"
          >
            {button.text}
          </button>
        )}
      </div>
    </div>
  );
}

export default Card;
