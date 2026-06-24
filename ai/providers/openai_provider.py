"""OpenAI provider for GPT-4o Vision."""

from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, APIKeyMissingError, APIRequestFailedError
from ...constants import ProviderType


class OpenAIProvider(BaseAIProvider):
    """OpenAI GPT-4o Vision provider."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for OpenAI."""
        return "gpt-4o"
    
    def __init__(self, config: dict):
        """
        Initialize the OpenAI provider.
        
        Args:
            config: Configuration dictionary containing:
                - api_key: OpenAI API key (required)
                - model: Model to use (default: gpt-4o)
                - naming_style: Naming style enum value
                - timeout: Request timeout in seconds
        """
        super().__init__(config)
    
    def analyze_image(self, image_data: bytes) -> AIResponse:
        """
        Send image to OpenAI GPT-4o for analysis.
        
        Args:
            image_data: Raw image bytes (PNG format)
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            APIKeyMissingError: If API key is not configured
            APIRequestFailedError: If API request fails
        """
        if not self.is_configured():
            raise APIKeyMissingError("OpenAI API key is not configured")
        
        try:
            import openai
        except ImportError:
            raise AIProviderError(
                "OpenAI package not installed. "
                "Install it with: pip install openai"
            )
        
        # Encode image to base64
        image_base64 = self._encode_image_base64(image_data)
        
        # Build the prompt
        prompt = self._build_prompt(self.naming_style)
        
        try:
            client = openai.OpenAI(api_key=self.api_key)
            
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}",
                                    "detail": "low"  # Use low detail for efficiency
                                }
                            }
                        ]
                    }
                ],
                max_tokens=100,
                timeout=self.timeout
            )
            
            suggested_name = response.choices[0].message.content.strip()
            suggested_name = self._clean_response(suggested_name)
            
            if not suggested_name:
                raise APIRequestFailedError("OpenAI returned empty response")
            
            return AIResponse(
                suggested_name=suggested_name,
                raw_response=response.model_dump() if hasattr(response, 'model_dump') else None
            )
            
        except openai.APIConnectionError:
            raise APIRequestFailedError(
                "Failed to connect to OpenAI. Please check your internet connection."
            )
        except openai.RateLimitError:
            raise APIRequestFailedError(
                "OpenAI rate limit exceeded. Please wait and try again."
            )
        except openai.APIStatusError as e:
            raise APIRequestFailedError(f"OpenAI API error: {str(e)}")
        except Exception as e:
            if isinstance(e, (APIKeyMissingError, APIRequestFailedError)):
                raise
            raise APIRequestFailedError(f"Unexpected OpenAI error: {str(e)}")
    
    def is_configured(self) -> bool:
        """Check if OpenAI API key is configured."""
        return bool(self.api_key and len(self.api_key) > 10)
    
    def get_name(self) -> str:
        """Return human-readable provider name."""
        return "OpenAI GPT-4o"
    
    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Batch analysis not yet implemented for OpenAI.
        
        Args:
            objects_data: List of object data dictionaries
            
        Raises:
            NotImplementedError: Always, as this feature is not yet supported
        """
        raise NotImplementedError(
            "Batch analysis is not yet implemented for OpenAI provider. "
            "Use Ollama provider for batch naming."
        )
