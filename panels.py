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
        """Draw the main panel."""
        layout = self.layout
        prefs = get_preferences(context)
        
        # Display warning if not configured
        if not prefs.is_provider_configured():
            box = layout.box()
            col = box.column(align=True)
            col.label(text="AI Provider Not Configured!", icon='ERROR')
            op = col.operator("preferences.addon_show", text="Configure Now", icon='PREFERENCES')
            op.module = "obj_namer"
            layout.separator()
            
        # Object selection info
        selected = context.selected_objects
        selected_count = len(selected)
        
        box_info = layout.box()
        box_info.label(text=f"Selected: {selected_count} object(s)", icon='OBJECT_DATA')
        if context.active_object:
            row = box_info.row()
            row.label(text="Active:")
            row.label(text=context.active_object.name, icon='DOT')
            
        # Suggested Name area (if active object has preview suggestion)
        if context.active_object and context.active_object.ai_suggested_name:
            box_suggest = layout.box()
            box_suggest.label(text="Suggested Name:", icon='TEXT')
            box_suggest.prop(context.active_object, "ai_suggested_name", text="")
            
            row = box_suggest.row(align=True)
            row.operator("object.ai_apply_preview", text="Apply Suggestion", icon='CHECKMARK')
            row.operator("object.ai_clear_preview", text="Discard", icon='CANCEL')
            
        # Action buttons
        layout.separator()
        col = layout.column(align=True)
        col.scale_y = 1.3
        
        # Main naming actions
        row_main = col.row(align=True)
        row_main.operator("object.ai_name_selected", text="Name Selected")
        row_main.operator("object.ai_name_preview", text="Preview Name")
        row_main.enabled = (
            context.active_object is not None and 
            prefs.is_provider_configured()
        )
        
        row_batch = col.row()
        row_batch.operator(
            "object.ai_name_batch", 
            text=f"Name All Selected ({selected_count})"
        )
        row_batch.enabled = (
            selected_count > 0 and 
            prefs.is_provider_configured()
        )


class OBJNAMER_PT_naming_panel(Panel):
    """Naming style and behavior settings sub-panel."""
    
    bl_label = "Naming Settings"
    bl_idname = "OBJNAMER_PT_naming_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    bl_parent_id = "OBJNAMER_PT_main_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context: Context):
        """Draw the naming settings sub-panel."""
        layout = self.layout
        prefs = get_preferences(context)
        
        box = layout.box()
        box.label(text="Style & Formatting", icon='TEXT')
        box.prop(prefs, "naming_style", text="")
        if prefs.naming_style == 'custom':
            box.prop(prefs, "custom_pattern")
            
        box.separator()
        
        box.prop(prefs, "auto_apply")
        
        # Capture Method configuration
        box.separator()
        box.label(text="Capture Method", icon='RENDER_STILL')
        box.prop(prefs, "capture_multi_angle")
        if prefs.capture_multi_angle:
            box.prop(prefs, "capture_angle_preset")


class OBJNAMER_PT_context_panel(Panel):
    """Context and AI Guidance settings sub-panel."""
    
    bl_label = "Context & Guidance"
    bl_idname = "OBJNAMER_PT_context_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    bl_parent_id = "OBJNAMER_PT_main_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context: Context):
        """Draw the context and guidance sub-panel."""
        layout = self.layout
        prefs = get_preferences(context)
        scene_props = get_scene_properties(context)
        
        # Object Hint
        box = layout.box()
        box.label(text="Object Hint Override", icon='LIGHT')
        box.prop(scene_props, "use_object_hint")
        if scene_props.use_object_hint:
            box.prop(scene_props, "object_hint", text="")
        else:
            row = box.row()
            row.enabled = False
            row.prop(prefs, "object_hint", text="Global Hint")
            
        # Custom Instructions (scene-level override)
        box2 = layout.box()
        box2.label(text="Custom Instructions Override", icon='TEXT')
        box2.prop(scene_props, "use_custom_instructions")
        if scene_props.use_custom_instructions:
            box2.prop(scene_props, "custom_instructions", text="")
        else:
            row2 = box2.row()
            row2.enabled = False
            row2.prop(prefs, "custom_instructions", text="Global Rules")
            
        # Metadata toggles
        box3 = layout.box()
        box3.label(text="AI Input Metadata", icon='INFO')
        box3.prop(prefs, "include_current_name")
        box3.prop(prefs, "include_all_names")
        box3.prop(prefs, "include_dimensions")
        box3.prop(prefs, "include_collections")
        box3.prop(prefs, "include_materials")


class OBJNAMER_PT_capture_panel(Panel):
    """Advanced capture settings sub-panel."""
    
    bl_label = "Advanced Capture Settings"
    bl_idname = "OBJNAMER_PT_capture_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "AI Namer"
    bl_parent_id = "OBJNAMER_PT_main_panel"
    bl_options = {'DEFAULT_CLOSED'}
    
    def draw(self, context: Context):
        """Draw the capture settings sub-panel."""
        layout = self.layout
        prefs = get_preferences(context)
        
        box = layout.box()
        box.label(text="Resolution & Performance", icon='RENDER_STILL')
        box.prop(prefs, "capture_resolution")
        box.prop(prefs, "api_timeout")
        
        box2 = layout.box()
        box2.label(text="AI System Prompt", icon='TEXT')
        box2.prop(prefs, "use_custom_prompt")
        if prefs.use_custom_prompt:
            box2.prop(prefs, "custom_prompt", text="")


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
        col.label(text="1. Select object(s) in Object Mode")
        col.label(text="2. Preview or Name active/batch")
        col.label(text="3. AI suggests or applies new names")
        
        # Provider-specific help
        box.separator()
        if prefs.provider == 'ollama':
            box.label(text="Ollama Setup:", icon='SYSTEM')
            col = box.column(align=True)
            col.label(text="• Visit ollama.ai to install")
            col.label(text="• Run 'ollama serve' in terminal")
            col.label(text="• Pull model: 'ollama pull llava:13b'")
        else:
            box.label(text="Cloud Providers:", icon='WORLD')
            col = box.column(align=True)
            col.label(text="• Set API Key in Preferences")
            col.label(text="• Requires internet connection")


# Registration
classes = [
    OBJNAMER_PT_main_panel,
    OBJNAMER_PT_naming_panel,
    OBJNAMER_PT_context_panel,
    OBJNAMER_PT_capture_panel,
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
