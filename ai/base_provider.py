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
        self.use_custom_instructions = config.get('use_custom_instructions', False)
        self.custom_instructions = config.get('custom_instructions', '')
        
        # Object metadata configuration
        self.include_current_name = config.get('include_current_name', True)
        self.include_all_names = config.get('include_all_names', False)
        self.include_dimensions = config.get('include_dimensions', False)
        self.include_collections = config.get('include_collections', False)
        self.include_materials = config.get('include_materials', False)
        self.all_scene_names = config.get('all_scene_names', [])
    
    @property
    @abstractmethod
    def default_model(self) -> str:
        """Return the default model for this provider."""
        pass
    
    @abstractmethod
    def analyze_images(self, images: Dict[str, bytes], object_metadata: Optional[Dict[str, any]] = None) -> AIResponse:
        """
        Send multiple images to AI for analysis.
        
        Args:
            images: Dictionary mapping angle name to PNG bytes
                   {"front": b"...", "left": b"...", ...}
            object_metadata: Optional metadata about the active object
            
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
                - 'dimensions': tuple (optional)
                - 'collections': list of str (optional)
                
        Returns:
            AIBatchResponse with list of suggested names
            
        Raises:
            AIProviderError: If API call fails
        """
        pass
    
    def analyze_image(self, image_data: bytes, object_metadata: Optional[Dict[str, any]] = None) -> AIResponse:
        """
        Send single image to AI for analysis.
        
        This is a convenience method that calls analyze_images with a single image.
        Maintains backward compatibility with existing code.
        
        Args:
            image_data: Raw image bytes (PNG format)
            object_metadata: Optional metadata about the active object
            
        Returns:
            AIResponse with suggested name and metadata
        """
        return self.analyze_images({"default": image_data}, object_metadata=object_metadata)
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if provider has valid configuration."""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Return human-readable provider name."""
        pass
    
    def _build_prompt(self, naming_style: str, object_metadata: Optional[Dict[str, any]] = None) -> str:
        """
        Build the prompt for the AI based on naming style.
        
        Args:
            naming_style: The naming style to use
            object_metadata: Optional metadata about the active object
            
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
        
        # Append object metadata if available and selected
        metadata_parts = []
        if object_metadata:
            if self.include_current_name and object_metadata.get('current_name'):
                metadata_parts.append(f"Current name: '{object_metadata['current_name']}'")
            if self.include_dimensions and object_metadata.get('dimensions'):
                dims = object_metadata['dimensions']
                metadata_parts.append(f"Dimensions: Width={dims[0]:.2f}m, Depth={dims[1]:.2f}m, Height={dims[2]:.2f}m")
            if self.include_collections and object_metadata.get('collections'):
                cols = ", ".join(f"'{c}'" for c in object_metadata['collections'])
                metadata_parts.append(f"Belongs to collections: {cols}")
            if self.include_materials and object_metadata.get('materials'):
                mats = ", ".join(f"'{m}'" for m in object_metadata['materials'])
                metadata_parts.append(f"Materials applied: {mats}")
            if self.include_all_names and object_metadata.get('all_scene_names'):
                other_names = ", ".join(f"'{n}'" for n in object_metadata['all_scene_names'][:30])
                metadata_parts.append(f"Other object names in the scene: {other_names}")
                
        if metadata_parts:
            metadata_text = "\nObject properties context:\n" + "\n".join(f"- {p}" for p in metadata_parts)
            prompt = f"{prompt}\n{metadata_text}"
            
        # Append custom instructions if enabled
        if self.use_custom_instructions and self.custom_instructions:
            prompt = f"{prompt}\nAdditional instructions: {self.custom_instructions}"
        
        # Always append the fixed output instruction
        return f"{prompt} {self.OUTPUT_INSTRUCTION}"
    
    def _build_multi_angle_prompt(self, naming_style: str, object_metadata: Optional[Dict[str, any]] = None) -> str:
        """
        Build the prompt for multi-angle analysis.
        
        Args:
            naming_style: The naming style to use
            object_metadata: Optional metadata about the active object
            
        Returns:
            Prompt string for the AI mentioning multiple views
        """
        base_prompt = self._build_prompt(naming_style, object_metadata=object_metadata)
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
            
            details = []
            if self.include_current_name and current_name:
                details.append(f"current name: '{current_name}'")
            if self.include_dimensions and 'dimensions' in obj_info:
                dims = obj_info['dimensions']
                details.append(f"dimensions: {dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f}m")
            if self.include_collections and 'collections' in obj_info:
                cols = ", ".join(obj_info['collections'])
                details.append(f"collections: [{cols}]")
            if self.include_materials and 'materials' in obj_info:
                mats = ", ".join(obj_info['materials'])
                details.append(f"materials: [{mats}]")
                
            details_str = f" ({', '.join(details)})" if details else ""
            obj_list_lines.append(f"{index}. Object{details_str}")
        
        objects_description = "\n".join(obj_list_lines)
        
        # Gather other scene objects context if enabled
        other_scene_context = ""
        if self.include_all_names and self.all_scene_names:
            current_batch_names = {obj_info.get('current_name', '') for obj_info in objects_info}
            other_names = [n for n in self.all_scene_names if n not in current_batch_names]
            if other_names:
                other_scene_context = f"\nOther objects present in the scene: {', '.join(other_names[:30])}\n"
        
        # Get hint text if enabled
        hint_text = ""
        if self.use_object_hint and self.object_hint:
            hint_text = f"Context: {self.object_hint}."
            
        # Get custom instructions if enabled
        instructions_text = ""
        if self.use_custom_instructions and self.custom_instructions:
            instructions_text = f"Additional instructions: {self.custom_instructions}."
        
        # Get base prompt
        try:
            style = NamingStyle(naming_style)
        except ValueError:
            style = NamingStyle.DESCRIPTIVE
        
        base_style_prompt = NAMING_STYLE_PROMPTS.get(style, NAMING_STYLE_PROMPTS[NamingStyle.DESCRIPTIVE])
        style_name = naming_style.replace('_', ' ')
        
        # Build the complete prompt
        parts = [
            f"Here are {len(objects_info)} objects to name:",
            objects_description,
        ]
        if other_scene_context:
            parts.append(other_scene_context.strip())
            
        parts.append(f"Suggest {style_name} names for ALL {len(objects_info)} objects listed above.")
        parts.append("Return as a list, one name per line in the same order as the objects.")
        
        if hint_text:
            parts.append(hint_text)
        if instructions_text:
            parts.append(instructions_text)
            
        parts.append("Return ONLY the names, one per line, no numbering or other text.")
        
        prompt = "\n".join(parts)
        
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
