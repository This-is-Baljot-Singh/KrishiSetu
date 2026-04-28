"""
Agent base classes and utilities for KrishiSetu.

Provides foundational agent infrastructure including memory management,
configuration, base agent protocols, and Agent-to-Agent (A2A) communication.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class MemoryIsolationStrategy(Enum):
    """Memory isolation strategies for agent context optimization."""

    NONE = "none"  # Context Drop: No contents included
    IMMEDIATE = "immediate"  # Only immediate, necessary data
    FULL = "full"  # Complete context


@dataclass
class AgentMemory:
    """
    Agent memory with context drop strategy for TTFT optimization.
    
    Implements the Context Drop strategy to minimize token usage by
    only including necessary data in agent processing.
    """

    messages: List[Dict[str, str]] = field(default_factory=list)
    total_tokens: int = 0
    isolation_strategy: MemoryIsolationStrategy = MemoryIsolationStrategy.IMMEDIATE
    max_memory_messages: int = 10
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def add_message(
        self, role: str, content: str, include_in_context: bool = True
    ) -> None:
        """
        Add a message to agent memory.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            include_in_context: Whether to include in context for next call (Context Drop)
        """
        message = {
            "role": role,
            "content": content,
            "include_in_context": include_in_context,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.messages.append(message)
        
        # Trim old messages to optimize for TTFT
        if len(self.messages) > self.max_memory_messages:
            self.messages = self.messages[-self.max_memory_messages :]
            logger.info(
                f"Trimmed memory to {self.max_memory_messages} messages for TTFT"
            )
    
    def get_context_messages(self) -> List[Dict[str, str]]:
        """
        Get messages filtered by isolation strategy (Context Drop).
        
        Returns:
            List of messages to include in agent context
        """
        if self.isolation_strategy == MemoryIsolationStrategy.NONE:
            return []
        elif self.isolation_strategy == MemoryIsolationStrategy.IMMEDIATE:
            # Only include messages marked for context inclusion
            return [
                {"role": m["role"], "content": m["content"]}
                for m in self.messages
                if m.get("include_in_context", True)
            ]
        else:  # FULL
            return [
                {"role": m["role"], "content": m["content"]} for m in self.messages
            ]
    
    def clear(self) -> None:
        """Clear all messages from memory."""
        self.messages = []
        self.total_tokens = 0
        logger.info("Agent memory cleared")


@dataclass
class AgentConfig:
    """Configuration for agent initialization."""

    name: str
    model: str = "gemini-3-pro"  # Vertex AI Gemini model
    temperature: float = 0.1  # Deterministic for risk diagnoses
    max_tokens: int = 2048
    top_p: float = 0.95
    top_k: int = 40
    region: str = "us-central1"
    project_id: Optional[str] = None
    memory_isolation: MemoryIsolationStrategy = MemoryIsolationStrategy.IMMEDIATE


@dataclass
class A2AMessage:
    """Agent-to-Agent communication message protocol."""
    
    source_agent: str
    target_agent: str
    message_id: str
    message_type: str  # "request", "response", "event"
    payload: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    correlation_id: Optional[str] = None  # For tracking request-response pairs
    status: str = "pending"  # pending, completed, failed
    response: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "source_agent": self.source_agent,
            "target_agent": self.target_agent,
            "message_id": self.message_id,
            "message_type": self.message_type,
            "payload": self.payload,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "status": self.status,
            "response": self.response,
        }


@dataclass
class A2ACommunicationBus:
    """Message bus for Agent-to-Agent communication."""
    
    agents: Dict[str, "BaseAgent"] = field(default_factory=dict)
    message_queue: List[A2AMessage] = field(default_factory=list)
    message_handlers: Dict[str, Callable] = field(default_factory=dict)
    
    def register_agent(self, agent: "BaseAgent") -> None:
        """Register an agent in the communication bus."""
        self.agents[agent.config.name] = agent
        logger.info(f"Registered agent: {agent.config.name}")
    
    def register_handler(
        self, agent_name: str, message_type: str, handler: Callable
    ) -> None:
        """Register a message handler for an agent."""
        key = f"{agent_name}:{message_type}"
        self.message_handlers[key] = handler
        logger.info(f"Registered handler for {key}")
    
    async def send_message(self, message: A2AMessage) -> Dict[str, Any]:
        """
        Send a message from one agent to another.
        
        Args:
            message: A2A message to send
            
        Returns:
            Response from target agent
        """
        if message.target_agent not in self.agents:
            raise ValueError(f"Target agent {message.target_agent} not registered")
        
        logger.info(
            f"A2A[{message.source_agent} → {message.target_agent}] "
            f"Message: {message.message_type}"
        )
        
        # Add to queue for tracking
        self.message_queue.append(message)
        
        # Get handler for target agent and message type
        handler_key = f"{message.target_agent}:{message.message_type}"
        
        if handler_key not in self.message_handlers:
            raise ValueError(f"No handler for {handler_key}")
        
        handler = self.message_handlers[handler_key]
        
        try:
            # Call handler with message payload
            response = await handler(message.payload)
            message.status = "completed"
            message.response = response
            logger.info(f"A2A[{message.source_agent} ← {message.target_agent}] Response received")
            return response
        except Exception as e:
            message.status = "failed"
            message.response = {"error": str(e)}
            logger.error(f"A2A handler error: {str(e)}", exc_info=True)
            raise


class BaseAgent(ABC):
    """
    Abstract base class for KrishiSetu agents.
    
    Provides common functionality for all agents including memory management,
    configuration, context drop strategy, and Agent-to-Agent communication.
    """

    def __init__(self, config: AgentConfig, a2a_bus: Optional[A2ACommunicationBus] = None) -> None:
        """
        Initialize the base agent.
        
        Args:
            config: Agent configuration
            a2a_bus: Optional A2A communication bus for inter-agent communication
        """
        self.config = config
        self.memory = AgentMemory(isolation_strategy=config.memory_isolation)
        self.logger = logging.getLogger(f"{__name__}.{config.name}")
        self.a2a_bus = a2a_bus
        self.message_counter = 0
        
        self.logger.info(
            f"Initialized {config.name} with model={config.model}, "
            f"temperature={config.temperature}, "
            f"memory_isolation={config.memory_isolation.value}"
        )
    
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process input and return agent response.
        
        Args:
            input_data: Input data for processing
            
        Returns:
            Agent response dictionary
        """
        pass
    
    async def send_a2a_message(
        self,
        target_agent: str,
        message_type: str,
        payload: Dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a message to another agent via A2A communication bus.
        
        Args:
            target_agent: Name of the target agent
            message_type: Type of message (e.g., "route_request", "quality_check")
            payload: Message payload with request data
            correlation_id: Optional correlation ID for tracking
            
        Returns:
            Response from target agent
        """
        if not self.a2a_bus:
            raise RuntimeError(f"Agent {self.config.name} not connected to A2A bus")
        
        self.message_counter += 1
        message_id = f"{self.config.name}-msg-{self.message_counter}"
        
        message = A2AMessage(
            source_agent=self.config.name,
            target_agent=target_agent,
            message_id=message_id,
            message_type=message_type,
            payload=payload,
            correlation_id=correlation_id or message_id,
        )
        
        # Send via bus and wait for response
        response = await self.a2a_bus.send_message(message)
        return response
    
    def add_to_memory(
        self, role: str, content: str, include_in_context: bool = True
    ) -> None:
        """
        Add message to agent memory (Context Drop aware).
        
        Args:
            role: Message role
            content: Message content
            include_in_context: Include in next agent call (for TTFT optimization)
        """
        self.memory.add_message(role, content, include_in_context)
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for the agent.
        
        Returns:
            System prompt string
        """
        raise NotImplementedError("Subclasses must implement get_system_prompt()")
    
    def clear_memory(self) -> None:
        """Clear agent memory."""
        self.memory.clear()


@dataclass
class TaskDecomposition:
    """Represents a decomposed task with subtasks."""

    main_task: str
    subtasks: List[Dict[str, Any]]
    priority_order: List[int]
    estimated_duration_minutes: Optional[int] = None
    dependencies: Dict[int, List[int]] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "main_task": self.main_task,
            "subtasks": self.subtasks,
            "priority_order": self.priority_order,
            "estimated_duration_minutes": self.estimated_duration_minutes,
            "dependencies": self.dependencies,
        }
