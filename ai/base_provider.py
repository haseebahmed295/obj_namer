"""Abstract base class for AI vision providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, List
import base64

from ..constants import NamingStyle, NAMING_STYLE_PROMPTS


@dataclass
class AIResponse:
    """Standardized response from AI providers."""
    suggested_name: str
    confidence: Optional[float] = None
    description: Optional[str] = None
    raw_response: Optional[dict] = None
    angles_used: Optional[List[str]] = None  # Track which angles were sent


@dataclass
class AIBatchResponse:
    """Response for batch naming operations containing multiple names."""
    suggested_names: List[str]  # List of suggested names (one per object)
    raw_response: Optional[dict] = None
    descriptions: Optional[List[str]] = None  # Optional descriptions for each object


class BaseAIProvider(ABC):
    """Abstract base class for AI vision providers."""
    
    # Fixed output instruction - users cannot modify this
    OUTPUT_INSTRUCTION = "Return ONLY the name, nothing else."
    
    def __init__(self, config: dict):
        """
        Initialize the AI provider.
        
        Args:
            config: Configuration dictionary containing:
                - api_key: API key for the provider (if required)
                - model: Model to use
                - naming_style: Naming style enum value
                - timeout: Request timeout in seconds
                - use_custom_prompt: Whether to use custom prompt
                - custom_prompt: Custom prompt template
                - use_object_hint: Whether to use object hint
                - object_hint: Hint about the object
        """
        self.api_key = config.get('api_key', '')
        self.model = config.get('model', self.default_model)
        self.naming_style = config.get('naming_style', NamingStyle.DESCRIPTIVE.value)
        self.timeout = config.get('timeout', 30)
        self.use_custom_prompt = config.get('use_custom_prompt', False)
        self.custom_prompt = config.get('custom_prompt', '')
        self.use_object_hint = config.get('use_object_hint', False)
        self.object_hint = config.get('object_hint', '')
    
    @property
    @abstractmethod
    def default_model(self) -> str:
        """Return the default model for this provider."""
        pass
    
    @abstractmethod
    def analyze_images(self, images: Dict[str, bytes]) -> AIResponse:
        """
        Send multiple images to AI for analysis.
        
        Args:
            images: Dictionary mapping angle name to PNG bytes
                   {"front": b"...", "left": b"...", ...}
            
        Returns:
            AIResponse with suggested name
            
        Raises:
            AIProviderError: If API call fails
        """
        pass
    
    @abstractmethod
    def analyze_batch(
        self, 
        objects_data: List[Dict[str, any]]
    ) -> AIBatchResponse:
        """
        Analyze multiple objects at once and return batch naming suggestions.
        
        Args:
            objects_data: List of dictionaries, each containing:
                - 'image': bytes or Dict[str, bytes] (single image or multi-angle images)
                - 'current_name': str (current object name)
                - 'index': int (object order number)
                
        Returns:
            AIBatchResponse with list of suggested names
            
        Raises:
            AIProviderError: If API call fails
        """
        pass
    
    def analyze_image(self, image_data: bytes) -> AIResponse:
        """
        Send single image to AI for analysis.
        
        This is a convenience method that calls analyze_images with a single image.
        Maintains backward compatibility with existing code.
        
        Args:
            image_data: Raw image bytes (PNG format)
            
        Returns:
            AIResponse with suggested name and metadata
        """
        return self.analyze_images({"default": image_data})
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider has valid configuration."""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Return human-readable provider name."""
        pass
    
    def _build_prompt(self, naming_style: str) -> str:
        """
        Build the prompt for the AI based on naming style.
        
        Args:
            naming_style: The naming style to use
            
        Returns:
            Prompt string for the AI
        """
        # Get the hint text if enabled
        hint_text = ""
        if self.use_object_hint and self.object_hint:
            hint_text = f"Context: {self.object_hint}."
        
        # If custom prompt is enabled, use template substitution
        if self.use_custom_prompt and self.custom_prompt:
            prompt = self.custom_prompt
            prompt = prompt.replace('{naming_style}', naming_style.replace('_', ' '))
            prompt = prompt.replace('{hint}', hint_text)
            # Clean up any empty placeholder
            prompt = prompt.replace('{}', '')
        else:
            # Use default prompts from constants
            try:
                style = NamingStyle(naming_style)
            except ValueError:
                style = NamingStyle.DESCRIPTIVE
            
            prompt = NAMING_STYLE_PROMPTS.get(style, NAMING_STYLE_PROMPTS[NamingStyle.DESCRIPTIVE])
            
            # Append hint if enabled
            if hint_text:
                prompt = f"{prompt} {hint_text}"
        
        # Always append the fixed output instruction
        return f"{prompt} {self.OUTPUT_INSTRUCTION}"
    
    def _build_multi_angle_prompt(self, naming_style: str) -> str:
        """
        Build the prompt for multi-angle analysis.
        
        Args:
            naming_style: The naming style to use
            
        Returns:
            Prompt string for the AI mentioning multiple views
        """
        base_prompt = self._build_prompt(naming_style)
        return (
            f"{base_prompt}\n\n"
            "This object has been captured from multiple angles "
            "(front, back, left, right, top, etc.). "
            "Use all views to make your best determination."
        )
    
    def _build_batch_prompt(
        self, 
        objects_info: List[Dict[str, any]], 
        naming_style: str
    ) -> str:
        """
        Build the prompt for batch naming analysis.
        
        Args:
            objects_info: List of object info dicts with 'index', 'current_name'
            naming_style: The naming style to use
            
        Returns:
            Prompt string for batch analysis
        """
        # Build object descriptions
        obj_list_lines = []
        for obj_info in objects_info:
            index = obj_info.get('index', 0)
            current_name = obj_info.get('current_name', '')
            if current_name:
                obj_list_lines.append(
                    f"{index}. Object (current name: {current_name})"
                )
            else:
                obj_list_lines.append(f"{index}. Object")
        
        objects_description = "\n".join(obj_list_lines)
        
        # Get hint text if enabled
        hint_text = ""
        if self.use_object_hint and self.object_hint:
            hint_text = f"Context: {self.object_hint}."
        
        # Get base prompt
        try:
            style = NamingStyle(naming_style)
        except ValueError:
            style = NamingStyle.DESCRIPTIVE
        
        base_style_prompt = NAMING_STYLE_PROMPTS.get(style, NAMING_STYLE_PROMPTS[NamingStyle.DESCRIPTIVE])
        style_name = naming_style.replace('_', ' ')
        
        # Build the complete prompt
        prompt = f"""Here are {len(objects_info)} objects to name:
{objects_description}

Suggest {style_name} names for ALL {len(objects_info)} objects listed above.
Return as a list, one name per line in the same order as the objects.
{hint_text}

Return ONLY the names, one per line, no numbering or other text."""
        
        return prompt
    
    def _parse_batch_response(self, text: str) -> List[str]:
        """
        Parse the AI response to extract multiple names.
        
        Args:
            text: Raw response text from AI
            
        Returns:
            List of cleaned name strings
        """
        lines = text.strip().split('\n')
        names = []
        
        for line in lines:
            # Clean each line
            line = line.strip()
            # Remove leading numbers and bullets like "1. ", "- ", "* "
            line = line.lstrip('0123456789.-* ')
            line = line.strip()
            # Remove quotes
            line = line.strip('"\'')
            
            if line:
                names.append(line)
        
        return names
    
    def _encode_image_base64(self, image_data: bytes) -> str:
        """
        Encode image data to base64 string.
        
        Args:
            image_data: Raw image bytes
            
        Returns:
            Base64 encoded string
        """
        return base64.b64encode(image_data).decode('utf-8')
    
    def _clean_response(self, text: str) -> str:
        """
        Clean up the AI response to extract just the name.
        
        Args:
            text: Raw response text from AI
            
        Returns:
            Cleaned name string
        """
        # Remove quotes, extra whitespace, newlines
        text = text.strip().strip('"\'')
        # Take only the first line if multiple lines
        text = text.split('\n')[0].strip()
        # Remove any explanatory text after the name
        if ':' in text and not text.startswith(('OBJ_', 'MESH_', 'PROP_')):
            text = text.split(':')[0].strip()
        # Remove common prefixes AI might add
        prefixes_to_remove = [
            "Suggested name: ",
            "Name: ",
            "Object name: ",
            "The object is a ",
            "This is a ",
        ]
        for prefix in prefixes_to_remove:
            if text.lower().startswith(prefix.lower()):
                text = text[len(prefix):]
        return text
