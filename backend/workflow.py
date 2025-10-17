"""
LangGraph workflow definition for orchestration.
Defines state, graph structure, and execution flow.
"""

import logging
from typing import TypedDict, List, Dict, Any, Optional, Annotated
from langgraph.graph import StateGraph, END
#from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages

# Import nodes and tools
from nodes import orchestrator_node, aggregator_node, composer_node, tools_node
from tools import ALL_TOOLS

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Define workflow state
class WorkflowState(TypedDict):
    """State schema for the orchestration workflow"""

    # User input
    session_id: str
    user_message: str

    # Business configuration (injected at start)
    business_name: str
    business_context: str
    lead_fields: List[str]
    preference_fields: List[str]

    # Prompts (injected at start)
    orchestrator_prompt: str
    composer_prompt: str

    # Messages for LangGraph (includes tool calls and results)
    messages: Annotated[List, add_messages]

    # Context aggregation (Orchestrator's second call)
    context_summary: Optional[str]
    composer_instructions: Optional[str]

    # Composer output
    final_response: Optional[Dict[str, Any]]

    # Error tracking
    errors: Optional[List[str]]


def route_after_orchestrator(state: WorkflowState) -> str:
    """
    Conditional routing after orchestrator_node.
    Routes to tools if tool calls were made, otherwise directly to aggregator.
    """
    messages = state.get("messages", [])

    # Check if the last message has tool calls
    if messages:
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            logger.info(f"Routing to tools node ({len(last_message.tool_calls)} tools)")
            return "tools"

    logger.info("No tools called, routing directly to aggregator")
    return "aggregator"


# Create the workflow graph
def create_workflow():
    """
    Create and compile the LangGraph workflow.

    Returns:
        Compiled workflow app
    """
    # Create graph
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("tools", tools_node)
    #workflow.add_node("tools", ToolNode(ALL_TOOLS))
    workflow.add_node("aggregator", aggregator_node)
    workflow.add_node("composer", composer_node)

    # Set entry point
    workflow.set_entry_point("orchestrator")

    # Add conditional routing after orchestrator
    workflow.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {
            "tools": "tools",
            "aggregator": "aggregator"
        }
    )

    # Add fixed edges
    workflow.add_edge("tools", "aggregator")
    workflow.add_edge("aggregator", "composer")
    workflow.add_edge("composer", END)

    # Compile
    app = workflow.compile()

    logger.info("Workflow compiled successfully")

    return app


# Create singleton instance
_workflow_app = None


def get_workflow_app():
    """Get or create the workflow app (singleton pattern)"""
    global _workflow_app
    if _workflow_app is None:
        _workflow_app = create_workflow()
    return _workflow_app


async def run_workflow(initial_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute the orchestration workflow.

    Args:
        initial_state: Initial workflow state with user input and configuration

    Returns:
        Final state after workflow completion
    """
    try:
        # Ensure messages list exists
        if "messages" not in initial_state:
            initial_state["messages"] = []

        # Ensure errors list exists
        if "errors" not in initial_state:
            initial_state["errors"] = []

        # Get workflow app
        app = get_workflow_app()

        # Execute workflow
        logger.info(f"Starting workflow for session {initial_state.get('session_id')}")
        final_state = await app.ainvoke(initial_state)

        # Log any errors that occurred
        if final_state.get("errors"):
            logger.warning(f"Workflow completed with errors: {final_state['errors']}")
        else:
            logger.info("Workflow completed successfully")

        return final_state

    except Exception as e:
        logger.error(f"Workflow execution failed: {e}", exc_info=True)

        # Return fallback response
        return {
            **initial_state,
            "final_response": {
                "message": "I'm having trouble processing your request right now. Please try again in a moment.",
                "error": True
            },
            "errors": initial_state.get("errors", []) + [f"[workflow] {str(e)}"]
        }
