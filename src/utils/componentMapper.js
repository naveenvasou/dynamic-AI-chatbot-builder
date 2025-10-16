import Button from '../components/ui/Button';
import Form from '../components/ui/Form';
import Card from '../components/ui/Card';
import ProductDisplay from '../components/ui/ProductDisplay';
import QuickReplies from '../components/ui/QuickReplies';
import ImageGallery from '../components/ui/ImageGallery';
import Carousel from '../components/ui/Carousel';

const componentMap = {
  button: Button,
  form: Form,
  card: Card,
  product: ProductDisplay,
  quickReplies: QuickReplies,
  imageGallery: ImageGallery,
  carousel: Carousel,
};

/**
 * Get component by type string
 * @param {string} type - Component type identifier
 * @returns {React.Component|null} Component function or null if not found
 */
export function getComponentByType(type) {
  return componentMap[type] || null;
}
