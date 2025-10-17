function Button({ text, action, variant = 'primary', onAction }) {
  const handleClick = () => {
    onAction(action, {});
  };

  const variantStyles = {
    primary: 'bg-blue-600 hover:bg-blue-700 text-white',
    secondary: 'bg-gray-200 hover:bg-gray-300 text-gray-800',
  };

  return (
    <button
      onClick={handleClick}
      className={`${variantStyles[variant]} px-6 py-2 rounded-lg font-medium transition-colors`}
    >
      {text}
    </button>
  );
}

export default Button;
