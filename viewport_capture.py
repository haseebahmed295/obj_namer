"""Viewport capture and object isolation for the AI Object Namer addon."""

import bpy
import mathutils
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict
import tempfile
import os
import math

from .exceptions import ViewportCaptureError, ObjectIsolationError
from .constants import CaptureAngle, CAPTURE_ANGLE_CONFIGS, BASIC_ANGLES


@dataclass
class VisibilityState:
    """Stores visibility state for restoration."""
    object_name: str
    hide_viewport: bool
    hide_render: bool
    select: bool


class ViewportCapture:
    """Handles object isolation and viewport capture."""
    
    def __init__(self, context):
        """
        Initialize the viewport capture.
        
        Args:
            context: Blender context
        """
        self.context = context
        self._visibility_states: List[VisibilityState] = []
        self._original_active: Optional[bpy.types.Object] = None
        self._original_selection: List[bpy.types.Object] = []
        self._original_view_rotation: Optional[mathutils.Quaternion] = None
        self._original_view_location: Optional[mathutils.Vector] = None
        self._original_view_distance: Optional[float] = None
    
    def capture_object(self, obj: bpy.types.Object, resolution: int = 512) -> bytes:
        """
        Isolate and capture a single object.
        
        Args:
            obj: The object to capture
            resolution: Capture resolution in pixels
            
        Returns:
            PNG image data as bytes
            
        Raises:
            ViewportCaptureError: If capture fails
        """
        try:
            self._save_state()
            self._isolate_object(obj)
            self._frame_object(obj)
            image_data = self._render_to_image(obj, resolution)
            return image_data
        except Exception as e:
            if isinstance(e, (ViewportCaptureError, ObjectIsolationError)):
                raise
            raise ViewportCaptureError(f"Failed to capture object: {str(e)}")
        finally:
            self._restore_state()
    
    def capture_object_multi_angle(
        self,
        objs: List[bpy.types.Object],
        resolution: int = 512,
        angles: Optional[List[CaptureAngle]] = None
    ) -> Dict[str, bytes]:
        """
        Capture objects from multiple angles.
        
        Args:
            objs: List of objects to capture (captures them together)
            resolution: Capture resolution in pixels
            angles: List of angles to capture (default: BASIC_ANGLES)
            
        Returns:
            Dictionary mapping angle name to PNG image bytes
            {"front": b"...", "left": b"...", ...}
            
        Raises:
            ViewportCaptureError: If capture fails
        """
        if angles is None:
            angles = BASIC_ANGLES
        
        if not objs:
            raise ViewportCaptureError("No objects provided for capture")
        
        results = {}
        
        try:
            self._save_state()
            self._isolate_objects(objs)
            
            for angle in angles:
                self._set_view_angle(objs, angle)
                # Use first object for render (all are visible)
                image_data = self._render_to_image(objs[0], resolution)
                results[angle.value] = image_data
                
        except Exception as e:
            if isinstance(e, (ViewportCaptureError, ObjectIsolationError)):
                raise
            raise ViewportCaptureError(f"Failed to capture multi-angle: {str(e)}")
        finally:
            self._restore_state()
        
        return results
    
    def _isolate_objects(self, targets: List[bpy.types.Object]) -> None:
        """
        Hide all objects except the targets.
        
        Args:
            targets: List of objects to isolate
            
        Raises:
            ObjectIsolationError: If isolation fails
        """
        try:
            scene = self.context.scene
            target_set = set(targets)
            
            for obj in scene.objects:
                if obj in target_set:
                    obj.hide_viewport = False
                    obj.hide_render = False
                    obj.select_set(True)
                else:
                    obj.hide_viewport = True
                    obj.hide_render = True
                    obj.select_set(False)
            
            # Set first object as active
            if targets:
                self.context.view_layer.objects.active = targets[0]
            
            # Update view layer
            self.context.view_layer.update()
            
        except Exception as e:
            raise ObjectIsolationError(f"Failed to isolate objects: {str(e)}")
    
    def _calculate_camera_position(
        self,
        center: mathutils.Vector,
        distance: float,
        azimuth: float,
        elevation: float
    ) -> mathutils.Vector:
        """
        Calculate camera position from azimuth and elevation angles.
        
        Args:
            center: Target center point
            distance: Distance from center
            azimuth: Horizontal angle in degrees (0 = front, 90 = left)
            elevation: Vertical angle in degrees (0 = horizon, 90 = top)
            
        Returns:
            Camera location vector
        """
        az_rad = math.radians(azimuth)
        el_rad = math.radians(elevation)
        
        # Convert from Blender's coordinate system
        # In Blender: Y is forward/back, X is left/right, Z is up
        # Azimuth 0 = front (negative Y direction)
        x = center.x + distance * math.cos(el_rad) * math.sin(az_rad)
        y = center.y - distance * math.cos(el_rad) * math.cos(az_rad)
        z = center.z + distance * math.sin(el_rad)
        
        return mathutils.Vector((x, y, z))
    
    def _set_view_angle(self, objs: List[bpy.types.Object], angle: CaptureAngle) -> None:
        """
        Set viewport to specific capture angle.
        
        Args:
            objs: List of objects to frame
            angle: Capture angle to set
        """
        config = CAPTURE_ANGLE_CONFIGS[angle]
        azimuth = config["azimuth"]
        elevation = config["elevation"]
        
        # Calculate combined bounding box center
        all_bbox_points = []
        for obj in objs:
            bbox = [obj.matrix_world @ mathutils.Vector(corner) 
                    for corner in obj.bound_box]
            all_bbox_points.extend(bbox)
        
        if not all_bbox_points:
            return
        
        center = sum(all_bbox_points, mathutils.Vector()) / len(all_bbox_points)
        
        # Calculate combined dimensions for distance
        min_co = mathutils.Vector(map(min, zip(*all_bbox_points)))
        max_co = mathutils.Vector(map(max, zip(*all_bbox_points)))
        dimensions = max_co - min_co
        max_dim = max(dimensions) if max(dimensions) > 0 else 1.0
        distance = max_dim * 2.5
        
        # Find and update 3D viewport
        for area in self.context.screen.areas:
            if area.type == 'VIEW_3D':
                for region in area.regions:
                    if region.type == 'WINDOW':
                        space_data = area.spaces.active
                        rv3d = space_data.region_3d
                        
                        # Save original view state if not already saved
                        if self._original_view_rotation is None:
                            self._original_view_rotation = rv3d.view_rotation.copy()
                            self._original_view_location = rv3d.view_location.copy()
                            self._original_view_distance = rv3d.view_distance
                        
                        rv3d.view_location = center
                        rv3d.view_distance = distance
                        
                        # Calculate camera position
                        camera_pos = self._calculate_camera_position(
                            center, distance, azimuth, elevation
                        )
                        
                        # Calculate view rotation to look at center
                        direction = center - camera_pos
                        rv3d.view_rotation = direction.to_track_quat('-Z', 'Y')
                        return
    
    def _save_state(self) -> None:
        """Save current visibility and selection state."""
        scene = self.context.scene
        
        # Save visibility for all objects
        self._visibility_states.clear()
        for obj in scene.objects:
            self._visibility_states.append(VisibilityState(
                object_name=obj.name,
                hide_viewport=obj.hide_viewport,
                hide_render=obj.hide_render,
                select=obj.select_get()
            ))
        
        # Save active object and selection
        self._original_active = self.context.active_object
        self._original_selection = list(self.context.selected_objects)
    
    def _isolate_object(self, target: bpy.types.Object) -> None:
        """
        Hide all objects except the target.
        
        Args:
            target: The object to isolate
            
        Raises:
            ObjectIsolationError: If isolation fails
        """
        try:
            scene = self.context.scene
            
            for obj in scene.objects:
                if obj == target:
                    obj.hide_viewport = False
                    obj.hide_render = False
                    obj.select_set(True)
                else:
                    obj.hide_viewport = True
                    obj.hide_render = True
                    obj.select_set(False)
            
            # Set as active
            self.context.view_layer.objects.active = target
            
            # Update view layer
            self.context.view_layer.update()
            
        except Exception as e:
            raise ObjectIsolationError(f"Failed to isolate object: {str(e)}")
    
    def _frame_object(self, obj: bpy.types.Object) -> None:
        """
        Frame the object in the viewport.
        
        Args:
            obj: The object to frame
        """
        # Find the 3D viewport
        for area in self.context.screen.areas:
            if area.type == 'VIEW_3D':
                for region in area.regions:
                    if region.type == 'WINDOW':
                        self._frame_in_region(obj, area, region)
                        return
    
    def _frame_in_region(self, obj: bpy.types.Object, area, region) -> None:
        """
        Frame object in specific region.
        
        Args:
            obj: The object to frame
            area: Blender area
            region: Blender region
        """
        space_data = area.spaces.active
        rv3d = space_data.region_3d
        self._original_view_rotation = rv3d.view_rotation.copy()
        
        
        # Calculate bounding box center and size
        bbox = [obj.matrix_world @ mathutils.Vector(corner) 
                for corner in obj.bound_box]
        
        center = sum(bbox, mathutils.Vector()) / len(bbox)
        
        # Calculate bounding box dimensions
        min_co = mathutils.Vector(map(min, zip(*bbox)))
        max_co = mathutils.Vector(map(max, zip(*bbox)))
        dimensions = max_co - min_co
        max_dim = max(dimensions) if max(dimensions) > 0 else 1.0
        
        # Calculate camera distance based on FOV
        fov = space_data.lens
        import math
        distance = (max_dim * 2.0) / math.tan(math.radians(fov) / 2)
        
        # Set view location and distance
        rv3d.view_location = center
        rv3d.view_distance = distance
        
        # Reset view rotation to a nice angle
        rv3d.view_rotation = mathutils.Quaternion((0.707, 0.383, 0.5, 0.354))
    
    def _render_to_image(self, obj: bpy.types.Object, resolution: int) -> bytes:
        """
        Render viewport to PNG bytes using temporary scene.
        
        Args:
            obj: The object to render
            resolution: Render resolution
            
        Returns:
            PNG image data as bytes
        """
        # Create temporary scene for rendering
        temp_scene = bpy.data.scenes.new("TempCaptureScene")
        
        try:
            # Configure render settings
            temp_scene.render.resolution_x = resolution
            temp_scene.render.resolution_y = resolution
            temp_scene.render.resolution_percentage = 100
            temp_scene.render.film_transparent = True
            temp_scene.render.image_settings.file_format = 'PNG'
            temp_scene.render.image_settings.color_mode = 'RGBA'
            
            # Use a simple engine for faster rendering
            temp_scene.render.engine = 'BLENDER_EEVEE'
            
            # Link object to temp scene (create a copy to avoid issues)
            temp_collection = bpy.data.collections.new("TempCaptureCollection")
            temp_scene.collection.children.link(temp_collection)
            
            # Create a linked copy of the object
            temp_obj = obj.copy()
            temp_collection.objects.link(temp_obj)
            
            # Create camera
            camera_data = bpy.data.cameras.new("TempCamera")
            camera_obj = bpy.data.objects.new("TempCamera", camera_data)
            temp_collection.objects.link(camera_obj)
            temp_scene.camera = camera_obj
            
            # Position camera to frame object
            self._position_camera_for_object(camera_obj, temp_obj)
            
            # Create light if needed
            light_data = bpy.data.lights.new("TempLight", type='SUN')
            light_obj = bpy.data.objects.new("TempLight", light_data)
            temp_collection.objects.link(light_obj)
            light_obj.location = (5, 5, 10)
            light_data.energy = 5
            
            # Render to temporary file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                temp_path = f.name
            
            temp_scene.render.filepath = temp_path
            
            # Render
            bpy.ops.render.render(scene=temp_scene.name, write_still=True)
            
            # Read rendered image
            with open(temp_path, 'rb') as f:
                image_data = f.read()
            
            # Cleanup temp file
            try:
                os.unlink(temp_path)
            except:
                pass
            
            return image_data
            
        finally:
            # Cleanup temp scene and objects
            try:
                bpy.data.objects.remove(temp_obj)
                bpy.data.objects.remove(camera_obj)
                bpy.data.objects.remove(light_obj)
                bpy.data.cameras.remove(camera_data)
                bpy.data.lights.remove(light_data)
                bpy.data.collections.remove(temp_collection)
                bpy.data.scenes.remove(temp_scene)
            except:
                pass
    
    def _position_camera_for_object(self, camera: bpy.types.Object, obj: bpy.types.Object) -> None:
        """
        Position camera to frame the object.
        
        Args:
            camera: Camera object to position
            obj: Target object to frame
        """
        # Calculate bounding box
        bbox = [obj.matrix_world @ mathutils.Vector(corner) 
                for corner in obj.bound_box]
        
        center = sum(bbox, mathutils.Vector()) / len(bbox)
        
        # Calculate bounding box dimensions
        min_co = mathutils.Vector(map(min, zip(*bbox)))
        max_co = mathutils.Vector(map(max, zip(*bbox)))
        dimensions = max_co - min_co
        max_dim = max(dimensions) if max(dimensions) > 0 else 1.0
        
        # Position camera
        distance = max_dim * 2.5
        camera.location = center + mathutils.Vector((distance, -distance, distance * 0.7))
        
        # Point camera at center
        direction = center - camera.location
        rot_quat = direction.to_track_quat('-Z', 'Y')
        camera.rotation_euler = rot_quat.to_euler()
    
    def _restore_state(self) -> None:
        """Restore visibility and selection state."""
        try:
            scene = self.context.scene
            
            # Restore visibility
            for state in self._visibility_states:
                obj = scene.objects.get(state.object_name)
                if obj:
                    obj.hide_viewport = state.hide_viewport
                    obj.hide_render = state.hide_render
                    obj.select_set(state.select)
            
            # Restore active object
            if self._original_active and self._original_active.name in scene.objects:
                self.context.view_layer.objects.active = self._original_active
            
            # Update view layer
            self.context.view_layer.update()

            # Find the 3D viewport
            for area in self.context.screen.areas:
                if area.type == 'VIEW_3D':
                    for region in area.regions:
                        if region.type == 'WINDOW':
                            space_data = area.spaces.active
                            rv3d = space_data.region_3d
                            if self._original_view_rotation:
                                rv3d.view_rotation = self._original_view_rotation
                            if self._original_view_location:
                                rv3d.view_location = self._original_view_location
                            if self._original_view_distance:
                                rv3d.view_distance = self._original_view_distance
            
        except Exception as e:
            # Log but don't raise - restoration should be best effort
            print(f"Warning: Failed to fully restore state: {str(e)}")
