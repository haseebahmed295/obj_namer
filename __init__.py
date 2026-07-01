"""AI Object Namer - Blender addon for AI-powered object naming.

This addon uses AI vision models to automatically suggest and apply
descriptive names for 3D objects in Blender.

Usage:
    1. Select one or more objects in Object Mode
    2. Open the AI Namer panel in the 3D Viewport sidebar (N key)
    3. Click "Name Selected Object" or "Name All Selected"
    4. The AI will analyze the object and suggest a name

Supported AI Providers:
    - Ollama (Local): Free, runs locally with LLaVA vision model
    - OpenAI GPT-4o: Cloud-based, requires API key
    - Anthropic Claude: Cloud-based, requires API key
    - Google Gemini: Cloud-based, requires API key
"""

import bpy

if "bpy" in locals():
    try:
        import importlib
        importlib.reload(constants)
        importlib.reload(exceptions)
        importlib.reload(ai)
        importlib.reload(naming_styles)
        importlib.reload(viewport_capture)
        importlib.reload(preferences)
        importlib.reload(operators)
        importlib.reload(panels)
    except Exception as e:
        print(f"Error reloading modules: {e}")

# Import order matters - constants and exceptions first
from . import constants
from . import exceptions

# Then AI module
from . import ai

# Then other modules
from . import naming_styles
from . import viewport_capture
from . import preferences
from . import operators
from . import panels


# Scene-level properties for AI Object Namer
# These are registered to bpy.types.Scene
class OBJNamerSceneProperties(bpy.types.PropertyGroup):
    """Scene-level properties for AI Object Namer."""
    
    use_object_hint: bpy.props.BoolProperty(
        name="Use Object Hint",
        description="Provide a hint to help the AI understand the object context (scene-level override)",
        default=False
    )
    
    object_hint: bpy.props.StringProperty(
        name="Object Hint",
        description="Hint about the object (e.g., 'this is a character', 'mechanical part', 'furniture')",
        default=""
    )

    use_custom_instructions: bpy.props.BoolProperty(
        name="Use Custom Instructions",
        description="Provide custom instructions for naming (scene-level override)",
        default=False
    )
    
    custom_instructions: bpy.props.StringProperty(
        name="Custom Instructions",
        description="Additional naming rules or guidelines (e.g. 'scientific names only', 'use lowercase')",
        default=""
    )


def get_scene_properties(context=None) -> OBJNamerSceneProperties:
    """
    Get the scene properties for AI Object Namer.
    
    Args:
        context: Blender context (optional)
        
    Returns:
        OBJNamerSceneProperties instance
    """
    if context is None:
        context = bpy.context
    return context.scene.obj_namer


def register():
    """Register all addon classes and properties."""
    # Register scene properties first
    bpy.utils.register_class(OBJNamerSceneProperties)
    bpy.types.Scene.obj_namer = bpy.props.PointerProperty(
        type=OBJNamerSceneProperties,
        name="AI Namer Scene Properties"
    )
    
    # Register object property for AI suggested name
    bpy.types.Object.ai_suggested_name = bpy.props.StringProperty(
        name="AI Suggested Name",
        description="The last name suggested by AI for this object",
        default=""
    )
    
    # Register in correct order
    preferences.register()
    operators.register()
    panels.register()
    
    print("AI Object Namer: Registered successfully")


def unregister():
    """Unregister all addon classes and properties."""
    # Unregister in reverse order
    panels.unregister()
    operators.unregister()
    preferences.unregister()
    
    # Unregister object property
    del bpy.types.Object.ai_suggested_name
    
    # Unregister scene properties
    del bpy.types.Scene.obj_namer
    bpy.utils.unregister_class(OBJNamerSceneProperties)
    
    print("AI Object Namer: Unregistered")


if __name__ == "__main__":
    register()
