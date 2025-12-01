"""Utility functions for handling messages in LangGraph."""
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_message_content(message: Any) -> str:
    """
    Extract content from a message, handling both dict and HumanMessage objects.
    
    Args:
        message: Message object (dict or HumanMessage)
    
    Returns:
        Message content as string
    """
    try:
        # Check if it's a dictionary first
        if isinstance(message, dict):
            content = message.get("content", "")
            return content if content else ""
        
        # Check if it's a LangChain message object (HumanMessage, AIMessage, etc.)
        # These objects have a .content attribute
        if hasattr(message, "content"):
            try:
                # Access content attribute directly
                content = getattr(message, "content", None)
                if content is None:
                    return ""
                
                if isinstance(content, str):
                    return content
                elif isinstance(content, list):
                    # Handle list of content parts (e.g., multimodal content)
                    parts = [str(part) for part in content if part]
                    return " ".join(parts) if parts else ""
                else:
                    return str(content) if content else ""
            except (AttributeError, TypeError) as e:
                logger.debug(f"Error accessing message.content: {e}")
        
        # Try to access via __dict__ as fallback
        if hasattr(message, "__dict__"):
            try:
                msg_dict = message.__dict__
                if "content" in msg_dict:
                    content = msg_dict["content"]
                    return str(content) if content else ""
            except (AttributeError, KeyError, TypeError):
                pass
        
        # Try getattr as another fallback
        try:
            content = getattr(message, "content", None)
            if content:
                return str(content) if isinstance(content, str) else str(content)
        except Exception:
            pass
        
        # Final fallback: convert to string
        return str(message) if message else ""
    except Exception as e:
        logger.warning(f"Error in get_message_content: {e}, message type: {type(message)}")
        # Ultimate fallback
        try:
            return str(message) if message else ""
        except Exception:
            return ""


def get_message_role(message: Any) -> str:
    """
    Extract role from a message.
    
    Args:
        message: Message object (dict or HumanMessage)
    
    Returns:
        Message role as string
    """
    if isinstance(message, dict):
        return message.get("role", "user")
    elif hasattr(message, "type"):
        # LangChain message object
        msg_type = message.type
        if msg_type == "human":
            return "user"
        elif msg_type == "ai":
            return "assistant"
        else:
            return msg_type
    else:
        return "user"


def messages_to_dict_list(messages: list) -> list[dict]:
    """
    Convert list of messages (dicts or objects) to list of dicts.
    
    Args:
        messages: List of message objects
    
    Returns:
        List of message dictionaries
    """
    result = []
    for msg in messages:
        result.append({
            "role": get_message_role(msg),
            "content": get_message_content(msg),
        })
    return result

