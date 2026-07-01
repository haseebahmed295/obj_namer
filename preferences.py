"""Addon preferences for the AI Object Namer addon."""

import bpy
from bpy.types import AddonPreferences
import threading
import time
import urllib.request

# Cache for Ollama status to prevent blocking the UI thread
_ollama_status_cache = {
    "is_running": True,  # Default to True so initial load doesn't lock or immediately grey out
    "last_checked": 0.0,
    "checking": False
}


def _check_ollama_async(url: str):
    """Run Ollama connection check in a background thread."""
    global _ollama_status_cache
    if _ollama_status_cache["checking"]:
        return
        
    _ollama_status_cache["checking"] = True
    
    def worker():
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=1.5) as response:
                status = response.status_code == 200 or response.getcode() == 200
        except Exception:
            status = False
        
        _ollama_status_cache["is_running"] = status
        _ollama_status_cache["last_checked"] = time.time()
        _ollama_status_cache["checking"] = False
        
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

from .constants import (
    DEFAULT_CAPTURE_RESOLUTION,
    MIN_CAPTURE_RESOLUTION,
    MAX_CAPTURE_RESOLUTION,
    DEFAULT_API_TIMEOUT,
    MIN_API_TIMEOUT,
    MAX_API_TIMEOUT,
    DEFAULT_OLLAMA_URL,
    DEFAULT_MODELS,
    ProviderType,
)


class OBJNamerPreferences(AddonPreferences):
    """Addon preferences for AI Object Namer."""
    
    bl_idname = __package__
    
    # Provider selection
    provider: bpy.props.EnumProperty(
        name="AI Provider",
        description="Select the AI provider for object naming",
        items=[
            ('ollama', "Ollama (Local)", "Use local Ollama with LLaVA - no API key needed", 0),
            ('openai', "OpenAI GPT-4o", "Use OpenAI GPT-4o Vision API - requires API key", 1),
            ('anthropic', "Anthropic Claude", "Use Anthropic Claude Vision API - requires API key", 2),
            ('gemini', "Google Gemini", "Use Google Gemini Vision API - requires API key", 3),
        ],
        default='ollama'
    )
    
    # Naming style
    naming_style: bpy.props.EnumProperty(
        name="Naming Style",
        description="Style for AI-generated object names",
        items=[
            ('descriptive', "Descriptive", 
             "Natural language names like 'Wooden Chair', 'Steel Gear'", 0),
            ('technical', "Technical", 
             "Functional names like 'Chair_01', 'DriveShaft_A'", 1),
            ('blender_prefix', "Blender Prefix", 
             "Prefixed names like 'OBJ_Chair_001', 'MESH_Gear_Main'", 2),
            ('custom', "Custom", 
             "Use custom naming pattern", 3),
        ],
        default='descriptive'
    )
    
    # Custom naming pattern
    custom_pattern: bpy.props.StringProperty(
        name="Custom Pattern",
        description="Custom naming pattern. Use {type}, {material}, {shape}, {name}",
        default="{type}_{name}"
    )
    
    # Custom prompt settings
    use_custom_prompt: bpy.props.BoolProperty(
        name="Use Custom Prompt",
        description="Use a custom prompt template instead of the default",
        default=False
    )
    
    custom_prompt: bpy.props.StringProperty(
        name="Custom Prompt Template",
        description="Custom prompt with placeholders: {naming_style}, {hint}. Output instruction is always appended.",
        default="Look at this 3D object and suggest a {naming_style} name. {hint}"
    )
    
    # Custom instructions settings
    use_custom_instructions: bpy.props.BoolProperty(
        name="Use Custom Instructions",
        description="Provide additional custom instructions for the AI naming",
        default=False
    )
    
    custom_instructions: bpy.props.StringProperty(
        name="Custom Instructions",
        description="Additional naming rules or guidelines (e.g. 'scientific names only', 'use lowercase')",
        default=""
    )
    
    # Object hint settings
    use_object_hint: bpy.props.BoolProperty(
        name="Use Object Hint",
        description="Provide a hint to help the AI understand the object context",
        default=False
    )
    
    object_hint: bpy.props.StringProperty(
        name="Object Hint",
        description="Hint about the object (e.g., 'this is a character', 'mechanical part', 'furniture')",
        default=""
    )
    
    # Ollama settings
    ollama_base_url: bpy.props.StringProperty(
        name="Ollama URL",
        description="URL of the Ollama server",
        default=DEFAULT_OLLAMA_URL
    )
    
    ollama_model: bpy.props.StringProperty(
        name="Ollama Model",
        description="Vision model to use (e.g., llava:13b, llava:7b)",
        default=DEFAULT_MODELS[ProviderType.OLLAMA]
    )
    
    # OpenAI settings
    openai_api_key: bpy.props.StringProperty(
        name="API Key",
        description="OpenAI API Key",
        default="",
        subtype='PASSWORD'
    )
    
    openai_model: bpy.props.StringProperty(
        name="Model",
        description="OpenAI model to use",
        default=DEFAULT_MODELS[ProviderType.OPENAI]
    )
    
    # Anthropic settings
    anthropic_api_key: bpy.props.StringProperty(
        name="API Key",
        description="Anthropic API Key",
        default="",
        subtype='PASSWORD'
    )
    
    anthropic_model: bpy.props.StringProperty(
        name="Model",
        description="Anthropic model to use",
        default=DEFAULT_MODELS[ProviderType.ANTHROPIC]
    )
    
    # Gemini settings
    gemini_api_key: bpy.props.StringProperty(
        name="API Key",
        description="Google Gemini API Key",
        default="",
        subtype='PASSWORD'
    )
    
    gemini_model: bpy.props.StringProperty(
        name="Model",
        description="Gemini model to use",
        default=DEFAULT_MODELS[ProviderType.GEMINI]
    )
    
    # Capture settings
    capture_resolution: bpy.props.IntProperty(
        name="Capture Resolution",
        description="Viewport capture resolution in pixels",
        default=DEFAULT_CAPTURE_RESOLUTION,
        min=MIN_CAPTURE_RESOLUTION,
        max=MAX_CAPTURE_RESOLUTION
    )
    
    # Timeout settings
    api_timeout: bpy.props.FloatProperty(
        name="API Timeout",
        description="Timeout for API requests in seconds",
        default=DEFAULT_API_TIMEOUT,
        min=MIN_API_TIMEOUT,
        max=MAX_API_TIMEOUT
    )
    
    # Auto apply setting
    auto_apply: bpy.props.BoolProperty(
        name="Auto Apply",
        description="Automatically apply suggested names without confirmation",
        default=False
    )
    
    # Object metadata selection settings
    include_current_name: bpy.props.BoolProperty(
        name="Include Current Name",
        description="Send current object name to the AI as context",
        default=True
    )
    
    include_all_names: bpy.props.BoolProperty(
        name="Include Scene Names",
        description="Send names of all other objects in the scene to the AI",
        default=False
    )
    
    include_dimensions: bpy.props.BoolProperty(
        name="Include Dimensions",
        description="Send object dimensions to the AI",
        default=False
    )
    
    include_collections: bpy.props.BoolProperty(
        name="Include Collections",
        description="Send names of collections containing the object to the AI",
        default=False
    )
    
    include_materials: bpy.props.BoolProperty(
        name="Include Materials",
        description="Send names of materials applied to the object to the AI",
        default=False
    )
    
    # Multi-angle capture settings
    capture_multi_angle: bpy.props.BoolProperty(
        name="Multi-Angle Capture",
        description="Capture object from multiple angles for better AI recognition",
        default=False
    )
    
    capture_angle_preset: bpy.props.EnumProperty(
        name="Angle Preset",
        description="Which angles to capture for multi-angle mode",
        items=[
            ('single', "Single", "Current single isometric view", 0),
            ('basic', "Basic (4 angles)", "Front, Left, Right, Top", 1),
            ('full', "Full (8 angles)", "Cardinal + corner views", 2),
            ('complete', "Complete (11 angles)", "All angles including top/bottom", 3),
        ],
        default='basic'
    )
    
    def draw(self, context):
        """Draw the preferences panel."""
        layout = self.layout
        
        # Provider selection
        layout.prop(self, "provider")
        
        # Provider-specific settings
        if self.provider == 'ollama':
            self._draw_ollama_settings(layout)
        elif self.provider == 'openai':
            self._draw_openai_settings(layout)
        elif self.provider == 'anthropic':
            self._draw_anthropic_settings(layout)
        elif self.provider == 'gemini':
            self._draw_gemini_settings(layout)
        
        # Naming style settings
        layout.separator()
        box = layout.box()
        box.label(text="Naming Style", icon='TEXT')
        box.prop(self, "naming_style", text="")
        
        if self.naming_style == 'custom':
            box.prop(self, "custom_pattern")
        
        box.prop(self, "auto_apply")
        
        # Custom prompt settings
        layout.separator()
        box = layout.box()
        box.label(text="Custom Prompt", icon='TEXT')
        box.prop(self, "use_custom_prompt")
        if self.use_custom_prompt:
            box.prop(self, "custom_prompt")
            box.label(text="Placeholders: {naming_style}, {hint}", icon='INFO')
        
        # Custom instructions settings
        box = layout.box()
        box.label(text="Custom Instructions", icon='TEXT')
        box.prop(self, "use_custom_instructions")
        if self.use_custom_instructions:
            box.prop(self, "custom_instructions")
            
        # Object hint settings
        box = layout.box()
        box.label(text="Object Hint", icon='LIGHT')
        box.prop(self, "use_object_hint")
        if self.use_object_hint:
            box.prop(self, "object_hint")
        
        # Capture settings
        layout.separator()
        box = layout.box()
        box.label(text="Capture Settings", icon='RENDER_STILL')
        box.prop(self, "capture_resolution")
        box.prop(self, "api_timeout")
        
        # Multi-angle capture settings
        box.prop(self, "capture_multi_angle")
        if self.capture_multi_angle:
            box.prop(self, "capture_angle_preset")
    
    def _draw_ollama_settings(self, layout):
        """Draw Ollama-specific settings."""
        box = layout.box()
        box.label(text="Ollama Settings", icon='SYSTEM')
        box.prop(self, "ollama_base_url")
        box.prop(self, "ollama_model")
        
        # Status indicator
        is_running = self._check_ollama_status()
        status_icon = 'CHECKMARK' if is_running else 'ERROR'
        status_text = "Ollama Running" if is_running else "Ollama Not Running"
        box.label(text=status_text, icon=status_icon)
        
        if not is_running:
            box.label(text="Run 'ollama serve' in terminal", icon='INFO')
            box.label(text="Then pull a vision model: 'ollama pull llava:13b'", icon='INFO')
            
    def _draw_openai_settings(self, layout):
        """Draw OpenAI-specific settings."""
        box = layout.box()
        box.label(text="OpenAI Settings", icon='WORLD')
        box.prop(self, "openai_api_key")
        box.prop(self, "openai_model")
        
    def _draw_anthropic_settings(self, layout):
        """Draw Anthropic-specific settings."""
        box = layout.box()
        box.label(text="Anthropic Settings", icon='WORLD')
        box.prop(self, "anthropic_api_key")
        box.prop(self, "anthropic_model")
        
    def _draw_gemini_settings(self, layout):
        """Draw Gemini-specific settings."""
        box = layout.box()
        box.label(text="Google Gemini Settings", icon='WORLD')
        box.prop(self, "gemini_api_key")
        box.prop(self, "gemini_model")
    
    def _check_ollama_status(self) -> bool:
        """Check if Ollama server is running without blocking the UI thread."""
        global _ollama_status_cache
        url = f"{self.ollama_base_url}/api/tags"
        
        # If cache is older than 5 seconds, trigger a background check
        if time.time() - _ollama_status_cache["last_checked"] > 5.0:
            _check_ollama_async(url)
            
        return _ollama_status_cache["is_running"]
    
    def is_provider_configured(self) -> bool:
        """Check if the selected provider is properly configured."""
        if self.provider == 'ollama':
            return self._check_ollama_status()
        elif self.provider == 'openai':
            return bool(self.openai_api_key and len(self.openai_api_key) > 10)
        elif self.provider == 'anthropic':
            return bool(self.anthropic_api_key and len(self.anthropic_api_key) > 10)
        elif self.provider == 'gemini':
            return bool(self.gemini_api_key and len(self.gemini_api_key) > 10)
        return False


def get_preferences(context=None) -> OBJNamerPreferences:
    """
    Get the addon preferences.
    
    Args:
        context: Blender context (optional)
        
    Returns:
        OBJNamerPreferences instance
    """
    if context is None:
        context = bpy.context
    return context.preferences.addons[__package__].preferences


# Registration
classes = [
    OBJNamerPreferences,
]


def register():
    """Register preferences classes."""
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    """Unregister preferences classes."""
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
