"""Google Gemini provider for vision models."""

from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, APIKeyMissingError, APIRequestFailedError
from ...constants import ProviderType


class GeminiProvider(BaseAIProvider):
    """Google Gemini Vision provider."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Gemini."""
        return "gemini-1.5-flash"
    
    def __init__(self, config: dict):
        """
        Initialize the Gemini provider.
        
        Args:
            config: Configuration dictionary containing:
                - api_key: Google Gemini API key (required)
                - model: Model to use (default: gemini-1.5-flash)
                - naming_style: Naming style enum value
                - timeout: Request timeout in seconds
        """
        super().__init__(config)
    
    def analyze_image(self, image_data: bytes) -> AIResponse:
        """
        Send image to Google Gemini for analysis.
        
        Args:
            image_data: Raw image bytes (PNG format)
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            APIKeyMissingError: If API key is not configured
            APIRequestFailedError: If API request fails
        """
        if not self.is_configured():
            raise APIKeyMissingError("Google Gemini API key is not configured")
        
        try:
            import google.generativeai as genai # type: ignore
        except ImportError:
            raise AIProviderError(
                "Google Generative AI package not installed. "
                "Install it with: pip install google-generativeai"
            )
        
        # Encode image to base64
        image_base64 = self._encode_image_base64(image_data)
        
        # Build the prompt
        prompt = self._build_prompt(self.naming_style)
        
        try:
            # Configure the API
            genai.configure(api_key=self.api_key)
            
            # Create the model
            model = genai.GenerativeModel(self.model)
            
            # Create the content parts
            import base64
            image_part = {
                "mime_type": "image/png",
                "data": base64.b64decode(image_base64)
            }
            
            # Generate content
            response = model.generate_content(
                [prompt, image_part],
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=100,
                )
            )
            
            suggested_name = response.text.strip()
            suggested_name = self._clean_response(suggested_name)
            
            if not suggested_name:
                raise APIRequestFailedError("Gemini returned empty response")
            
            return AIResponse(
                suggested_name=suggested_name,
                raw_response={"text": response.text} if hasattr(response, 'text') else None
            )
            
        except Exception as e:
            error_str = str(e).lower()
            
            if "api_key" in error_str or "invalid" in error_str:
                raise APIKeyMissingError(f"Invalid Gemini API key: {str(e)}")
            elif "quota" in error_str or "rate" in error_str:
                raise APIRequestFailedError(
                    "Gemini rate limit exceeded. Please wait and try again."
                )
            elif "connection" in error_str or "network" in error_str:
                raise APIRequestFailedError(
                    "Failed to connect to Gemini. Please check your internet connection."
                )
            
            if isinstance(e, (APIKeyMissingError, APIRequestFailedError)):
                raise
            raise APIRequestFailedError(f"Unexpected Gemini error: {str(e)}")
    
    def is_configured(self) -> bool:
        """Check if Gemini API key is configured."""
        return bool(self.api_key and len(self.api_key) > 10)
    
    def get_name(self) -> str:
        """Return human-readable provider name."""
        return "Google Gemini"
    
    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Batch analysis not yet implemented for Gemini.
        
        Args:
            objects_data: List of object data dictionaries
            
        Raises:
            NotImplementedError: Always, as this feature is not yet supported
        """
        raise NotImplementedError(
            "Batch analysis is not yet implemented for Gemini provider. "
            "Use Ollama provider for batch naming."
        )
