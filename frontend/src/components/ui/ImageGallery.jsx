function ImageGallery({ images }) {
  const gridClass = images.length === 1 ? 'grid-cols-1' : 'grid-cols-2';

  return (
    <div className={`grid ${gridClass} gap-2 p-2 bg-white border border-gray-200 rounded-lg`}>
      {images.map((image, index) => (
        <div key={index} className="relative">
          <img
            src={image.url}
            alt={image.caption || `Image ${index + 1}`}
            className="w-full h-32 object-cover rounded"
          />
          {image.caption && (
            <p className="text-xs text-gray-600 mt-1 text-center">{image.caption}</p>
          )}
        </div>
      ))}
    </div>
  );
}

export default ImageGallery;
