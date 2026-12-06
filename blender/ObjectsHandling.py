# Handling objects Loading resizing and positioning of objects  
###############################Dependcies######################################################################################3
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import bpy
import math
import numpy as np
import bmesh
import os
import shutil
import random
import json
import sys
filepath = bpy.data.filepath
directory = os.path.dirname(filepath)
if len(filepath) > 0:
    sys.path.append(directory)
    os.chdir(directory)
import MaterialMaker
#####################################################################################3

###################################################################################################################################
def load_object(object_path, xyz=[0,0,0], RadScale =None,rotation=[],use_subsurface_division=False):  #
    # ===========================load object file============================
    print("============Importing object ", object_path, "=================")
    NameList = [] # list already existing objects
    for ob in bpy.data.objects: NameList.append(ob.name)
    if ".dae" in object_path[-5:]:
        bpy.ops.wm.collada_import(filepath=object_path)
    elif ".fbx" in object_path[-5:]:
        bpy.ops.import_scene.fbx(filepath=object_path)
    elif ".obj" in object_path[-5:]:
        bpy.ops.import_scene.obj(filepath=object_path)
    elif (".gltf" in object_path[-6:]) or (".glb" in object_path[-5:]):
        bpy.ops.import_scene.gltf(filepath=object_path)
    Name = ""
    # =============Delete none mesh object that was loaded=================================================
    bpy.ops.object.select_all(action="DESELECT")
    for ob1 in bpy.data.objects:
        ob1.select_set(False)
        if (ob1.name not in NameList) and (ob1.type != 'MESH'):
            ob1.select_set(True)

    bpy.ops.object.delete()

    # =====================Merge all objects that was loaded into one object==================================================
    for ob1 in bpy.data.objects:
        ob1.select_set(False)
        if (ob1.name not in NameList) and (ob1.type == 'MESH'):
            ob1.select_set(True)
            bpy.context.view_layer.objects.active = ob1
            Name = ob1.name

    bpy.ops.object.join()
    ###=============================Find center radius and height======================================.
    obj = bpy.data.objects[Name]

    #    Obj.scale=(0,0,0)

    bx = []
    by = []
    bz = []

    for ff, vr in enumerate(obj.bound_box):
        bx.append(vr[0])
        by.append(vr[1])
        bz.append(vr[2])

    # bpy.ops.mesh.primitive_cube_add(enter_editmode=False, align='WORLD', location=(vr[0]*0.3,vr[1]*0.3,vr[2]*0.3), scale=(10, 10, 10))

    rz = max(bz) - min(bz)
    ry = max(by) - min(by)
    rx = max(bx) - min(bx)
    cz = sum(bz) / len(bz)
    cy = sum(by) / len(by)
    cx = sum(bx) / len(bx)
    # if ry>rx: r=ry
    r = np.max([rx, ry, rz])

    obj.rotation_euler = (0, 0, 0)
    # ===================Set object center to object center of mass====================================
    # store the location of current 3d cursor
    saved_location = bpy.context.scene.cursor.location  # returns a vector

    # give 3dcursor new coordinates
    bpy.context.scene.cursor.location = (cx, cy, cz)

    # set the origin on the current object to the 3dcursor location
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

    # set 3dcursor location back to the stored location
    bpy.context.scene.cursor.location = saved_location

    # bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=ry*2, enter_editmode=False, location=(cx, cz,cy))
    ##################Scale object to feet inside the cylinder################################
    if RadScale is not None and RadScale > 0:
        Rat = RadScale / r  # np.min([CR/r,CH/rz])#*(1-0.8*np.random.rand()**2)
        obj.scale = (Rat, Rat, Rat)
        obj.location = (xyz[0], xyz[1], xyz[2] + r * Rat / 2 * np.random.rand())  # (-cx*Rat,-cy*Rat,-cz*Rat)
    else:
        obj.location = (xyz[0], xyz[1], xyz[2])
    #    Obj.rotation_euler=(np.random.rand()*6.28,np.random.rand()*6.28,np.random.rand()*6.28)

    # ======================Apply  rotation======================
    # Blender stores rotation internally in radians
    if rotation is not None and len(rotation) >= 3:
        obj.rotation_euler = (
            rotation[0],
            rotation[1],
            rotation[2]
        )
    else:  # apply random rotation
        obj.rotation_euler = (
            np.random.rand() * 6.2831853,
            np.random.rand() * 6.2831853,
            np.random.rand() * 6.2831853
        )
    
    #===================Add sub surface division for displacement help for displacement but dramatically slow down=============================================
    if use_subsurface_division:
#         # Displacement maps physically move vertices along their normals.
#         # A low-poly mesh has too few vertices to show any detail, so we
#         # subdivide first to give the height map enough geometry to work with.
         sub = obj.modifiers.new(
             name="Real_Displacement_Subdivision",
             type='SUBSURF'
         )

         sub.subdivision_type = 'CATMULL_CLARK'  # Standard smoothing algorithm.
         sub.levels = 2  # Viewport: 16× original face count (keeps it fast).
         sub.render_levels = 5  # Render: 1024× original face count (full detail).

         # Adaptive subdivision is a Cycles-only feature that adjusts density based
         # on camera distance, avoiding wasted geometry on distant surfaces.
         if hasattr(sub, "use_adaptive_subdivision"):
             try:
                 sub.use_adaptive_subdivision = True
                 print("Adaptive subdivision enabled.")
             except Exception:
                 # Falls back silently if the render engine doesn't support it (e.g. EEVEE).
                 print("Adaptive subdivision unavailable. Using regular subdivision.")
         else:
             print("Adaptive subdivision property unavailable. Using regular subdivision.")

    return obj
#############################################################################################################
def random_rotate_object(obj):
    for i in range(3):
        bpy.context.object.rotation_quaternion[i] = np.random.rand() * 6.2831853
################################################################################################################################
# -----------------------------
# NORMALIZE OBJECT
# -----------------------------
def normalize_object(obj, target_size=1.0):
    """Scale an object to fit target_size and move its bounding-box center to the origin."""
    bpy.context.view_layer.update()

    # Convert local bounding-box corners into world space before measuring size.
    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]

    min_corner = Vector((
        min(v.x for v in bbox),
        min(v.y for v in bbox),
        min(v.z for v in bbox)
    ))

    max_corner = Vector((
        max(v.x for v in bbox),
        max(v.y for v in bbox),
        max(v.z for v in bbox)
    ))

    size = max_corner - min_corner
    max_dim = max(size.x, size.y, size.z)

    if max_dim == 0:
        return

    obj.scale *= target_size / max_dim

    bpy.context.view_layer.update()

    # Recalculate after scaling, then translate so camera framing is stable.
    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    center = sum(bbox, Vector()) / 8.0

    obj.location -= center

########################################################################################################################################


##########################################################################################

# Merge List of objects into one object

###########################################################################################
def  MergeObjects(ObjectNames,FinalName):
    bpy.ops.object.select_all(action="DESELECT")
    Name="NO_OBJECTS"
    for ob1  in bpy.data.objects:
        ob1.select_set(False)
        if (ob1.name in ObjectNames) and  (ob1.type == 'MESH'):
                 ob1.select_set(True)    
                 bpy.context.view_layer.objects.active = ob1
                 Name=ob1.name
    if Name!="NO_OBJECTS":
        bpy.ops.object.join()
        bpy.data.objects[Name].name=FinalName
        return [FinalName] # list have objects inside
    else: 
        return []  # list is empty



########################################################################################

################################################################################################

# Set NumObject random object to scene avoiding
###################################################################################################
def _resolve_camera(cam):
    if cam is None:
        return bpy.context.scene.camera
    if isinstance(cam, str):
        return bpy.data.objects.get(cam)
    return cam


def _bbox_world_points(obj):
    bpy.context.view_layer.update()
    return [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]


def _bbox_center(points):
    return sum(points, Vector()) / len(points)


def _object_world_size(obj):
    points = _bbox_world_points(obj)
    min_corner = Vector((
        min(point.x for point in points),
        min(point.y for point in points),
        min(point.z for point in points)
    ))
    max_corner = Vector((
        max(point.x for point in points),
        max(point.y for point in points),
        max(point.z for point in points)
    ))
    size = max_corner - min_corner
    return max(size.x, size.y, size.z)


def add_plane(obj, mat_set_dic):
    if obj is None:
        raise ValueError("obj must not be None")
    if not mat_set_dic:
        raise ValueError("mat_set_dic must contain at least one material set")

    pbr_dirs = []
    for mat_set in mat_set_dic.values():
        if not mat_set:
            continue
        pbr_dirs.extend(mat_set.values())

    if not pbr_dirs:
        raise ValueError("mat_set_dic does not contain any PBR folders")

    pbr_dir = random.choice(pbr_dirs)

    points = _bbox_world_points(obj)
    min_corner = Vector((
        min(point.x for point in points),
        min(point.y for point in points),
        min(point.z for point in points)
    ))
    max_corner = Vector((
        max(point.x for point in points),
        max(point.y for point in points),
        max(point.z for point in points)
    ))
    center = _bbox_center(points)
    size = max_corner - min_corner
    base_size = max(size.x, size.y, size.z)
    plane_size = base_size * random.uniform(2.0, 8.0)
    plane_z = min_corner.z - max(base_size * 0.001, 0.001)

    bpy.ops.mesh.primitive_plane_add(
        size=2,
        enter_editmode=False,
        align='WORLD',
        location=(center.x, center.y, plane_z)
    )
    plane = bpy.context.object
    plane.name = "GroundPlane"
    plane.scale = (plane_size * 0.5, plane_size * 0.5, 1.0)
    plane.rotation_euler[2] = random.uniform(0.0, math.tau)

    mat = MaterialMaker.create_pbr_material(
        pbr_dir=pbr_dir,
        use_displacement=False
    )
    MaterialMaker.apply_material(plane, mat)
    MaterialMaker.change_mapping(mat, mapping_type="uv", mapping_object=plane)
    MaterialMaker.randomize_translate(mat)
    MaterialMaker.randomize_rotate(mat)
    MaterialMaker.randomize_scale(mat)

    return plane


def _camera_depth(cam, world_point):
    local_point = cam.matrix_world.inverted() @ world_point
    return max(-local_point.z, cam.data.clip_start * 2.0)


def _camera_frame_world_point(scene, cam, frame_x, frame_y, depth):
    frame = cam.data.view_frame(scene=scene)
    left = min(point.x for point in frame)
    right = max(point.x for point in frame)
    bottom = min(point.y for point in frame)
    top = max(point.y for point in frame)
    frame_z = sum(point.z for point in frame) / len(frame)

    local_x = left + frame_x * (right - left)
    local_y = bottom + frame_y * (top - bottom)

    if cam.data.type == 'ORTHO':
        local_point = Vector((local_x, local_y, -depth))
    else:
        if abs(frame_z) < 1e-8:
            frame_z = -1.0
        local_point = Vector((local_x, local_y, frame_z)) * (depth / -frame_z)

    return cam.matrix_world @ local_point


def _move_bbox_center_to(obj, target_world_point):
    center = _bbox_center(_bbox_world_points(obj))
    obj.location += target_world_point - center
    bpy.context.view_layer.update()


def _project_object_rect(scene, cam, obj):
    projected = [world_to_camera_view(scene, cam, point) for point in _bbox_world_points(obj)]
    if any(
        (not math.isfinite(point.x)) or
        (not math.isfinite(point.y)) or
        (not math.isfinite(point.z)) or
        point.z <= 0.0
        for point in projected
    ):
        return None

    xs = [point.x for point in projected]
    ys = [point.y for point in projected]
    min_x = min(xs)
    max_x = max(xs)
    min_y = min(ys)
    max_y = max(ys)

    return {
        "min_x": min_x,
        "max_x": max_x,
        "min_y": min_y,
        "max_y": max_y,
        "area": max(max_x - min_x, 0.0) * max(max_y - min_y, 0.0)
    }


def _rect_inside_frame(rect):
    return (
        rect["min_x"] >= 0.0 and
        rect["max_x"] <= 1.0 and
        rect["min_y"] >= 0.0 and
        rect["max_y"] <= 1.0
    )


def _rect_intersection_area(a, b):
    width = max(min(a["max_x"], b["max_x"]) - max(a["min_x"], b["min_x"]), 0.0)
    height = max(min(a["max_y"], b["max_y"]) - max(a["min_y"], b["min_y"]), 0.0)
    return width * height


def _remove_loaded_object(obj):
    mesh = obj.data if obj.type == 'MESH' else None
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def LoadNObjectsToScene(
    ObjectList,
    main_obj,
    cam,
    num_objects,
    max_main_occlusion=0.2,
    max_attempts=50,
    min_scale=0.12,
    max_scale=0.35
):
    print("Loading "+ str(num_objects)+ "Objects To Scene...")
    scene = bpy.context.scene
    cam = _resolve_camera(cam)

    if cam is None:
        raise ValueError("LoadNObjectsToScene requires a camera or an active scene camera.")
    if main_obj is None:
        raise ValueError("LoadNObjectsToScene requires a main object.")
    if len(ObjectList) == 0 or num_objects <= 0:
        return []

    main_rect = _project_object_rect(scene, cam, main_obj)
    if main_rect is None or main_rect["area"] <= 0.0:
        raise ValueError("Main object is not visible to the camera.")

    main_points = _bbox_world_points(main_obj)
    main_center = _bbox_center(main_points)
    main_depth = _camera_depth(cam, main_center)
    main_size = max(_object_world_size(main_obj), 1e-4)
    max_overlap_area = main_rect["area"] * max_main_occlusion

    loaded_objects = []
    loaded_rects = []
    main_overlap_area = 0.0

    for object_index in range(num_objects):
        placed_obj = None

        for _ in range(max_attempts):
            obj_path = random.choice(ObjectList)
            rad_scale = main_size * random.uniform(min_scale, max_scale)
            candidate = load_object(
                object_path=obj_path,
                xyz=[0, 0, 0],
                RadScale=rad_scale,
                rotation=[],
                use_subsurface_division=False
            )

            candidate_rect = None
            candidate_overlap = 0.0

            for _ in range(20):
                depth = main_depth * random.uniform(0.75, 1.35)
                frame_x = random.uniform(0.05, 0.95)
                frame_y = random.uniform(0.05, 0.95)
                target_point = _camera_frame_world_point(scene, cam, frame_x, frame_y, depth)

                _move_bbox_center_to(candidate, target_point)
                rect = _project_object_rect(scene, cam, candidate)

                if rect is None or rect["area"] <= 0.0:
                    continue
                if not _rect_inside_frame(rect):
                    continue
                if any(_rect_intersection_area(rect, placed_rect) > 1e-6 for placed_rect in loaded_rects):
                    continue

                overlap = _rect_intersection_area(rect, main_rect)
                if main_overlap_area + overlap > max_overlap_area:
                    continue

                candidate_rect = rect
                candidate_overlap = overlap
                break

            if candidate_rect is not None:
                loaded_objects.append(candidate)
                loaded_rects.append(candidate_rect)
                main_overlap_area += candidate_overlap
                placed_obj = candidate
                break

            _remove_loaded_object(candidate)

        if placed_obj is None:
            print(
                "LoadNObjectsToScene: placed "
                f"{len(loaded_objects)} of {num_objects} objects; "
                f"could not place object {object_index + 1} within constraints."
            )
            break

    return loaded_objects
	######################################################################################################
