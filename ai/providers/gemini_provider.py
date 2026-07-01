"""Google Gemini provider for vision models using direct REST API calls."""

import json
import urllib.request
import urllib.error
from typing import Optional, Dict, List

from ..base_provider import BaseAIProvider, AIResponse, AIBatchResponse
from ...exceptions import AIProviderError, APIKeyMissingError, APIRequestFailedError
from ...constants import ProviderType


class GeminiProvider(BaseAIProvider):
    """Google Gemini Vision provider using direct REST API calls."""
    
    @property
    def default_model(self) -> str:
        """Return the default model for Gemini."""
        return "gemini-1.5-flash"
    
    def __init__(self, config: dict):
        """
        Initialize the Gemini provider.
        
        Args:
            config: Configuration dictionary
        """
        super().__init__(config)
    
    def analyze_images(self, images: Dict[str, bytes], object_metadata: Optional[Dict[str, any]] = None) -> AIResponse:
        """
        Send images to Google Gemini for analysis.
        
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
            raise APIKeyMissingError("Google Gemini API key is not configured")
        
        if not images:
            raise AIProviderError("No images provided for analysis")
        
        # Build the prompt
        if len(images) > 1:
            prompt = self._build_multi_angle_prompt(self.naming_style, object_metadata=object_metadata)
        else:
            prompt = self._build_prompt(self.naming_style, object_metadata=object_metadata)
        
        # Build parts list
        parts = [{"text": prompt}]
        
        for angle, image_data in images.items():
            image_base64 = self._encode_image_base64(image_data)
            parts.append({
                "inlineData": {
                    "mimeType": "image/png",
                    "data": image_base64
                }
            })
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        headers = {
            "Content-Type": "application/json"
        }
        data = {
            "contents": [
                {
                    "parts": parts
                }
            ],
            "generationConfig": {
                "maxOutputTokens": 1024
            }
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
                
                # Extract text response from Gemini structure
                try:
                    text_response = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                except (KeyError, IndexError):
                    raise APIRequestFailedError("Unexpected Gemini response structure")
                    
                suggested_name = self._clean_response(text_response)
                
                if not suggested_name:
                    raise APIRequestFailedError("Gemini returned empty response")
                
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
            raise APIRequestFailedError(f"Gemini API error ({e.code}): {err_msg}")
        except urllib.error.URLError as e:
            raise APIRequestFailedError(f"Failed to connect to Gemini: {e.reason}")
        except Exception as e:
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
        Analyze multiple objects at once and return batch naming suggestions.
        
        Args:
            objects_data: List of object data dictionaries
        """
        if not self.is_configured():
            raise APIKeyMissingError("Google Gemini API key is not configured")
        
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
        
        # Build parts list interweaving labels and images
        parts = [{"text": prompt}]
        
        for obj_data in objects_data:
            idx = obj_data.get('index', 0)
            parts.append({"text": f"\nImages for Object {idx}:"})
            
            image = obj_data.get('image')
            if isinstance(image, dict):
                # Multi-angle dict
                for angle, img_bytes in image.items():
                    image_base64 = self._encode_image_base64(img_bytes)
                    parts.append({
                        "inlineData": {
                            "mimeType": "image/png",
                            "data": image_base64
                        }
                    })
            elif image:
                # Single image bytes
                image_base64 = self._encode_image_base64(image)
                parts.append({
                    "inlineData": {
                        "mimeType": "image/png",
                        "data": image_base64
                    }
                })
                
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        headers = {
            "Content-Type": "application/json"
        }
        data = {
            "contents": [
                {
                    "parts": parts
                }
            ],
            "generationConfig": {
                "maxOutputTokens": 2048
            }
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
                
                # Extract text response from Gemini structure
                try:
                    text_response = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                except (KeyError, IndexError):
                    raise APIRequestFailedError("Unexpected Gemini response structure")
                    
                suggested_names = self._parse_batch_response(text_response)
                
                if not suggested_names:
                    raise APIRequestFailedError("Gemini returned empty response for batch")
                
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
            raise APIRequestFailedError(f"Gemini API error ({e.code}): {err_msg}")
        except urllib.error.URLError as e:
            raise APIRequestFailedError(f"Failed to connect to Gemini: {e.reason}")
        except Exception as e:
            if isinstance(e, (APIKeyMissingError, APIRequestFailedError, AIProviderError)):
                raise
            raise APIRequestFailedError(f"Unexpected Gemini error: {str(e)}")
