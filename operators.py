"""Operators for the AI Object Namer addon."""

import bpy
from bpy.types import Operator, Context
from typing import Set, Tuple

from .ai import create_provider_from_preferences
from .ai.base_provider import AIBatchResponse
from .viewport_capture import ViewportCapture
from .naming_styles import format_name, ensure_unique_name
from .preferences import get_preferences
from .constants import CAPTURE_PRESETS, BASIC_ANGLES
from .exceptions import (
    AINamerError,
    AIProviderError,
    APIKeyMissingError,
    OllamaNotRunningError,
    ViewportCaptureError,
)


class OBJECT_OT_ai_name_selected(Operator):
    """Rename selected object using AI vision analysis."""
    
    bl_idname = "object.ai_name_selected"
    bl_label = "AI Name Object"
    bl_description = "Analyze selected object with AI and rename it"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        """Check if operator can run."""
        return (
            context.active_object is not None and
            context.mode == 'OBJECT'
        )
    
    def execute(self, context: Context) -> Set[str]:
        """Execute the naming operation."""
        obj = context.active_object
        
        if obj is None:
            self.report({'ERROR'}, "No active object selected")
            return {'CANCELLED'}
        
        # Get preferences
        prefs = get_preferences(context)
        
        # Check if provider is configured
        if not prefs.is_provider_configured():
            provider_name = prefs.provider.upper()
            if prefs.provider == 'ollama':
                self.report({'ERROR'}, 
                    f"Ollama is not running. Start it with 'ollama serve'")
            else:
                self.report({'ERROR'}, 
                    f"{provider_name} API key not configured. "
                    "Please set it in Add-on Preferences (Edit > Preferences > Add-ons)")
            return {'CANCELLED'}
        
        try:
            # Create AI provider (pass scene for scene-level hint override)
            provider = create_provider_from_preferences(prefs, context.scene)
            
            # Capture object (single or multi-angle based on preferences)
            self.report({'INFO'}, f"Capturing '{obj.name}'...")
            capture = ViewportCapture(context)
            
            if prefs.capture_multi_angle:
                # Multi-angle capture
                angles = CAPTURE_PRESETS.get(prefs.capture_angle_preset, BASIC_ANGLES)
                self.report({'INFO'}, f"Capturing from {len(angles)} angles...")
                image_data_dict = capture.capture_object_multi_angle(
                    [obj], 
                    prefs.capture_resolution, 
                    angles
                )
                # Use analyze_images for multi-angle
                response = provider.analyze_images(image_data_dict)
            else:
                # Single capture (backward compatible)
                image_data = capture.capture_object(obj, prefs.capture_resolution)
                response = provider.analyze_image(image_data)
            
            # Analyze with AI
            self.report({'INFO'}, f"Analyzing with {provider.get_name()}...")
            
            # Format the name
            suggested_name = format_name(
                response.suggested_name,
                prefs.naming_style,
                prefs.custom_pattern if prefs.naming_style == 'custom' else None
            )
            
            # Ensure unique name
            existing_names = [o.name for o in context.scene.objects]
            final_name = ensure_unique_name(suggested_name, existing_names)
            
            # Apply the name
            old_name = obj.name
            obj.name = final_name
            
            self.report({'INFO'}, 
                f"Renamed '{old_name}' to '{final_name}'")
            
            return {'FINISHED'}
            
        except APIKeyMissingError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
            
        except OllamaNotRunningError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
            
        except ViewportCaptureError as e:
            self.report({'ERROR'}, f"Capture failed: {str(e)}")
            return {'CANCELLED'}
            
        except AIProviderError as e:
            self.report({'ERROR'}, f"AI error: {str(e)}")
            return {'CANCELLED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Unexpected error: {str(e)}")
            return {'CANCELLED'}


class OBJECT_OT_ai_name_batch(Operator):
    """Rename all selected objects using AI vision analysis in a single batch."""
    
    bl_idname = "object.ai_name_batch"
    bl_label = "AI Name All Selected"
    bl_description = "Analyze all selected objects at once with AI and rename them consistently"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        """Check if operator can run."""
        return (
            len(context.selected_objects) > 0 and
            context.mode == 'OBJECT'
        )
    
    def execute(self, context: Context) -> Set[str]:
        """Execute batch naming - capture all objects and send to AI at once."""
        prefs = get_preferences(context)
        
        # Check if provider is configured
        if not prefs.is_provider_configured():
            provider_name = prefs.provider.upper()
            if prefs.provider == 'ollama':
                self.report({'ERROR'}, 
                    f"Ollama is not running. Start it with 'ollama serve'")
            else:
                self.report({'ERROR'}, 
                    f"{provider_name} API key not configured. "
                    "Please set it in Add-on Preferences")
            return {'CANCELLED'}
        
        # Get all selected objects
        selected_objects = list(context.selected_objects)
        total_objects = len(selected_objects)
        
        if total_objects == 0:
            self.report({'ERROR'}, "No objects selected")
            return {'CANCELLED'}
        
        self.report({'INFO'}, f"Processing {total_objects} objects...")
        
        try:
            # Create AI provider
            provider = create_provider_from_preferences(prefs, context.scene)
            capture = ViewportCapture(context)
            
            # Collect object data (images and metadata)
            objects_data = []
            
            for idx, obj in enumerate(selected_objects):
                self.report({'INFO'}, 
                    f"Capturing object {idx + 1}/{total_objects}: {obj.name}")
                
                if prefs.capture_multi_angle:
                    # Multi-angle capture for this object
                    angles = CAPTURE_PRESETS.get(prefs.capture_angle_preset, BASIC_ANGLES)
                    image_data = capture.capture_object_multi_angle(
                        [obj], 
                        prefs.capture_resolution, 
                        angles
                    )
                else:
                    # Single capture
                    image_data = capture.capture_object(obj, prefs.capture_resolution)
                
                objects_data.append({
                    'index': idx + 1,
                    'current_name': obj.name,
                    'image': image_data,
                    'object': obj  # Keep reference to apply name later
                })
            
            # Send all objects to AI for batch analysis
            self.report({'INFO'}, 
                f"Analyzing {total_objects} objects with {provider.get_name()}...")
            
            # Call the batch analysis method
            response = provider.analyze_batch(objects_data)
            
            # Apply the names to objects
            self.report({'INFO'}, "Applying names to objects...")
            
            suggested_names = response.suggested_names
            results = []
            
            # Get existing names for uniqueness checking
            existing_names = [o.name for o in context.scene.objects]
            
            for idx, obj_data in enumerate(objects_data):
                obj = obj_data['object']
                old_name = obj.name
                
                # Get the suggested name or generate one if missing
                if idx < len(suggested_names):
                    raw_name = suggested_names[idx]
                else:
                    # Fallback if AI returned fewer names than objects
                    raw_name = f"object_{idx + 1}"
                
                # Format the name
                formatted_name = format_name(
                    raw_name,
                    prefs.naming_style,
                    prefs.custom_pattern if prefs.naming_style == 'custom' else None
                )
                
                # Ensure unique name
                final_name = ensure_unique_name(formatted_name, existing_names)
                existing_names.append(final_name)
                
                # Apply the name
                obj.name = final_name
                
                results.append({
                    'old_name': old_name,
                    'new_name': final_name,
                    'success': True
                })
            
            # Report success
            success_count = len(results)
            self.report({'INFO'}, 
                f"Successfully renamed {success_count} objects")
            
            return {'FINISHED'}
            
        except APIKeyMissingError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
            
        except OllamaNotRunningError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
            
        except ViewportCaptureError as e:
            self.report({'ERROR'}, f"Capture failed: {str(e)}")
            return {'CANCELLED'}
            
        except AIProviderError as e:
            self.report({'ERROR'}, f"AI error: {str(e)}")
            return {'CANCELLED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Unexpected error: {str(e)}")
            return {'CANCELLED'}


class OBJECT_OT_ai_name_preview(Operator):
    """Preview AI suggested name without applying."""
    
    bl_idname = "object.ai_name_preview"
    bl_label = "Preview AI Name"
    bl_description = "Preview what the AI would name this object"
    bl_options = {'REGISTER'}
    
    # Store the preview result
    preview_name: bpy.props.StringProperty(
        name="Suggested Name",
        default=""
    )
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        """Check if operator can run."""
        return (
            context.active_object is not None and
            context.mode == 'OBJECT'
        )
    
    def execute(self, context: Context) -> Set[str]:
        """Execute the preview operation."""
        obj = context.active_object
        
        if obj is None:
            self.report({'ERROR'}, "No active object selected")
            return {'CANCELLED'}
        
        # Get preferences
        prefs = get_preferences(context)
        
        # Check if provider is configured
        if not prefs.is_provider_configured():
            self.report({'ERROR'}, "AI provider not configured")
            return {'CANCELLED'}
        
        try:
            # Create AI provider (pass scene for scene-level hint override)
            provider = create_provider_from_preferences(prefs, context.scene)
            
            # Capture object (single or multi-angle based on preferences)
            capture = ViewportCapture(context)
            
            if prefs.capture_multi_angle:
                angles = CAPTURE_PRESETS.get(prefs.capture_angle_preset, BASIC_ANGLES)
                image_data_dict = capture.capture_object_multi_angle(
                    [obj], 
                    prefs.capture_resolution, 
                    angles
                )
                response = provider.analyze_images(image_data_dict)
            else:
                image_data = capture.capture_object(obj, prefs.capture_resolution)
                response = provider.analyze_image(image_data)
            
            # Format the name
            suggested_name = format_name(
                response.suggested_name,
                prefs.naming_style,
                prefs.custom_pattern if prefs.naming_style == 'custom' else None
            )
            
            # Store preview
            self.preview_name = suggested_name
            obj.ai_suggested_name = suggested_name
            
            # Show in popup
            self.report({'INFO'}, f"Suggested name: {suggested_name}")
            
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}


class OBJECT_OT_ai_apply_preview(Operator):
    """Apply the AI suggested name to the active object."""
    
    bl_idname = "object.ai_apply_preview"
    bl_label = "Apply AI Name"
    bl_description = "Apply the AI suggested name to this object"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        """Check if operator can run."""
        return (
            context.active_object is not None and
            context.active_object.ai_suggested_name != "" and
            context.mode == 'OBJECT'
        )
    
    def execute(self, context: Context) -> Set[str]:
        """Execute the naming application."""
        obj = context.active_object
        suggested_name = obj.ai_suggested_name
        
        if not suggested_name:
            self.report({'ERROR'}, "No suggested name to apply")
            return {'CANCELLED'}
        
        # Ensure unique name
        existing_names = [o.name for o in context.scene.objects if o != obj]
        final_name = ensure_unique_name(suggested_name, existing_names)
        
        old_name = obj.name
        obj.name = final_name
        
        # Clear the preview
        obj.ai_suggested_name = ""
        
        self.report({'INFO'}, f"Renamed '{old_name}' to '{final_name}'")
        return {'FINISHED'}


class OBJECT_OT_ai_clear_preview(Operator):
    """Clear/discard the AI suggested name."""
    
    bl_idname = "object.ai_clear_preview"
    bl_label = "Clear AI Suggestion"
    bl_description = "Discard the AI suggested name"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context: Context) -> bool:
        """Check if operator can run."""
        return (
            context.active_object is not None and
            context.active_object.ai_suggested_name != ""
        )
    
    def execute(self, context: Context) -> Set[str]:
        """Execute discarding the preview."""
        obj = context.active_object
        obj.ai_suggested_name = ""
        self.report({'INFO'}, "AI suggestion cleared")
        return {'FINISHED'}


# Registration
classes = [
    OBJECT_OT_ai_name_selected,
    OBJECT_OT_ai_name_batch,
    OBJECT_OT_ai_name_preview,
    OBJECT_OT_ai_apply_preview,
    OBJECT_OT_ai_clear_preview,
]


def register():
    """Register operator classes."""
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    """Unregister operator classes."""
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
