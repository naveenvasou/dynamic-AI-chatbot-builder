"""
LangGraph node implementations for orchestration workflow.
Contains orchestrator_node, aggregator_node, and composer_node.
"""

import json
import logging
from typing import Dict, Any
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import os

# Import existing validation and formatting functions
from llm import validate_llm_output, format_conversation_history, format_rag_context
from tools import ALL_TOOLS

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_orchestrator_llm():
    """Create Orchestrator LLM with tool binding"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set")

    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        google_api_key=api_key,
        temperature=0.7,
        timeout=15,
        max_output_tokens=800
    )


def create_composer_llm():
    """Create Composer LLM"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set")

    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        google_api_key=api_key,
        temperature=0.7,
        timeout=20,
        max_output_tokens=1000
    )


async def orchestrator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyzes user message and decides which tools to call.
    Returns tool calls via LangGraph binding.
    """
    try:
        # Get ORCHESTRATOR_PROMPT from state (will be injected by workflow)
        orchestrator_prompt = state.get("orchestrator_prompt", "")

        # Build prompt with state variables
        prompt = orchestrator_prompt.format(
            business_name=state["business_name"],
            business_context=state.get("business_context", ""),
            lead_fields=", ".join(state.get("lead_fields", [])),
            preference_fields=", ".join(state.get("preference_fields", [])),
            user_message=state["user_message"],
            session_id=state["session_id"]
        )

        # Initialize LLM with tools bound
        llm = create_orchestrator_llm()
        llm_with_tools = llm.bind_tools(ALL_TOOLS)

        # Call LLM
        messages = [HumanMessage(content=prompt)]
        response = await llm_with_tools.ainvoke(messages)

        logger.info(f"Orchestrator selected {len(response.tool_calls) if hasattr(response, 'tool_calls') else 0} tools")

        # Return response (LangGraph extracts tool_calls automatically)
        return {"messages": [response]}

    except Exception as e:
        logger.error(f"Orchestrator node failed: {e}", exc_info=True)
        # Return error state
        return {
            "errors": state.get("errors", []) + [f"[orchestrator_node] {str(e)}"],
            "messages": []
        }


async def aggregator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Synthesizes tool results into dense context summary and composer instructions.
    This is the Orchestrator's second call.
    """
    try:
        # Extract tool results from messages
        tool_results = extract_tool_results_from_messages(state.get("messages", []))

        # If no tool results (direct path), create minimal context
        if not tool_results:
            return {
                "context_summary": "No additional context needed for this query.",
                "composer_instructions": "Generate a helpful, direct response to the user's message."
            }

        # Build aggregation prompt
        formatted_results = format_tool_results_for_aggregator(tool_results)

        aggregation_prompt = f"""You are analyzing context collected from tools to prepare instructions for a response composer.

        User message: {state['user_message']}

        Tool Results:
        {formatted_results}

        Your task:
        1. Create a dense summary of relevant context (only what's needed for the response)
        2. Generate specific instructions for the composer on what to include
        3. Suggest UI components to use if applicable (buttons, forms, cards, etc.)

        Return JSON:
        {{
            "context_summary": "dense summary of relevant context",
            "composer_instructions": "specific instructions for composer including tone, what to mention, and which UI components to use"
        }}
        """

        # Call Orchestrator LLM for aggregation
        llm = create_orchestrator_llm()
        messages = [HumanMessage(content=aggregation_prompt)]
        response = await llm.ainvoke(messages)

        # Parse JSON response
        response_text = response.content.strip()

        # Handle markdown code blocks
        if '```json' in response_text:
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            start = response_text.find('```') + 3
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()

        result = json.loads(response_text)

        logger.info("Aggregator created context summary and instructions")

        return {
            "context_summary": result.get("context_summary", ""),
            "composer_instructions": result.get("composer_instructions", "")
        }

    except Exception as e:
        logger.warning(f"Aggregator node failed: {e}, passing simplified context", exc_info=True)
        # Fallback: pass simplified instructions
        tool_results = extract_tool_results_from_messages(state.get("messages", []))
        return {
            "context_summary": format_tool_results_for_aggregator(tool_results) if tool_results else "",
            "composer_instructions": "Generate a helpful response based on available context and user message.",
            "errors": state.get("errors", []) + [f"[aggregator_node] {str(e)}"]
        }


async def composer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates final response with proper formatting and UI components.
    """
    try:
        # Get COMPOSER_PROMPT from state
        composer_prompt = state.get("composer_prompt", "")

        # Build prompt with state variables
        prompt = composer_prompt.format(
            business_name=state["business_name"],
            context_summary=state.get("context_summary", ""),
            composer_instructions=state.get("composer_instructions", ""),
            user_message=state["user_message"]
        )

        # Call Composer LLM
        llm = create_composer_llm()
        messages = [HumanMessage(content=prompt)]
        response = await llm.ainvoke(messages)

        # Parse response
        response_text = response.content.strip()

        # Handle markdown code blocks
        if '```json' in response_text:
            start = response_text.find('```json') + 7
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()
        elif '```' in response_text:
            start = response_text.find('```') + 3
            end = response_text.find('```', start)
            response_text = response_text[start:end].strip()

        # Parse JSON
        try:
            parsed_output = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"Composer JSON parse error: {e}")
            logger.error(f"Raw response: {response_text}")
            raise Exception("Failed to parse composer response as JSON")

        # Validate output using existing validation
        is_valid, error_msg = validate_llm_output(parsed_output)

        if not is_valid:
            logger.warning(f"Composer validation failed: {error_msg}")
            # Try to salvage what we can
            if 'message' in parsed_output and parsed_output['message']:
                parsed_output = {"message": parsed_output['message']}
            else:
                parsed_output = {
                    "message": "I apologize, but I'm having trouble formatting my response. Could you please rephrase your question?"
                }

        # Ensure at least message or components exists
        if not parsed_output.get("message") and not parsed_output.get("components"):
            parsed_output["message"] = "I'm here to help! What would you like to know?"

        logger.info("Composer generated final response")

        return {"final_response": parsed_output}

    except Exception as e:
        logger.error(f"Composer node failed: {e}", exc_info=True)
        # Critical failure - return fallback response
        return {
            "final_response": {
                "message": "I apologize, but I'm experiencing technical difficulties. Please try again in a moment.",
                "error": True
            },
            "errors": state.get("errors", []) + [f"[composer_node] {str(e)}"]
        }


def extract_tool_results_from_messages(messages: list) -> Dict[str, Any]:
    """
    Extract tool results from LangGraph messages.

    Args:
        messages: List of LangGraph messages

    Returns:
        Dictionary mapping tool names to their results
    """
    tool_results = {}

    for msg in messages:
        # Check if this is a ToolMessage
        if hasattr(msg, 'type') and msg.type == 'tool':
            tool_name = msg.name if hasattr(msg, 'name') else 'unknown_tool'
            try:
                # Tool results are in the content
                result = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                tool_results[tool_name] = result
            except (json.JSONDecodeError, AttributeError):
                logger.warning(f"Could not parse tool result for {tool_name}")
                tool_results[tool_name] = {"success": False, "error": "Failed to parse result"}

    return tool_results


def format_tool_results_for_aggregator(tool_results: Dict[str, Any]) -> str:
    """
    Format tool results into readable text for aggregator.

    Args:
        tool_results: Dictionary of tool results

    Returns:
        Formatted string representation
    """
    if not tool_results:
        return "No tool results available."

    formatted = []

    for tool_name, result in tool_results.items():
        if not isinstance(result, dict):
            formatted.append(f"**{tool_name}**: Invalid result format")
            continue

        if result.get("success"):
            if "rag_search" in tool_name:
                count = result.get("count", 0)
                if count > 0:
                    formatted.append(f"**Business Knowledge**: Found {count} relevant documents from website")
                    # Include snippets
                    for i, doc in enumerate(result.get("results", [])[:2], 1):
                        formatted.append(f"  - {doc.get('page_title', 'Unknown')}: {doc.get('text', '')[:200]}...")
                else:
                    formatted.append("**Business Knowledge**: No relevant documents found")

            elif "conversation_history" in tool_name:
                count = result.get("message_count", 0)
                if count > 0:
                    formatted.append(f"**Conversation History**: {count} previous messages")
                    # Include recent messages
                    for msg in result.get("history", [])[-3:]:
                        role = msg.get("role", "unknown")
                        content = msg.get("content", "")
                        if content:
                            formatted.append(f"  - {role}: {content[:100]}...")
                else:
                    formatted.append("**Conversation History**: No previous messages")

            elif "lead_status" in tool_name:
                if result.get("lead_collected"):
                    lead_data = result.get("lead_data", {})
                    formatted.append(f"**Lead Status**: Collected (Name: {lead_data.get('name', 'N/A')}, Email: {lead_data.get('email', 'N/A')})")
                else:
                    formatted.append("**Lead Status**: Not yet collected")

            elif "preferences" in tool_name:
                prefs = result.get("preferences", {})
                if prefs:
                    pref_str = ", ".join([f"{k}={v}" for k, v in prefs.items()])
                    formatted.append(f"**User Preferences**: {pref_str}")
                else:
                    formatted.append("**User Preferences**: None collected")
        else:
            error = result.get("error", "Unknown error")
            formatted.append(f"**{tool_name}**: Failed - {error}")

    return "\n".join(formatted)

# Create a custom tool execution node
async def tools_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Execute tools based on tool calls in the last message"""
    messages = state.get("messages", [])
    last_message = messages[-1] if messages else None
    
    # Get tool calls from the last message
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        tool_calls = last_message.tool_calls
    elif isinstance(last_message, AIMessage) and hasattr(last_message, 'additional_kwargs'):
        # Handle different message formats
        tool_calls = last_message.additional_kwargs.get('tool_calls', [])
    else:
        return state
    
    # Create a mapping of tool names to tool objects
    tools_by_name = {tool.name: tool for tool in ALL_TOOLS}
    
    # Execute each tool call
    tool_messages = []
    for tool_call in tool_calls:
        tool_name = tool_call.get("name") if isinstance(tool_call, dict) else tool_call.name
        tool_args = tool_call.get("args", {}) if isinstance(tool_call, dict) else tool_call.args
        tool_id = tool_call.get("id") if isinstance(tool_call, dict) else tool_call.id
        
        if tool_name in tools_by_name:
            try:
                tool = tools_by_name[tool_name]
                result = tool.invoke(tool_args)
                tool_messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_id,
                        name=tool_name
                    )
                )
            except Exception as e:
                tool_messages.append(
                    ToolMessage(
                        content=f"Error executing {tool_name}: {str(e)}",
                        tool_call_id=tool_id,
                        name=tool_name,
                        is_error=True
                    )
                )
    
    # Add tool messages to state
    return {
        "messages": messages + tool_messages
    }
