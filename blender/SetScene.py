
# Set Scene create and set camera, set background, set ground plane, clean scene

###############################Dependcies######################################################################################3

import bpy
import math
import numpy as np
import bmesh
from mathutils import Quaternion, Vector
from bpy_extras.object_utils import world_to_camera_view
import os
import shutil
import random
import json
import sys
filepath = bpy.data.filepath
if len(filepath)>0:
    directory = os.path.dirname(filepath)
    sys.path.append(directory)
    os.chdir(directory)
import ObjectsHandling as Objects
import RenderingAndSaving as RenderSave
#####################################################################################3


# -----------------------------
# CLEAR SCENE
# -----------------------------
def clear_scene2():
    """Reset Blender to an empty factory scene before starting a render."""
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Remove any zero-user data-blocks still sitting in memory.
    bpy.ops.outliner.orphans_purge(
        do_local_ids=True,
        do_linked_ids=True,
        do_recursive=True  # Repeat until nothing new is found.
    )
###################################################################################
def remove_all(collection):
    for block in collection:
        collection.remove(block, do_unlink=True)
#####################################################################################
def clear_scene():
    """Forcefully remove all data-blocks from memory regardless of user count or references."""

    # Override user counts so removal isn't blocked by existing references.


    remove_all(bpy.data.objects)
    remove_all(bpy.data.meshes)
    remove_all(bpy.data.materials)
    remove_all(bpy.data.images)
    remove_all(bpy.data.textures)
    remove_all(bpy.data.cameras)
    remove_all(bpy.data.lights)
    remove_all(bpy.data.curves)
    remove_all(bpy.data.node_groups)
    remove_all(bpy.data.worlds)

    # Final sweep for anything missed (e.g. data dropped to zero users by the above).
    bpy.ops.outliner.orphans_purge(do_recursive=True)
#########################################################################################
def remove_all_objects():
    remove_all(bpy.data.objects)  # Removes the objects AND unlinks them from scenes/collections
    remove_all(bpy.data.meshes)  # Mesh data-blocks are now orphaned, safe to remove cleanly
######################################################################
#######################################################################################################################
# -----------------------------
# VERSION-SAFE CYCLES HELPERS
# -----------------------------
def enable_cycles_displacement_mode(scene):
    """
    Enable Cycles experimental features when this Blender version still exposes
    them, because older versions require that mode for true displacement.
    """
    if hasattr(scene.cycles, "feature_set"):
        try:
            # Blender 5.x removed feature_set, so this is best-effort only.
            scene.cycles.feature_set = 'EXPERIMENTAL'
        except Exception:
            pass
#######################################################################################################################################
# -----------------------------
# GPU / CYCLES SETUP
# -----------------------------
def setup_cycles(cycles_samples=120):
    """Configure Cycles rendering and use the first available GPU backend."""
    scene = bpy.context.scene

    # Cycles is required for the physically based material and displacement path.
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = cycles_samples

    enable_cycles_displacement_mode(scene)

    prefs = bpy.context.preferences

    try:
        cycles_prefs = prefs.addons['cycles'].preferences
    except Exception:
        scene.cycles.device = 'CPU'
        print("Cycles preferences unavailable. Using CPU.")
        return

    success = False

    # Try vendor-specific GPU backends in a practical preference order.
    for backend in [ 'CUDA', 'HIP', 'METAL' ,'OPTIX']:
        try:
            cycles_prefs.compute_device_type = backend
            cycles_prefs.get_devices()

            # A backend can be accepted even when it has no compatible GPU.
            gpu_devices = [device for device in cycles_prefs.devices
                           if device.type == backend]
            if not gpu_devices:
                continue

            # Enable the compatible GPUs, leaving CPU rendering as a fallback.
            for device in cycles_prefs.devices:
                device.use = device.type == backend

            scene.cycles.device = 'GPU'
            success = True
            print(f"Using Cycles backend: {backend}")
            break

        except Exception as e:
            print(f"Backend {backend} unavailable: {e}")

    if not success:
        scene.cycles.device = 'CPU'
        print("No GPU backend available. Using CPU.")
##############################################################

# Add  multiple point lights to scene

##############################################################
def add_random_point_light(box_min = (-9, -9, -9),box_max = (9, 9, 9),intensity_min=20000,intensity_max=400000):
     print("Adding point light")
     (x1, y1, z1) = box_min
     (x2, y2, z2) = box_max
     assert (x1<=x2 and y1<=y2 and z1<=z2)
     min_dist = min(x2-x1,y2-y1,z2-z1)    
     # center only relevant for spot light
     (c1,c2,c3) = ((x1+x2)/2, (y1+y2)/2, (z1+z2)/2)
     (d1,d2,d3) = ((x2-x1)*.05,(y2-y1)*.05,(z2-z1)*.05)
#-------Delete existing light sources-------------------------------------------------------- 
     print("adding light source")
     bpy.ops.object.select_by_type(type='LIGHT')
     bpy.ops.object.delete()

     while(True):
        #---------Select random position------------------------------------------------- 
        x = random.uniform(x1, x2)
        y = random.uniform(y1, y2)
        z = random.uniform(z1, z2)

        
        # Random intensity
        intensity = random.uniform(intensity_min, intensity_max)
        radius = 0.0
        # Random size (radius)
        if random.random() > 0.5: 
             radius = random.uniform(0, min_dist/10)
             if random.random() <0.2:
                    radius = random.uniform(0, 3)
        # Random rotation (direction
        
      #  size = random.uniform(size_min, size_max)
        # source type
        if np.random.rand()<0.5:
            ptype='POINT'
        else:
            ptype='SPOT'
        
        # Directopm    
        direction = None
        
        # Create a new point light
        bpy.ops.object.light_add(type=ptype, radius=radius, align='WORLD', location=(x,y,z))
        new_light = bpy.context.active_object
        
        if (ptype=='SPOT'):
             # add 5% noise to not always directly look at center of BB
             (n1,n2,n3) = (random.uniform(-d1,d1), random.uniform(-d2,d2), random.uniform(-d3,d3))
             (p1,p2,p3) = (c1+n1,c2+n2,c3+n3)
         # Set the light direction
             new_light.rotation_euler = (p1,p2,p3)
             if np.random.rand()<0.4:
                      new_light.rotation_euler = [random.uniform(-3.14159, 3.14159) for _ in range(3)]
             new_light.data.spot_size=radius
        
        # Set the light intensity
        new_light.data.energy = intensity
        if np.random.rand()<0.5: break
     print("done adding light source")


## Add new random lights
#for _ in range(num_lights):
#    add_random_point_light()

########################################################################################################################################
# -----------------------------
# CAMERA SETUP
# -----------------------------
def _randomize_camera_intrinsics(cam_data, randomize=True):
    """Randomize practical perspective camera parameters used for framing."""
    cam_data.type = 'PERSP'

    if not randomize:
        # Stable fallback matches a common full-frame still-camera setup.
        cam_data.lens = 50.0
        cam_data.sensor_width = 36.0
        cam_data.sensor_height = 24.0
        cam_data.sensor_fit = 'AUTO'
        cam_data.shift_x = 0.0
        cam_data.shift_y = 0.0
        cam_data.clip_start = 0.1
        cam_data.clip_end = 1000.0
        return

    # Vary both focal length and sensor geometry so perspective changes materially.
    cam_data.lens = random.uniform(18.0, 120.0)
    cam_data.sensor_width = random.uniform(24.0, 50.0)
    cam_data.sensor_height = random.uniform(18.0, 36.0)
    cam_data.sensor_fit = random.choice(['AUTO', 'HORIZONTAL', 'VERTICAL'])
    # Shift is solved later from the projected bbox, so start from a neutral center.
    cam_data.shift_x = 0.0
    cam_data.shift_y = 0.0
    cam_data.clip_start = random.uniform(0.01, 0.15)
    cam_data.clip_end = random.uniform(80.0, 400.0)
#####################################################################################################################################
def _get_object_bbox_points(obj):
    # Use the evaluated world-space bbox so camera fitting sees final object placement.
    bpy.context.view_layer.update()
    return [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
#####################################################################################################################################
def _get_bbox_center_and_radius(bbox_points):
    center = sum(bbox_points, Vector()) / len(bbox_points)
    # Radius is only a starting estimate for camera distance; projection refines it later.
    radius = max((point - center).length for point in bbox_points)
    return center, max(radius, 1e-4)
#####################################################################################################################################
def _sample_camera_direction(randomize):
    if not randomize:
        return Vector((0.0, 1.0, 0.0))

    # Sample camera position on a hemisphere so views can come from any side above ground.
    azimuth = random.uniform(0.0, math.tau)
    elevation = random.uniform(math.radians(5.0), math.radians(85.0))
    planar = math.cos(elevation)

    return Vector((
        math.cos(azimuth) * planar,
        math.sin(azimuth) * planar,
        math.sin(elevation)
    )).normalized()
#####################################################################################################################################
def _set_camera_pose(cam, target, direction, distance, roll=0.0):
    cam.location = target + direction * distance

    # Blender cameras look down -Z, so we build a tracking rotation toward the target.
    look_direction = (target - cam.location).normalized()
    rotation = look_direction.to_track_quat('-Z', 'Y')

    # Roll adds image-plane variation without changing what the camera looks at.
    if abs(roll) > 1e-8:
        rotation = Quaternion(look_direction, roll) @ rotation

    cam.rotation_euler = rotation.to_euler()
#####################################################################################################################################
def _project_bbox_to_camera(scene, cam, bbox_points):
    bpy.context.view_layer.update()

    projected = [world_to_camera_view(scene, cam, point) for point in bbox_points]
    # Abort candidates that push any bbox corner behind the camera or into invalid math.
    if any((not math.isfinite(point.x)) or (not math.isfinite(point.y)) or point.z <= 0.0 for point in projected):
        return None

    xs = [point.x for point in projected]
    ys = [point.y for point in projected]

    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_y": min(ys),
        "max_y": max(ys),
        "width": max(xs) - min(xs),
        "height": max(ys) - min(ys),
        "center_x": (max(xs) + min(xs)) * 0.5,
        "center_y": (max(ys) + min(ys)) * 0.5,
        "coverage": max(max(xs) - min(xs), max(ys) - min(ys)),
    }
#####################################################################################################################################
def _fit_camera_distance(scene, cam, target, direction, roll, distance, bbox_points, target_coverage):
    """Iteratively move camera forward/backward until projected coverage matches target."""
    for _ in range(6):
        _set_camera_pose(cam, target, direction, distance, roll=roll)
        metrics = _project_bbox_to_camera(scene, cam, bbox_points)

        if metrics is None or metrics["coverage"] <= 1e-6:
            return distance, None

        # Coverage scales approximately inversely with distance, so a ratio update converges fast.
        scale = metrics["coverage"] / target_coverage
        if abs(scale - 1.0) < 0.02:
            return distance, metrics

        distance *= max(scale, 0.25)

    _set_camera_pose(cam, target, direction, distance, roll=roll)
    return distance, _project_bbox_to_camera(scene, cam, bbox_points)
#####################################################################################################################################
def _shift_camera_to_target(scene, cam, bbox_points, target_center_x, target_center_y):
    """Adjust camera shift so the object lands at the desired image location."""
    for _ in range(3):
        metrics = _project_bbox_to_camera(scene, cam, bbox_points)
        if metrics is None:
            return None

        # Solve shift_x and shift_y independently against projected bbox center.
        for attr, metric_key, target_value in (
            ("shift_x", "center_x", target_center_x),
            ("shift_y", "center_y", target_center_y),
        ):
            current_value = metrics[metric_key]
            if abs(current_value - target_value) < 0.003:
                continue

            original = getattr(cam.data, attr)
            epsilon = 0.02
            setattr(cam.data, attr, original + epsilon)
            shifted_metrics = _project_bbox_to_camera(scene, cam, bbox_points)
            setattr(cam.data, attr, original)

            if shifted_metrics is None:
                continue

            # Approximate local sensitivity d(center)/d(shift) with a finite difference step.
            derivative = (shifted_metrics[metric_key] - current_value) / epsilon
            if abs(derivative) < 1e-6:
                continue

            # Clamp to a practical range because extreme shift values become unstable quickly.
            updated = original + (target_value - current_value) / derivative
            setattr(cam.data, attr, max(min(updated, 2.0), -2.0))

    return _project_bbox_to_camera(scene, cam, bbox_points)
#####################################################################################################################################
def _sample_legacy_camera_settings():
    """Randomize camera intrinsics for the legacy SetCamera/ChangeCamera path."""
    return {
        "lens": random.uniform(18.0, 120.0),
        "shift_x": random.uniform(-0.85, 0.85),
        "shift_y": random.uniform(-0.85, 0.85),
        "sensor_width": random.uniform(24.0, 50.0),
        "sensor_height": random.uniform(18.0, 36.0),
        "sensor_fit": random.choice(['AUTO', 'HORIZONTAL', 'VERTICAL']),
        "clip_start": random.uniform(0.01, 0.15),
        "clip_end": random.uniform(80.0, 400.0),
    }
#####################################################################################################################################
def _apply_camera_data_settings(cam, sensor_width=None, sensor_height=None, sensor_fit=None, clip_start=None, clip_end=None):
    # Legacy helpers still call SetCamera/ChangeCamera, so apply optional intrinsics here.
    if sensor_width is not None:
        cam.data.sensor_width = sensor_width
    if sensor_height is not None:
        cam.data.sensor_height = sensor_height
    if sensor_fit is not None:
        cam.data.sensor_fit = sensor_fit
    if clip_start is not None:
        cam.data.clip_start = clip_start
    if clip_end is not None:
        cam.data.clip_end = clip_end
#####################################################################################################################################
def _copy_camera_intrinsics(cam_data):
    return {
        "lens": cam_data.lens,
        "sensor_width": cam_data.sensor_width,
        "sensor_height": cam_data.sensor_height,
        "sensor_fit": cam_data.sensor_fit,
        "shift_x": cam_data.shift_x,
        "shift_y": cam_data.shift_y,
        "clip_start": cam_data.clip_start,
        "clip_end": cam_data.clip_end,
    }
#####################################################################################################################################
def _restore_camera_intrinsics(cam_data, settings):
    cam_data.lens = settings["lens"]
    cam_data.sensor_width = settings["sensor_width"]
    cam_data.sensor_height = settings["sensor_height"]
    cam_data.sensor_fit = settings["sensor_fit"]
    cam_data.shift_x = settings["shift_x"]
    cam_data.shift_y = settings["shift_y"]
    cam_data.clip_start = settings["clip_start"]
    cam_data.clip_end = settings["clip_end"]
#####################################################################################################################################
def frame_camera(
    obj,
    margin=1.3,
    randomize=True,
    min_frame_coverage=0.2,
    max_frame_coverage=1.2,
    max_outside_image=0.2,
    max_attempts=40
):

    print("Create a randomized camera so object size/location vary while staying near frame.")
    scene = bpy.context.scene

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)

    scene.camera = cam

    bbox_points = _get_object_bbox_points(obj)
    center, radius = _get_bbox_center_and_radius(bbox_points)

    # Keep a simple deterministic fallback in case no random sample satisfies the constraints.

    fallback_target_coverage = max( max_frame_coverage, min_frame_coverage)
    best_metrics = None
    best_distance = None
    best_direction = None
    best_roll = 0.0
    best_intrinsics = None

    for _ in range(max_attempts):
        _randomize_camera_intrinsics(cam.data, randomize=randomize)

        # First pick the desired apparent object size, then solve distance to hit it.
        target_coverage = random.uniform(min_frame_coverage, max_frame_coverage) if randomize else fallback_target_coverage
        direction = _sample_camera_direction(randomize=randomize)
        roll = random.uniform(-math.pi, math.pi) if randomize else 0.0

        # Use the tighter FOV axis as the initial distance estimate so the object fits both axes.
        min_half_tan = max(min(
            math.tan(cam.data.angle_x / 2.0),
            math.tan(cam.data.angle_y / 2.0)
        ), 1e-6)

        distance = radius / (target_coverage * min_half_tan)
        distance, metrics = _fit_camera_distance(
            scene=scene,
            cam=cam,
            target=center,
            direction=direction,
            roll=roll,
            distance=distance,
            bbox_points=bbox_points,
            target_coverage=target_coverage
        )

        if metrics is None:
            continue

        # Choose a screen-space center that keeps the whole bbox within the allowed overflow band.
        center_x_min = -max_outside_image + metrics["width"] * 0.5
        center_x_max = 1.0 + max_outside_image - metrics["width"] * 0.5
        center_y_min = -max_outside_image + metrics["height"] * 0.5
        center_y_max = 1.0 + max_outside_image - metrics["height"] * 0.5

        if center_x_min > center_x_max or center_y_min > center_y_max:
            continue

        target_center_x = random.uniform(center_x_min, center_x_max) if randomize else 0.5
        target_center_y = random.uniform(center_y_min, center_y_max) if randomize else 0.5
        metrics = _shift_camera_to_target(scene, cam, bbox_points, target_center_x, target_center_y)

        if metrics is None:
            continue

        if (
            min_frame_coverage <= metrics["coverage"] <= max_frame_coverage
            and metrics["min_x"] >= -max_outside_image
            and metrics["max_x"] <= 1.0 + max_outside_image
            and metrics["min_y"] >= -max_outside_image
            and metrics["max_y"] <= 1.0 + max_outside_image
        ):
            # Return immediately once the sample satisfies both size and position constraints.
            return cam

        # If no perfect sample is found, keep the closest one rather than discarding all progress.
        if best_metrics is None or abs(metrics["coverage"] - target_coverage) < abs(best_metrics["coverage"] - target_coverage):
            best_metrics = metrics
            best_distance = distance
            best_direction = direction.copy()
            best_roll = roll
            best_intrinsics = _copy_camera_intrinsics(cam.data)

    if best_intrinsics is not None:
        # Restore the best near-miss so callers still get a varied view instead of a generic fallback.
        _restore_camera_intrinsics(cam.data, best_intrinsics)
        _set_camera_pose(cam, center, best_direction, best_distance, roll=best_roll)
    else:
        _randomize_camera_intrinsics(cam.data, randomize=False)



    return cam

#################################################################################################################################
# -----------------------------
# HDRI SETUP
# -----------------------------
def setup_hdri(
    hdri_file,
    black_background=False,
    background_color=(0.0, 0.0, 0.0, 1.0),
    hdri_strength=1.0
):
    """
    Build the world shader so the HDRI lights the scene and can optionally be
    hidden from direct camera rays behind a solid background color.
    """
    print("Replacing HDRI")
    # Replace the scene world with a node-based HDRI world for this render.
    world = bpy.data.worlds.new("HDRI_World")
    bpy.context.scene.world = world

    world.use_nodes = True

    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputWorld")

    # HDRI lighting branch
    env = nodes.new("ShaderNodeTexEnvironment")
    env.name = "Environment Texture"
    env.label = "Environment Texture"
    env.image = bpy.data.images.load(hdri_file)

    texcoord = nodes.new("ShaderNodeTexCoord")
    texcoord.name = "Texture Coordinate"
    texcoord.label = "Texture Coordinate"

    mapping = nodes.new("ShaderNodeMapping")
    mapping.name = "Mapping"
    mapping.label = "Mapping"

    hdri_bg = nodes.new("ShaderNodeBackground")
    hdri_bg.inputs["Strength"].default_value = hdri_strength

    links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    links.new(env.outputs["Color"], hdri_bg.inputs["Color"])

    if not black_background:
        links.new(hdri_bg.outputs["Background"], output.inputs["Surface"])
        return

    # Camera-visible branch uses a flat color while non-camera rays keep the HDRI.
    black_bg = nodes.new("ShaderNodeBackground")
    black_bg.inputs["Color"].default_value = background_color
    black_bg.inputs["Strength"].default_value = 1.0

    # Light Path controls what camera sees vs what lights scene
    light_path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")

    # Is Camera Ray = 1 for camera-visible background
    links.new(light_path.outputs["Is Camera Ray"], mix.inputs["Fac"])

    # Shader 1: HDRI lighting for non-camera rays
    links.new(hdri_bg.outputs["Background"], mix.inputs[1])

    # Shader 2: black background for camera rays
    links.new(black_bg.outputs["Background"], mix.inputs[2])

    links.new(mix.outputs["Shader"], output.inputs["Surface"])

#####################################################################################################################################

###############################################################################################################################

##==============Clean secene remove  all objects currently on the schen============================================

###############################################################################################################################

def CleanScene():
    print("cleaning scene")
    # Clear existing lights in the scene
    bpy.ops.object.select_by_type(type='LIGHT')
    bpy.ops.object.delete()

    for bpy_data_iter in (
            bpy.data.objects,
            bpy.data.meshes,
            bpy.data.cameras,
    ):
        for id_data in bpy_data_iter:
            bpy_data_iter.remove(id_data)
    print("=================Cleaning scene deleting all objects==================================")     
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    allMeshes=[]
    for mes in bpy.data.meshes:
       allMeshes.append(mes)
       print("Deleting Mesh:")
       print(mes)
    for mes in allMeshes:
        bpy.data.meshes.remove(mes)
    ####bpy.ops.outliner.orphans_purge(num_deleted=630, do_local_ids=True, do_linked_ids=True, do_recursive=True)
    print("Done cleaning")

################################################################################################################################3


#            Randomize Background

##################################
###################################################################################################3
# def RandomizeBackground():
#
#
# #---------------------------Set uniform or hdri background--------------------------------------------
#
#     bpy.data.worlds["World"].node_tree.nodes["Mix Shader.001"].inputs[0].default_value = 1
#
# #----------------------Set Background intensity---------------------------------------------------------
#     if np.random.rand()<0.5:
#           bpy.data.worlds["World"].node_tree.nodes["Background.001"].inputs[1].default_value = 1+np.random.rand()*1.5
#     else:
#          bpy.data.worlds["World"].node_tree.nodes["Background.001"].inputs[1].default_value = 1
#
#
#
# #--------------Rotation-----------------------------------------------
#     bpy.data.worlds["World"].node_tree.nodes["Mapping"].inputs[2].default_value=(0,3.14,0)# Rotating
#     bpy.data.worlds["World"].node_tree.nodes["Mapping"].inputs[2].default_value[2] = np.random.rand()*6.28
#     if np.random.rand()<0.50:
#        bpy.data.worlds["World"].node_tree.nodes["Mapping"].inputs[2].default_value[0] = +(np.random.rand()/4-1/8)*6.28
#        bpy.data.worlds["World"].node_tree.nodes["Mapping"].inputs[2].default_value[1] = +(np.random.rand()/4-1/8)*6.28
#
#     bpy.data.worlds["World"].node_tree.nodes["Mapping"].inputs[3].default_value=(1,1,1)

#################################################################################################################################3


#            Set random rotate background


#####################################################################################################################################3
def _get_first_node_by_type(nodes, bl_idname):
    for node in nodes:
        if node.bl_idname == bl_idname:
            return node
    return None


def _ensure_world_mapping(world):
    if world is None:
        raise RuntimeError("No scene world found. Call setup_hdri() before RandomRotateBackground().")

    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links

    env = nodes.get("Environment Texture") or _get_first_node_by_type(nodes, "ShaderNodeTexEnvironment")
    if env is None:
        raise RuntimeError("No HDRI environment texture found. Call setup_hdri() before RandomRotateBackground().")

    mapping = nodes.get("Mapping") or _get_first_node_by_type(nodes, "ShaderNodeMapping")
    if mapping is None:
        mapping = nodes.new("ShaderNodeMapping")
        mapping.name = "Mapping"
        mapping.label = "Mapping"

    texcoord = nodes.get("Texture Coordinate") or _get_first_node_by_type(nodes, "ShaderNodeTexCoord")
    if texcoord is None:
        texcoord = nodes.new("ShaderNodeTexCoord")
        texcoord.name = "Texture Coordinate"
        texcoord.label = "Texture Coordinate"

    if not mapping.inputs["Vector"].links:
        links.new(texcoord.outputs["Generated"], mapping.inputs["Vector"])

    if not env.inputs["Vector"].links:
        links.new(mapping.outputs["Vector"], env.inputs["Vector"])

    return mapping


def RandomRotateBackground():
    print("Rotating Background")
    mapping = _ensure_world_mapping(bpy.context.scene.world)
    rotation = mapping.inputs["Rotation"].default_value
    rotation[2] = random.uniform(0.0, math.tau)
    rotation[0] = random.uniform(-math.pi / 4.0, math.pi / 4.0)
    rotation[1] = random.uniform(-math.pi / 4.0, math.pi / 4.0)
    return tuple(rotation)



#############################################################################################################

#                    Create ground plane 

####################Add Ground/floor Plane######################################################################################
def AddGroundPlane(name="Ground",x0=0,y0=0,z0=0,sx=10,sy=10): # sz x0,y0 are cordinates sx,sy are scale
    print("================= Creating Ground Plane "+name+"=========================================================")
    bpy.ops.mesh.primitive_plane_add(size=2, enter_editmode=False,scale=(sx,sy,0), location=(x0, y0, z0))
    bpy.context.object.location[0] = x0
    bpy.context.object.location[1] = y0
    bpy.context.object.location[2] = z0

    bpy.context.object.scale[0] = sx*(np.random.rand()*4+2)
    bpy.context.object.scale[1] = sy*(np.random.rand()*4+2)
    bpy.context.object.rotation_euler[2] = np.random.rand()*3.144

    OriginName=bpy.context.object.name
    bpy.context.object.name = name
    bpy.data.meshes[OriginName].name = name
    bpy.context.object.cycles.use_adaptive_subdivision = True# Allow bumpiness only work at experimental setting optional
    bpy.ops.object.modifier_add(type='SOLIDIFY')

    return bpy.context.object.scale[0], bpy.context.object.scale[1]
    
##############################################################################################################################

#                   Write camera parameters to dicitonary (for saving to file)

##############################################################################################################################   
def CameraParamtersToDictionary():
   # https://mcarletti.github.io/articles/blenderintrinsicparams/
   #https://www.rojtberg.net/1601/from-blender-to-opencv-camera-and-back/
    dic={}
    dic['name']=bpy.context.object.name #= name    
    dic['Focal Length']=bpy.context.object.data.lens #= lens
    dic['Location']=bpy.context.scene.camera.location[:]#=location
    dic['Rotation']=bpy.context.scene.camera.rotation_euler[:]#=rotation
    dic['Perseption']=bpy.context.scene.camera.data.type #= 'PERSP'
    dic['shift_x']=bpy.context.scene.camera.data.shift_x#=shift_x
    dic['shift_y']=bpy.context.scene.camera.data.shift_y#=shift_y
    dic['sensor_width']=bpy.context.object.data.sensor_width 
    dic['sensor_height']=bpy.context.object.data.sensor_height
    dic['sensor_fit']=bpy.context.object.data.sensor_fit
    dic['resolution_y']=bpy.context.scene.render.resolution_y 
    dic['resolution_x']=bpy.context.scene.render.resolution_x 
    dic['pixel_aspect_x']=bpy.context.scene.render.pixel_aspect_x
    dic['pixel_aspect_y']=bpy.context.scene.render.pixel_aspect_y  
    dic['resolution_percentage']=bpy.context.scene.render.resolution_percentage
    dic['scale']=bpy.context.object.scale[:]

    return dic

        
##############################################################################################################################

#                   Add Camera to scene

##############################################################################################################################   
def SetCamera(
    name="Camera",
    lens=32,
    location=(0,0,0),
    rotation=(0, 0, 0),
    shift_x=0,
    shift_y=0,
    sensor_width=None,
    sensor_height=None,
    sensor_fit=None,
    clip_start=None,
    clip_end=None
):
    
    #=================Set Camera================================
    
    bpy.ops.object.camera_add(enter_editmode=False, align='VIEW', location=location, rotation=rotation)
    bpy.context.object.name = name    
    bpy.context.object.data.lens = lens

    bpy.context.scene.camera = bpy.context.object
    bpy.context.scene.camera.location=location
    bpy.context.scene.camera.rotation_euler=rotation
    bpy.context.scene.camera.data.type = 'PERSP'
    bpy.context.scene.camera.data.shift_x=shift_x
    bpy.context.scene.camera.data.shift_y=shift_y
    _apply_camera_data_settings(
        bpy.context.scene.camera,
        sensor_width=sensor_width,
        sensor_height=sensor_height,
        sensor_fit=sensor_fit,
        clip_start=clip_start,
        clip_end=clip_end
    )

##############################################################################
   
#    Change Camera properties location and angle

########################################################################################
def ChangeCamera(
    name="Camera",
    lens=32,
    location=(0,0,0),
    rotation=(0, 0, 0),
    shift_x=0,
    shift_y=0,
    sensor_width=None,
    sensor_height=None,
    sensor_fit=None,
    clip_start=None,
    clip_end=None
):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.data.objects[name].select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[name] 
    
    bpy.context.object.data.lens = lens
    bpy.context.scene.camera = bpy.context.object
    bpy.context.scene.camera.location=location
    bpy.context.scene.camera.rotation_euler=rotation
    bpy.context.scene.camera.data.type = 'PERSP'
    bpy.context.scene.camera.data.shift_x=shift_x
    bpy.context.scene.camera.data.shift_y=shift_y
    _apply_camera_data_settings(
        bpy.context.scene.camera,
        sensor_width=sensor_width,
        sensor_height=sensor_height,
        sensor_fit=sensor_fit,
        clip_start=clip_start,
        clip_end=clip_end
    )
########################################################################################################

# Randomly set camera position (so it will look at the vessel)

#################################################################
def RandomlySetCameraPos(name,VesWidth,VesHeight):
     print("Randomly set camera position")
     MinDist=np.max([VesWidth,VesHeight])
     R=np.random.uniform(MinDist*1.5, MinDist*7.0)
     print('R='+str(R)+"  MinDist="+str(MinDist))

     azimuth = random.uniform(-math.pi, math.pi)
     elevation = random.uniform(math.radians(5.0), math.radians(85.0))
     planar = math.cos(elevation)

     target = Vector((
         random.uniform(-0.25, 0.25) * VesWidth,
         random.uniform(-0.25, 0.25) * VesWidth,
         random.uniform(0.0, 0.5) * VesHeight
     ))

     location = Vector((
         math.cos(azimuth) * planar * R,
         math.sin(azimuth) * planar * R,
         math.sin(elevation) * R + random.uniform(-0.1, 0.6) * VesHeight
     ))

     roll = random.uniform(-math.pi, math.pi)
     rotation = ((target - location).normalized().to_track_quat('-Z', 'Y'))
     rotation = (Quaternion((target - location).normalized(), roll) @ rotation).to_euler()

     settings = _sample_legacy_camera_settings()
     SetCamera(
         name=name,
         lens=settings["lens"],
         location=location,
         rotation=rotation,
         shift_x=settings["shift_x"],
         shift_y=settings["shift_y"],
         sensor_width=settings["sensor_width"],
         sensor_height=settings["sensor_height"],
         sensor_fit=settings["sensor_fit"],
         clip_start=settings["clip_start"],
         clip_end=settings["clip_end"]
     )
########################################################################################################

# Randomly set camera position (so it will look at the vessel)

#################################################################
def RandomlyChangeCameraPos(name,VesWidth,VesHeight):
     print("Randomly set camera position")
     MinDist=np.max([VesWidth,VesHeight])
     R=np.random.uniform(MinDist*1.5, MinDist*8.0)
     print('R='+str(R)+"  MinDist="+str(MinDist))

     azimuth = random.uniform(-math.pi, math.pi)
     elevation = random.uniform(math.radians(5.0), math.radians(85.0))
     planar = math.cos(elevation)

     target = Vector((
         random.uniform(-0.25, 0.25) * VesWidth,
         random.uniform(-0.25, 0.25) * VesWidth,
         random.uniform(0.0, 0.5) * VesHeight
     ))

     location = Vector((
         math.cos(azimuth) * planar * R,
         math.sin(azimuth) * planar * R,
         math.sin(elevation) * R + random.uniform(-0.1, 0.6) * VesHeight
     ))

     roll = random.uniform(-math.pi, math.pi)
     rotation = ((target - location).normalized().to_track_quat('-Z', 'Y'))
     rotation = (Quaternion((target - location).normalized(), roll) @ rotation).to_euler()

     settings = _sample_legacy_camera_settings()
     ChangeCamera(
         name=name,
         lens=settings["lens"],
         location=location,
         rotation=rotation,
         shift_x=settings["shift_x"],
         shift_y=settings["shift_y"],
         sensor_width=settings["sensor_width"],
         sensor_height=settings["sensor_height"],
         sensor_fit=settings["sensor_fit"],
         clip_start=settings["clip_start"],
         clip_end=settings["clip_end"]
     )
     
     
