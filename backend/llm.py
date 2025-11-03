"""
LLM utility functions for validation and formatting.
Helper functions used by the orchestration workflow.
"""

import json
from typing import Tuple

# Validation and formatting helpers are used by nodes.py


def validate_llm_output(output: dict) -> Tuple[bool, str]:
    """
    Validate LLM output structure matches expected schema.

    Args:
        output: Dictionary to validate

    Returns:
        Tuple of (is_valid: bool, error_message: str)
    """
    # Check that it's a dictionary
    if not isinstance(output, dict):
        return False, "Output must be a dictionary"

    # At least one of message or components should be present
    if 'message' not in output and 'components' not in output:
        return False, "Output must contain 'message' and/or 'components'"

    # Validate message if present
    if 'message' in output and output['message'] is not None:
        if not isinstance(output['message'], str):
            return False, "'message' must be a string"

    # Validate components if present
    if 'components' in output and output['components'] is not None:
        if not isinstance(output['components'], list):
            return False, "'components' must be a list"

        # Validate each component
        for i, component in enumerate(output['components']):
            if not isinstance(component, dict):
                return False, f"Component {i} must be a dictionary"

            if 'type' not in component:
                return False, f"Component {i} missing 'type' field"

            if 'props' not in component:
                return False, f"Component {i} missing 'props' field"

            comp_type = component['type']
            props = component['props']

            # Validate based on component type
            valid_types = ['button', 'form', 'card', 'product', 'quickReplies', 'imageGallery', 'carousel']
            if comp_type not in valid_types:
                return False, f"Component {i} has invalid type: {comp_type}"

            # Validate props structure for each type
            if comp_type == 'button':
                if 'text' not in props or 'action' not in props:
                    return False, f"Button component {i} missing required props"

            elif comp_type == 'form':
                if 'fields' not in props or 'submitButton' not in props:
                    return False, f"Form component {i} missing required props"
                if not isinstance(props['fields'], list):
                    return False, f"Form component {i} 'fields' must be a list"
                for field in props['fields']:
                    required_keys = ['name', 'label', 'type', 'required']
                    if not all(k in field for k in required_keys):
                        return False, f"Form component {i} has invalid field structure"

            elif comp_type == 'quickReplies':
                if 'options' not in props:
                    return False, f"QuickReplies component {i} missing 'options'"
                if not isinstance(props['options'], list):
                    return False, f"QuickReplies component {i} 'options' must be a list"

            elif comp_type == 'card':
                if 'title' not in props or 'description' not in props:
                    return False, f"Card component {i} missing required props"

            elif comp_type == 'product':
                required_keys = ['name', 'price', 'imageUrl', 'description']
                if not all(k in props for k in required_keys):
                    return False, f"Product component {i} missing required props"

            elif comp_type == 'imageGallery':
                if 'images' not in props:
                    return False, f"ImageGallery component {i} missing 'images'"
                if not isinstance(props['images'], list):
                    return False, f"ImageGallery component {i} 'images' must be a list"

            elif comp_type == 'carousel':
                if 'items' not in props:
                    return False, f"Carousel component {i} missing 'items'"
                if not isinstance(props['items'], list):
                    return False, f"Carousel component {i} 'items' must be a list"

    return True, ""


def format_conversation_history(messages: list) -> str:
    """
    Format conversation history for LLM context.

    Args:
        messages: List of message dictionaries from database

    Returns:
        Formatted string representation of conversation
    """
    if not messages:
        return "No previous conversation."

    formatted = []
    for msg in messages:
        if msg['role'] == 'user' and msg['content']:
            formatted.append(f"User: {msg['content']}")
        elif msg['role'] == 'assistant' and msg['content']:
            formatted.append(f"Assistant: {msg['content']}")
        elif msg['role'] == 'component' and msg['components']:
            comp_types = [c['type'] for c in msg['components']]
            formatted.append(f"Component: Posted {', '.join(comp_types)}")
        elif msg['role'] == 'user' and msg['action']:
            data_str = json.dumps(msg['action_data']) if msg['action_data'] else '{}'
            formatted.append(f"User Action: {msg['action']} (data: {data_str})")

    return "\n".join(formatted)


def format_rag_context(results: list) -> str:
    """
    Format RAG search results for LLM context.

    Args:
        results: List of search result dictionaries

    Returns:
        Formatted string representation of context
    """
    if not results:
        return "No specific context available from the website."

    formatted = []
    for i, result in enumerate(results, 1):
        formatted.append(
            f"[Source {i}] {result['page_title']} ({result['url']})\n{result['text']}"
        )

    return "\n\n".join(formatted)
