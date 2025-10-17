"""
LLM integration with Gemini 2.5 Flash Lite.
Handles response generation with structured output validation.
"""

import json
from typing import Optional, Dict, Any, Tuple
import google.generativeai as genai
from config import (
    GEMINI_API_KEY,
    MAX_TOKENS,
    SYSTEM_PROMPT_TEMPLATE,
    BUSINESS_NAME,
    LEAD_FORM_FIELDS,
    USER_PREFERENCE_FIELDS
)
from database import (
    get_conversation_history,
    get_lead,
    get_preferences,
    save_message,
    save_lead,
    save_preference
)
from vector_store import hybrid_search
import json
import sys

file_path = 'client_configs.json'

with open(file_path, 'r') as file:
   configs = json.load(file)

# Initialize Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("WARNING: GEMINI_API_KEY not set. LLM will not work.")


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


def generate_response(
    user_message: Optional[str] = None,
    session_id: str = "",
    action: Optional[str] = None,
    action_data: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Generate AI response using Gemini with RAG context and conversation history.

    Args:
        user_message: User's text input (or None if action callback)
        session_id: Current session ID
        action: Action name from button/form click
        action_data: Data from action

    Returns:
        Dictionary with 'message' and/or 'components' keys
    """
    try:
        # 1. Handle action-triggered data storage FIRST
        if action and action_data:
            # If this is a lead submission
            if action == "submit_lead":
                save_lead(session_id, action_data)
                print(f"Lead saved for session {session_id}: {action_data}")

            # If this is a preference action, try to extract preference
            else:
                # Check if action matches any preference field
                for pref_field in USER_PREFERENCE_FIELDS:
                    if pref_field.lower() in action.lower():
                        # Extract value from action_data
                        value = action_data.get('selectedOption') or action_data.get(pref_field)
                        if value:
                            save_preference(session_id, pref_field, str(value))
                            print(f"Preference saved for session {session_id}: {pref_field}={value}")

        # 2. Retrieve conversation history
        history = get_conversation_history(session_id, limit=10)
        formatted_history = format_conversation_history(history)

        # 3. Check lead status
        lead = get_lead(session_id)
        lead_collected = "yes" if lead else "no"

        # 4. Check preferences status
        preferences = get_preferences(session_id)
        collected_prefs = list(preferences.keys()) if preferences else []

        # 5. RAG context retrieval
        rag_context = ""
        if user_message:
            search_results = hybrid_search(user_message, top_k=3)
            rag_context = format_rag_context(search_results)

        # 6. Build system prompt
        user_input = ""
        if user_message:
            user_input = f'User message: "{user_message}"'
        elif action:
            user_input = f'User performed action: "{action}" with data: {json.dumps(action_data)}'

        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            business_name=BUSINESS_NAME,
            lead_fields=", ".join(LEAD_FORM_FIELDS),
            lead_collected=lead_collected,
            preference_fields=", ".join(USER_PREFERENCE_FIELDS),
            collected_preferences=", ".join(collected_prefs) if collected_prefs else "none",
            rag_context=rag_context,
            conversation_history=formatted_history,
            user_input=user_input,
            intents=configs["intents"],
            conversation_flows=configs["conversation_flows"]
        )

        # 7. Call Gemini API
        if not GEMINI_API_KEY:
            raise Exception("GEMINI_API_KEY not configured")

        model = genai.GenerativeModel('gemini-2.5-flash-lite')

        response = model.generate_content(
            system_prompt,
            generation_config={
                'max_output_tokens': MAX_TOKENS,
                'temperature': 0.7,
            }
        )

        # 8. Parse response
        if not response or not response.text:
            raise Exception("Empty response from Gemini")

        response_text = response.text.strip()

        # Try to extract JSON from response (may have markdown code blocks)
        if '```json' in response_text:
            # Extract JSON from code block
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            # Extract from generic code block
            start = response_text.find('```') + 3
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()

        # Parse JSON
        try:
            parsed_output = json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
            print(f"Raw response: {response_text}")
            raise Exception("Failed to parse LLM response as JSON")

        # 9. Validate output
        is_valid, error_msg = validate_llm_output(parsed_output)

        if not is_valid:
            print(f"Validation error: {error_msg}")
            print(f"Invalid output: {parsed_output}")
            # Return fallback response
            return {
                "message": "I apologize, but I'm having trouble formatting my response. Could you please rephrase your question?"
            }

        # 10. Return validated response
        return parsed_output

    except Exception as e:
        _, _, tb = sys.exc_info() 
    
        # Trace the traceback object until the last (most recent) frame
        f = tb
        while f.tb_next:
            f = f.tb_next
            
        # 'f.tb_frame' is the frame object where the exception occurred
        filename = f.tb_frame.f_code.co_filename
        line_number = f.tb_lineno

        print(f"Error found in file: {filename} at line {line_number}")
        print(f"Error generating response: {e}")
        # Return fallback response
        return {
            "message": "I'm having trouble connecting right now. Please try again in a moment."
        }
