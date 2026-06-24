"""Anthropic provider for Claude Vision."""

from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, APIKeyMissingError, APIRequestFailedError
from ...constants import ProviderType


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude Vision provider."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Anthropic."""
        return "claude-3-5-sonnet-latest"
    
    def __init__(self, config: dict):
        """
        Initialize the Anthropic provider.
        
        Args:
            config: Configuration dictionary containing:
                - api_key: Anthropic API key (required)
                - model: Model to use (default: claude-3-5-sonnet-latest)
                - naming_style: Naming style enum value
                - timeout: Request timeout in seconds
        """
        super().__init__(config)
    
    def analyze_image(self, image_data: bytes) -> AIResponse:
        """
        Send image to Anthropic Claude for analysis.
        
        Args:
            image_data: Raw image bytes (PNG format)
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            APIKeyMissingError: If API key is not configured
            APIRequestFailedError: If API request fails
        """
        if not self.is_configured():
            raise APIKeyMissingError("Anthropic API key is not configured")
        
        try:
            import anthropic
        except ImportError:
            raise AIProviderError(
                "Anthropic package not installed. "
                "Install it with: pip install anthropic"
            )
        
        # Encode image to base64
        image_base64 = self._encode_image_base64(image_data)
        
        # Build the prompt
        prompt = self._build_prompt(self.naming_style)
        
        try:
            client = anthropic.Anthropic(api_key=self.api_key)
            
            message = client.messages.create(
                model=self.model,
                max_tokens=100,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": image_base64,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                timeout=self.timeout
            )
            
            suggested_name = message.content[0].text.strip()
            suggested_name = self._clean_response(suggested_name)
            
            if not suggested_name:
                raise APIRequestFailedError("Anthropic returned empty response")
            
            return AIResponse(
                suggested_name=suggested_name,
                raw_response=message.model_dump() if hasattr(message, 'model_dump') else None
            )
            
        except anthropic.APIConnectionError:
            raise APIRequestFailedError(
                "Failed to connect to Anthropic. Please check your internet connection."
            )
        except anthropic.RateLimitError:
            raise APIRequestFailedError(
                "Anthropic rate limit exceeded. Please wait and try again."
            )
        except anthropic.APIStatusError as e:
            raise APIRequestFailedError(f"Anthropic API error: {str(e)}")
        except Exception as e:
            if isinstance(e, (APIKeyMissingError, APIRequestFailedError)):
                raise
            raise APIRequestFailedError(f"Unexpected Anthropic error: {str(e)}")
    
    def is_configured(self) -> bool:
        """Check if Anthropic API key is configured."""
        return bool(self.api_key and len(self.api_key) > 10)
    
    def get_name(self) -> str:
        """Return human-readable provider name."""
        return "Anthropic Claude"
    
    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Batch analysis not yet implemented for Anthropic.
        
        Args:
            objects_data: List of object data dictionaries
            
        Raises:
            NotImplementedError: Always, as this feature is not yet supported
        """
        raise NotImplementedError(
            "Batch analysis is not yet implemented for Anthropic provider. "
            "Use Ollama provider for batch naming."
        )
