function ProductDisplay({ name, price, imageUrl, description, buttons, onAction }) {
  const handleButtonClick = (button) => {
    onAction(button.action, { productName: name, price });
  };

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden shadow-md">
      <img src={imageUrl} alt={name} className="w-full h-64 object-cover" />
      <div className="p-4">
        <h3 className="font-bold text-xl text-gray-800 mb-1">{name}</h3>
        <p className="text-blue-600 font-semibold text-lg mb-2">${price}</p>
        <p className="text-gray-600 text-sm mb-3">{description}</p>
        {buttons && buttons.length > 0 && (
          <div className="flex gap-2 mt-3">
            {buttons.map((button, index) => {
              const isPrimary = index === 0;
              return (
                <button
                  key={index}
                  onClick={() => handleButtonClick(button)}
                  className={`${
                    isPrimary
                      ? 'bg-blue-600 hover:bg-blue-700 text-white'
                      : 'bg-gray-200 hover:bg-gray-300 text-gray-800'
                  } px-6 py-2 rounded-lg font-medium transition-colors`}
                >
                  {button.text}
                </button>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export default ProductDisplay;
