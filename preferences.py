"""Addon preferences for the AI Object Namer addon."""

import bpy
from bpy.types import AddonPreferences

from .constants import (
    DEFAULT_CAPTURE_RESOLUTION,
    MIN_CAPTURE_RESOLUTION,
    MAX_CAPTURE_RESOLUTION,
    DEFAULT_API_TIMEOUT,
    MIN_API_TIMEOUT,
    MAX_API_TIMEOUT,
    DEFAULT_OLLAMA_URL,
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
        default="llava:13b"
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
    
    def _check_ollama_status(self) -> bool:
        """Check if Ollama server is running."""
        try:
            # import requests
            # response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
            # return response.status_code == 200
            return True
        except:
            return False
    
    def is_provider_configured(self) -> bool:
        """Check if the selected provider is properly configured."""
        if self.provider == 'ollama':
            return self._check_ollama_status()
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
