"""UI panels for the AI Object Namer addon."""

import bpy
from bpy.types import Panel, Context

from .preferences import get_preferences


def get_scene_properties(context=None):
    """Get scene properties for AI Object Namer."""
    if context is None:
        context = bpy.context
    return context.scene.obj_namer


class OBJNAMER_PT_main_panel(Panel):
    """Main panel for AI Object Namer in 3D Viewport sidebar."""
    
    bl_label = "AI Object Namer"
    bl_idname = "OBJNAMER_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    
    def draw(self, context: Context):
        """Draw the panel."""
        layout = self.layout
        prefs = get_preferences(context)
        scene_props = get_scene_properties(context)
        
        # Provider status
        self._draw_provider_status(layout, prefs)
        
        # Object hint (scene-level)
        self._draw_object_hint(layout, scene_props, prefs)
        
        # Naming style selection
        self._draw_naming_style(layout, prefs)
        
        # Object selection info
        self._draw_selection_info(layout, context)
        
        # Action buttons
        self._draw_actions(layout, context, prefs)
    
    def _draw_provider_status(self, layout, prefs):
        """Draw provider configuration status."""
        box = layout.box()
        box.label(text="AI Provider", icon='SETTINGS')
        
        provider_name = prefs.provider
        is_configured = prefs.is_provider_configured()
        
        row = box.row()
        row.prop(prefs, "provider", text="")
        
        # Status indicator
        if is_configured:
            box.label(text="Ready", icon='CHECKMARK')
        else:
            box.label(text="Not Configured", icon='ERROR')
            if provider_name == 'ollama':
                box.label(text="Start Ollama: 'ollama serve'", icon='INFO')
            else:
                box.label(text="Set API key in Preferences", icon='INFO')
    
    def _draw_object_hint(self, layout, scene_props, prefs):
        """Draw object hint section with scene-level override."""
        box = layout.box()
        box.label(text="Object Hint", icon='LIGHT')
        
        # Scene-level hint override
        box.prop(scene_props, "use_object_hint")
        
        if scene_props.use_object_hint:
            box.prop(scene_props, "object_hint")
            box.label(text="(Scene-level - overrides preference)", icon='INFO')
        else:
            # Show preference hint status
            if prefs.use_object_hint:
                box.label(text="Using preference hint:", icon='ARROW_LEFTRIGHT')
                col = box.column()
                col.enabled = False
                col.prop(prefs, "object_hint", text="")
    
    def _draw_naming_style(self, layout, prefs):
        """Draw naming style selector."""
        box = layout.box()
        box.label(text="Naming Style", icon='TEXT')
        box.prop(prefs, "naming_style", text="")
        
        if prefs.naming_style == 'custom':
            box.prop(prefs, "custom_pattern")
    
    def _draw_selection_info(self, layout, context: Context):
        """Draw information about selected objects."""
        box = layout.box()
        selected = context.selected_objects
        
        box.label(text=f"Selected: {len(selected)} object(s)", icon='OBJECT_DATA')
        
        if context.active_object:
            row = box.row()
            row.label(text=f"Active: ")
            row.label(text=context.active_object.name, icon='DOT')
    
    def _draw_actions(self, layout, context: Context, prefs):
        """Draw action buttons."""
        col = layout.column(align=True)
        col.scale_y = 1.5
        
        # Single object button
        row = col.row()
        row.operator("object.ai_name_selected", text="Name Selected Object")
        row.enabled = (
            context.active_object is not None and 
            prefs.is_provider_configured()
        )
        
        # Batch button
        selected_count = len(context.selected_objects)
        row = col.row()
        row.operator(
            "object.ai_name_batch", 
            text=f"Name All Selected ({selected_count})"
        )
        row.enabled = (
            selected_count > 0 and 
            prefs.is_provider_configured()
        )


class OBJNAMER_PT_settings_panel(Panel):
    """Settings sub-panel for quick access to common settings."""
    
    bl_label = "Quick Settings"
    bl_idname = "OBJNAMER_PT_settings_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    bl_parent_id = "OBJNAMER_PT_main_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context: Context):
        """Draw the settings panel."""
        layout = self.layout
        prefs = get_preferences(context)
        
        # Capture settings
        box = layout.box()
        box.label(text="Capture Settings", icon='RENDER_STILL')
        box.prop(prefs, "capture_resolution")
        box.prop(prefs, "api_timeout")
        
        # Auto apply
        box = layout.box()
        box.label(text="Behavior", icon='MODIFIER')
        box.prop(prefs, "auto_apply")


class OBJNAMER_PT_help_panel(Panel):
    """Help panel with usage instructions."""
    
    bl_label = "Help"
    bl_idname = "OBJNAMER_PT_help_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    bl_parent_id = "OBJNAMER_PT_main_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context: Context):
        """Draw the help panel."""
        layout = self.layout
        prefs = get_preferences(context)
        
        box = layout.box()
        box.label(text="How to Use", icon='QUESTION')
        
        col = box.column(align=True)
        col.label(text="1. Select object(s) to rename")
        col.label(text="2. Click 'Name Selected Object'")
        col.label(text="3. AI will analyze and suggest a name")
        
        box.separator()
        
        # Provider-specific help
        if prefs.provider == 'ollama':
            box.label(text="Ollama Setup:", icon='SYSTEM')
            col = box.column(align=True)
            col.label(text="• Install: ollama.ai")
            col.label(text="• Run: ollama serve")
            col.label(text="• Pull model: ollama pull llava:13b")


# Registration
classes = [
    OBJNAMER_PT_main_panel,
    OBJNAMER_PT_settings_panel,
    OBJNAMER_PT_help_panel,
]


def register():
    """Register panel classes."""
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    """Unregister panel classes."""
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
