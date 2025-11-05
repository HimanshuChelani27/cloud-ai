"""
LangGraph Agent Implementation with Azure OpenAI
"""
import os
from typing import Annotated, TypedDict, Sequence
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """State of the agent."""
    messages: Annotated[Sequence[BaseMessage], add_messages]


class LangGraphAgent:
    """A simple LangGraph agent using Azure OpenAI."""
    
    def __init__(self):
        """Initialize the agent with Azure OpenAI."""
        self.llm = AzureChatOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
            temperature=0.7,
            streaming=False
        )
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._call_model)
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add edge to end
        workflow.add_edge("agent", END)
        
        # Compile the graph
        return workflow.compile()
    
    def _call_model(self, state: AgentState) -> AgentState:
        """Call the LLM with the current state."""
        messages = state["messages"]
        response = self.llm.invoke(messages)
        
        # Smart alerts feature (if enabled)
        if os.getenv("ENABLE_SMART_ALERTS", "false").lower() == "true":
            # You can add custom logic here for smart alerts
            print(f"[SMART ALERT] Response generated with {len(response.content)} characters")
        
        return {"messages": [response]}
    
    async def astream(self, message: str):
        """Stream responses from the agent."""
        state = {"messages": [HumanMessage(content=message)]}
        
        async for event in self.graph.astream(state):
            for value in event.values():
                if "messages" in value and value["messages"]:
                    last_message = value["messages"][-1]
                    if isinstance(last_message, AIMessage):
                        yield last_message.content
    
    def invoke(self, message: str) -> str:
        """Invoke the agent with a message."""
        state = {"messages": [HumanMessage(content=message)]}
        result = self.graph.invoke(state)
        
        # Get the last message (the AI's response)
        if result["messages"]:
            last_message = result["messages"][-1]
            if isinstance(last_message, AIMessage):
                return last_message.content
        
        return "No response generated."

