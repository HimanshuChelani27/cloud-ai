"""Cloud Advisor LangGraph Agent V2 - With Function Calling"""
import os
import json
from typing import Annotated, TypedDict, Sequence, Literal
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from cloud_advisor.pricing_tools import CLOUD_ADVISOR_TOOLS


SYSTEM_PROMPT = """You are an expert Cloud Architecture Advisor with access to real-time pricing tools.

Your workflow:
1. Gather key information: num_microservices, traffic (RPS), budget, region
2. When you have basic info, use your tools to:
   - Call estimate_resource_requirements() to determine needed vCPU/memory
   - Call calculate_container_costs() to get real pricing
   - Call calculate_load_balancer_costs() if traffic > 100 RPS
3. Present recommendations with real costs and clear reasoning

Be efficient - max 2-3 questions before using tools to give recommendations.

Key info needed:
- Number of microservices
- Expected traffic (requests/second or daily users)
- Budget (optional but helpful)
- Region (default to 'us' if not specified)
- Database needs (only if they mention it)

IMPORTANT: Don't recommend databases if user says "no db" or "no database"!
"""


class AgentState(TypedDict):
    """State of the cloud advisor agent"""
    messages: Annotated[Sequence[BaseMessage], add_messages]


class CloudAdvisorAgent:
    """Cloud Advisor Agent with LLM-driven function calling"""
    
    def __init__(self):
        """Initialize the agent with tools"""
        self.llm = AzureChatOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
            temperature=0.3,  # Lower temperature for more consistent recommendations
        )
        
        # Bind tools to LLM
        self.llm_with_tools = self.llm.bind_tools(CLOUD_ADVISOR_TOOLS)
        
        self.memory = MemorySaver()
        self.graph = self._build_graph()
    
    def _build_graph(self):
        """Build the LangGraph workflow with tool calling"""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._call_agent)
        workflow.add_node("tools", ToolNode(CLOUD_ADVISOR_TOOLS))
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        
        # Tool node goes back to agent
        workflow.add_edge("tools", "agent")
        
        return workflow.compile(checkpointer=self.memory)
    
    def _call_agent(self, state: AgentState) -> AgentState:
        """Call the agent with conversation history"""
        messages = state["messages"]
        
        # Add system prompt
        conversation = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
        
        # Call LLM (it will decide whether to call tools or respond)
        response = self.llm_with_tools.invoke(conversation)
        
        return {"messages": [response]}
    
    def _should_continue(self, state: AgentState) -> Literal["continue", "end"]:
        """Determine if we should call tools or end"""
        messages = state["messages"]
        last_message = messages[-1]
        
        # If LLM calls tools, continue to tool node
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "continue"
        
        # Otherwise, end (LLM has provided final response)
        return "end"
    
    def invoke(self, message: str, thread_id: str = "default") -> str:
        """Invoke the agent with a message"""
        import asyncio
        
        # Check if we're in an event loop
        try:
            loop = asyncio.get_running_loop()
            # If we're in an async context, create a new thread
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                result = pool.submit(self._sync_invoke, message, thread_id).result()
                return result
        except RuntimeError:
            # No running loop, call directly
            return self._sync_invoke(message, thread_id)
    
    def _sync_invoke(self, message: str, thread_id: str) -> str:
        """Synchronous invoke implementation"""
        config = {"configurable": {"thread_id": thread_id}}
        
        # Create input state
        input_state = {
            "messages": [HumanMessage(content=message)]
        }
        
        # Run the graph
        try:
            result = self.graph.invoke(input_state, config=config)
        except Exception as e:
            print(f"Error in agent execution: {e}")
            return f"I encountered an error: {str(e)}. Please try again."
        
        # Get the last AI message
        if result.get("messages"):
            last_message = result["messages"][-1]
            if isinstance(last_message, AIMessage):
                return last_message.content
        
        return "I'm here to help you choose the right cloud services. Can you tell me about your project?"
    
    async def _async_invoke(self, state, config):
        """Async invoke helper"""
        return self.graph.invoke(state, config=config)

