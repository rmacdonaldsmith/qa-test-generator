"""LLM backend abstraction for requirements extraction.

Provides a clean interface for LLM calls that can be mocked for testing
and swapped for different implementations (MLX, OpenAI, etc.).
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class LLMBackend(ABC):
    """Abstract base class for LLM backends."""
    
    @abstractmethod
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Generate a structured response from the LLM.
        
        Args:
            prompt: The prompt to send to the LLM
            schema: JSON schema for the expected response structure
            
        Returns:
            Dictionary matching the provided schema
            
        Raises:
            LLMError: If the LLM call fails or response is invalid
        """
        pass


class LLMError(Exception):
    """Exception raised when LLM operations fail."""
    pass