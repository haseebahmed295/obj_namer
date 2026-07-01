"""Ollama provider for local AI vision models like LLaVA using direct urllib.request."""

import json
import urllib.request
import urllib.error
from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, OllamaNotRunningError
from ...constants import ProviderType, DEFAULT_OLLAMA_URL


class OllamaProvider(BaseAIProvider):
    """Local AI provider using Ollama with vision models like LLaVA using direct urllib.request."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Ollama."""
        return "llava:13b"
    
    def __init__(self, config: dict):
        """
        Initialize the Ollama provider.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
        self.base_url = config.get('base_url', DEFAULT_OLLAMA_URL)
        self.model = config.get('model', self.default_model)
        
    def _make_request(self, url: str, method: str = "GET", payload: Optional[dict] = None, timeout: Optional[float] = None) -> dict:
        """Helper to make direct HTTP requests to Ollama."""
        if timeout is None:
            timeout = self.timeout
            
        headers = {"Content-Type": "application/json"}
        data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
        
        try:
            req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            # Check if it was a connection error or a timeout
            err_reason = str(e.reason).lower()
            if "timed out" in err_reason or "timeout" in err_reason:
                raise AIProviderError(f"Ollama request timed out after {timeout} seconds")
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
        except Exception as e:
            if isinstance(e, (OllamaNotRunningError, AIProviderError)):
                raise
            raise AIProviderError(f"Ollama request failed: {str(e)}")

    def analyze_images(self, images: Dict[str, bytes], object_metadata: Optional[Dict[str, any]] = None) -> AIResponse:
        """
        Send multiple images to local Ollama instance for analysis.
        
        Args:
            images: Dictionary mapping angle name to PNG bytes
            object_metadata: Optional metadata about the active object
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            OllamaNotRunningError: If Ollama is not running
            AIProviderError: If request fails
        """
        if not self.is_configured():
            raise OllamaNotRunningError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running: 'ollama serve'"
            )
            
        if not images:
            raise AIProviderError("No images provided for analysis")
            
        # Build prompt
        angles_list = list(images.keys())
        if len(images) > 1:
            angle_descriptions = ", ".join(angles_list[:-1]) + " and " + angles_list[-1]
            base_prompt = self._build_prompt(self.naming_style, object_metadata=object_metadata)
            prompt = (
                f"{base_prompt}\n\n"
                f"This object has been captured from multiple angles: {angle_descriptions}. "
                "Analyze all views carefully and provide the best possible name for this object."
            )
        else:
            prompt = self._build_prompt(self.naming_style, object_metadata=object_metadata)
            
        # Encode all images to base64
        image_base64_list = [
            self._encode_image_base64(img_data) 
            for img_data in images.values()
        ]
        
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": image_base64_list,
            "stream": False
        }
        
        # Scale timeout for multiple images
        scaled_timeout = self.timeout * len(images)
        result = self._make_request(url, "POST", payload, scaled_timeout)
        
        suggested_name = result.get('response', '').strip()
        suggested_name = self._clean_response(suggested_name)
        
        if not suggested_name:
            raise AIProviderError("Ollama returned empty response")
            
        return AIResponse(
            suggested_name=suggested_name,
            raw_response=result,
            angles_used=angles_list
        )



    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Analyze multiple objects at once and return batch naming suggestions.
        
        Args:
            objects_data: List of object data dictionaries
        """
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
            obj_info = {
                'index': obj_data.get('index', 0),
                'current_name': obj_data.get('current_name', '')
            }
            if 'dimensions' in obj_data:
                obj_info['dimensions'] = obj_data['dimensions']
            if 'collections' in obj_data:
                obj_info['collections'] = obj_data['collections']
            if 'materials' in obj_data:
                obj_info['materials'] = obj_data['materials']
            objects_info.append(obj_info)
            
        prompt = self._build_batch_prompt(objects_info, self.naming_style)
        
        # Collect all images
        all_images = []
        for obj_data in objects_data:
            image = obj_data.get('image')
            if isinstance(image, dict):
                all_images.extend(image.values())
            elif image:
                all_images.append(image)
                
        if not all_images:
            raise AIProviderError("No images provided for batch analysis")
            
        image_base64_list = [
            self._encode_image_base64(img_data) 
            for img_data in all_images
        ]
        
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": image_base64_list,
            "stream": False
        }
        
        result = self._make_request(url, "POST", payload, self.timeout * 2)
        raw_response = result.get('response', '').strip()
        
        suggested_names = self._parse_batch_response(raw_response)
        
        if not suggested_names:
            raise AIProviderError("Ollama returned empty response for batch")
            
        return AIBatchResponse(
            suggested_names=suggested_names,
            raw_response=result
        )

    def is_configured(self) -> bool:
        """Check if Ollama is running and accessible."""
        return self.check_ollama_running()

    def check_ollama_running(self) -> bool:
        """Check if Ollama server is running."""
        url = f"{self.base_url}/api/tags"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as response:
                return response.status_code == 200 or response.getcode() == 200
        except:
            return False

    def get_available_models(self) -> list:
        """Get list of available vision models in Ollama."""
        url = f"{self.base_url}/api/tags"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))
                models = data.get('models', [])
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
