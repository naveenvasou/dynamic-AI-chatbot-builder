import { getComponentByType } from '../utils/componentMapper';

function ComponentRenderer({ component, onAction }) {
  const Component = getComponentByType(component.type);

  if (!Component) {
    return (
      <div className="text-red-500 text-sm p-2 bg-red-50 border border-red-300 rounded">
        Unknown component type: {component.type}
      </div>
    );
  }

  return <Component {...component.props} onAction={onAction} />;
}

export default ComponentRenderer;
