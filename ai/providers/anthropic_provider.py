"""Anthropic provider for Claude Vision using direct REST API calls."""

import json
import urllib.request
import urllib.error
from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, APIKeyMissingError, APIRequestFailedError
from ...constants import ProviderType


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude Vision provider using direct REST API calls."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Anthropic."""
        return "claude-3-5-sonnet-latest"
    
    def __init__(self, config: dict):
        """
        Initialize the Anthropic provider.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
    
    def analyze_images(self, images: Dict[str, bytes], object_metadata: Optional[Dict[str, any]] = None) -> AIResponse:
        """
        Send images to Anthropic Claude for analysis.
        
        Args:
            images: Dictionary mapping angle name to PNG bytes
            object_metadata: Optional metadata about the active object
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            APIKeyMissingError: If API key is not configured
            APIRequestFailedError: If API request fails
        """
        if not self.is_configured():
            raise APIKeyMissingError("Anthropic API key is not configured")
        
        if not images:
            raise AIProviderError("No images provided for analysis")
        
        # Build the prompt
        if len(images) > 1:
            prompt = self._build_multi_angle_prompt(self.naming_style, object_metadata=object_metadata)
        else:
            prompt = self._build_prompt(self.naming_style, object_metadata=object_metadata)
        
        # Build the content list.
        # Anthropic content list can mix images and text.
        content_parts = []
        
        for angle, image_data in images.items():
            image_base64 = self._encode_image_base64(image_data)
            content_parts.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": image_base64
                }
            })
            
        content_parts.append({
            "type": "text",
            "text": prompt
        })
        
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        data = {
            "model": self.model,
            "max_tokens": 1024,
            "messages": [
                {
                    "role": "user",
                    "content": content_parts
                }
            ]
        }
        
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
                suggested_name = result["content"][0]["text"].strip()
                suggested_name = self._clean_response(suggested_name)
                
                if not suggested_name:
                    raise APIRequestFailedError("Anthropic returned empty response")
                
                return AIResponse(
                    suggested_name=suggested_name,
                    raw_response=result,
                    angles_used=list(images.keys())
                )
                
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                err_msg = err_data.get("error", {}).get("message", str(e))
            except:
                err_msg = str(e)
            raise APIRequestFailedError(f"Anthropic API error ({e.code}): {err_msg}")
        except urllib.error.URLError as e:
            raise APIRequestFailedError(f"Failed to connect to Anthropic: {e.reason}")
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
        Analyze multiple objects at once and return batch naming suggestions.
        
        Args:
            objects_data: List of object data dictionaries
        """
        if not self.is_configured():
            raise APIKeyMissingError("Anthropic API key is not configured")
        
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
        
        # Build content parts interweaving labels and images
        content_parts = []
        
        for obj_data in objects_data:
            idx = obj_data.get('index', 0)
            content_parts.append({"type": "text", "text": f"\nImages for Object {idx}:"})
            
            image = obj_data.get('image')
            if isinstance(image, dict):
                # Multi-angle dict
                for angle, img_bytes in image.items():
                    image_base64 = self._encode_image_base64(img_bytes)
                    content_parts.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": image_base64
                        }
                    })
            elif image:
                # Single image bytes
                image_base64 = self._encode_image_base64(image)
                content_parts.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": image_base64
                    }
                })
        
        # Add the final instruction prompt
        content_parts.append({
            "type": "text",
            "text": prompt
        })
        
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        data = {
            "model": self.model,
            "max_tokens": 2048,
            "messages": [
                {
                    "role": "user",
                    "content": content_parts
                }
            ]
        }
        
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers=headers,
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=self.timeout * 2) as response:
                result = json.loads(response.read().decode("utf-8"))
                raw_response = result["content"][0]["text"].strip()
                suggested_names = self._parse_batch_response(raw_response)
                
                if not suggested_names:
                    raise APIRequestFailedError("Anthropic returned empty response for batch")
                
                return AIBatchResponse(
                    suggested_names=suggested_names,
                    raw_response=result
                )
                
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                err_msg = err_data.get("error", {}).get("message", str(e))
            except:
                err_msg = str(e)
            raise APIRequestFailedError(f"Anthropic API error ({e.code}): {err_msg}")
        except urllib.error.URLError as e:
            raise APIRequestFailedError(f"Failed to connect to Anthropic: {e.reason}")
        except Exception as e:
            if isinstance(e, (APIKeyMissingError, APIRequestFailedError, AIProviderError)):
                raise
            raise APIRequestFailedError(f"Unexpected Anthropic error: {str(e)}")
