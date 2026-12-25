"""
MCP client port (interface)
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class MCPClientPort(ABC):
    """Interface for MCP client"""
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if MCP server is configured"""
        pass
    
    @abstractmethod
    def start_server(self) -> bool:
        """Start the MCP server"""
        pass
    
    @abstractmethod
    def stop_server(self) -> None:
        """Stop the MCP server"""
        pass
    
    @abstractmethod
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict]:
        """Call a tool on the MCP server"""
        pass
    
    @abstractmethod
    def list_tools(self) -> list:
        """List available tools from MCP server"""
        pass

