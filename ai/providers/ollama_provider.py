"""Ollama provider for local AI vision models like LLaVA."""

from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, OllamaNotRunningError
from ...constants import ProviderType, DEFAULT_OLLAMA_URL


class OllamaProvider(BaseAIProvider):
    """Local AI provider using Ollama with vision models like LLaVA."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Ollama."""
        return "llava:13b"
    
    def __init__(self, config: dict):
        """
        Initialize the Ollama provider.
        
        Args:
            config: Configuration dictionary containing:
                - base_url: Ollama server URL (default: http://localhost:11434)
                - model: Vision model to use (default: llava:13b)
                - naming_style: Naming style enum value
                - timeout: Request timeout in seconds
        """
        super().__init__(config)
        self.base_url = config.get('base_url', DEFAULT_OLLAMA_URL)
        self.model = config.get('model', self.default_model)
    
    def analyze_image(self, image_data: bytes) -> AIResponse:
        """
        Send image to local Ollama instance for analysis.
        
        Args:
            image_data: Raw image bytes (PNG format)
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            OllamaNotRunningError: If Ollama is not running or not accessible
            AIProviderError: If request fails
        """
        import requests
        
        if not self.is_configured():
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        
        # Encode image to base64
        image_base64 = self._encode_image_base64(image_data)
        
        # Build the prompt
        prompt = self._build_prompt(self.naming_style)
        
        # Call Ollama API
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [image_base64],
                    "stream": False
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            suggested_name = result.get('response', '').strip()
            
            # Clean up the response
            suggested_name = self._clean_response(suggested_name)
            
            if not suggested_name:
                raise AIProviderError("Ollama returned empty response")
            
            return AIResponse(
                suggested_name=suggested_name,
                raw_response=result
            )
            
        except requests.exceptions.ConnectionError:
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        except requests.exceptions.Timeout:
            raise AIProviderError(
                f"Ollama request timed out after {self.timeout} seconds"
            )
        except requests.exceptions.RequestException as e:
            raise AIProviderError(f"Ollama request failed: {str(e)}")
        except Exception as e:
            if isinstance(e, (OllamaNotRunningError, AIProviderError)):
                raise
            raise AIProviderError(f"Unexpected Ollama error: {str(e)}")
    
    def analyze_images(self, images: Dict[str, bytes]) -> AIResponse:
        """
        Send multiple images to local Ollama instance for analysis.
        
        For Ollama, we send images sequentially in a single prompt since
        the API has limited multi-image support.
        
        Args:
            images: Dictionary mapping angle name to PNG bytes
                   {"front": b"...", "left": b"...", ...}
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            OllamaNotRunningError: If Ollama is not running
            AIProviderError: If request fails
        """
        import requests
        
        if not self.is_configured():
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        
        # For Ollama, we'll process images by creating a combined prompt
        # that describes all the angles
        angles_list = list(images.keys())
        angle_descriptions = ", ".join(angles_list[:-1]) + " and " + angles_list[-1] if len(angles_list) > 1 else angles_list[0]
        
        # Build multi-angle prompt
        base_prompt = self._build_prompt(self.naming_style)
        prompt = (
            f"{base_prompt}\n\n"
            f"This object has been captured from multiple angles: {angle_descriptions}. "
            "Analyze all views carefully and provide the best possible name for this object."
        )
        
        # Encode all images to base64
        image_base64_list = [
            self._encode_image_base64(img_data) 
            for img_data in images.values()
        ]
        
        # Call Ollama API - use first image primarily, with context of others
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": image_base64_list,  # Send all images
                    "stream": False
                },
                timeout=self.timeout * len(images)  # Scale timeout for multiple images
            )
            response.raise_for_status()
            
            result = response.json()
            suggested_name = result.get('response', '').strip()
            
            # Clean up the response
            suggested_name = self._clean_response(suggested_name)
            
            if not suggested_name:
                raise AIProviderError("Ollama returned empty response")
            
            return AIResponse(
                suggested_name=suggested_name,
                raw_response=result,
                angles_used=angles_list
            )
            
        except requests.exceptions.ConnectionError:
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        except requests.exceptions.Timeout:
            raise AIProviderError(
                f"Ollama request timed out after {self.timeout * len(images)} seconds"
            )
        except requests.exceptions.RequestException as e:
            raise AIProviderError(f"Ollama request failed: {str(e)}")
        except Exception as e:
            if isinstance(e, (OllamaNotRunningError, AIProviderError)):
                raise
            raise AIProviderError(f"Unexpected Ollama error: {str(e)}")
    
    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Analyze multiple objects at once and return batch naming suggestions.
        
        For batch processing, we send all object images together with a prompt
        asking for consistent, related names.
        
        Args:
            objects_data: List of dictionaries, each containing:
                - 'image': bytes or Dict[str, bytes] (single image or multi-angle)
                - 'current_name': str (current object name)
                - 'index': int (object order number)
                
        Returns:
            AIBatchResponse with list of suggested names
            
        Raises:
            OllamaNotRunningError: If Ollama is not running
            AIProviderError: If request fails
        """
        import requests
        
        if not self.is_configured():
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        
        if not objects_data:
            raise AIProviderError("No objects provided for batch analysis")
        
        # Build object info list for prompt
        objects_info = []
        for obj_data in objects_data:
            objects_info.append({
                'index': obj_data.get('index', 0),
                'current_name': obj_data.get('current_name', '')
            })
        
        # Build the batch prompt
        prompt = self._build_batch_prompt(objects_info, self.naming_style)
        
        # Collect all images from all objects
        all_images = []
        for obj_data in objects_data:
            image = obj_data.get('image')
            if isinstance(image, dict):
                # Multi-angle images
                all_images.extend(image.values())
            elif image:
                # Single image
                all_images.append(image)
        
        if not all_images:
            raise AIProviderError("No images provided for batch analysis")
        
        # Encode all images to base64
        image_base64_list = [
            self._encode_image_base64(img_data) 
            for img_data in all_images
        ]
        
        # Call Ollama API
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": image_base64_list,
                    "stream": False
                },
                timeout=self.timeout * 2  # Batch needs more time
            )
            response.raise_for_status()
            
            result = response.json()
            raw_response = result.get('response', '').strip()
            
            # Parse the response to extract names
            suggested_names = self._parse_batch_response(raw_response)
            
            if not suggested_names:
                raise AIProviderError("Ollama returned empty response for batch")
            
            return AIBatchResponse(
                suggested_names=suggested_names,
                raw_response=result
            )
            
        except requests.exceptions.ConnectionError:
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        except requests.exceptions.Timeout:
            raise AIProviderError(
                f"Ollama batch request timed out after {self.timeout * 2} seconds"
            )
        except requests.exceptions.RequestException as e:
            raise AIProviderError(f"Ollama batch request failed: {str(e)}")
        except Exception as e:
            if isinstance(e, (OllamaNotRunningError, AIProviderError)):
                raise
            raise AIProviderError(f"Unexpected Ollama batch error: {str(e)}")
    
    def is_configured(self) -> bool:
        """Check if Ollama is running and accessible."""
        return self.check_ollama_running()
    
    def check_ollama_running(self) -> bool:
        """
        Check if Ollama server is running.
        
        Returns:
            True if Ollama is accessible, False otherwise
        """
        import requests
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except:
            return False
    
    def get_available_models(self) -> list:
        """
        Get list of available vision models in Ollama.
        
        Returns:
            List of model names that support vision
        """
        import requests
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            if response.status_code == 200:
                models = response.json().get('models', [])
                # Filter for vision-capable models
                vision_keywords = ['llava', 'bakllava', 'moondream', 'cogvlm', 'vision']
                return [
                    m['name'] for m in models 
                    if any(vk in m['name'].lower() for vk in vision_keywords)
                ]
        except:
            pass
        return []
    
    def get_name(self) -> str:
        """Return human-readable provider name."""
        return "Ollama (Local)"
