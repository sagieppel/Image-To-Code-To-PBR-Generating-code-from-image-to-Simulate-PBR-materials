import shutil

import bpy
import sys
import os
import random


filepath = bpy.data.filepath
homedir = os.path.dirname(filepath)
if len(homedir)>0:
    sys.path.append(homedir) # So the system will be able to find local imports
    os.chdir(homedir)


import RenderingAndSaving
import ObjectsHandling
import SetScene
import MaterialMaker

def render_mat(out_file_name,mat_path,obj_list, hdri_list,pbr_dic, use_real_displacement, uv_mapping_mode , use_subsurface_division,  resolution):


    scene = bpy.context.scene
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    SetScene.clear_scene()

#--------------------------load object--------------------------------------

    if obj_list is None:
        bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, 0))
        obj = bpy.context.object
        bpy.ops.object.shade_smooth()
        if use_subsurface_division:
            sub = obj.modifiers.new(name="Real_Displacement_Subdivision", type='SUBSURF')
            sub.subdivision_type = 'CATMULL_CLARK'
            sub.levels = 2
            sub.render_levels = 5
    else:
        obj_path = random.choice(obj_list)
        obj = ObjectsHandling.load_object(object_path=obj_path, use_subsurface_division=use_subsurface_division, xyz=[0, 0, 0], RadScale=None, rotation=[0, 0, 0])

    #--------------------load camera ----------------------------------------------------------


    cam = SetScene.frame_camera(obj, randomize=False,
                                min_frame_coverage=0.1 + random.random() * 0.8,# 0.8
                                max_frame_coverage=0.9 + random.random() * 0.7,#0.8
                                max_outside_image=0.2,
                                max_attempts=40)

   #-----------Load all materials in seqeunce to the same scene and render---------------------------------

    mat = MaterialMaker.create_pbr_material(
        pbr_dir = mat_path,
        use_displacement=use_real_displacement,
        displacement_scale=0.03
    )
    MaterialMaker.apply_material(obj, mat)
    MaterialMaker.change_mapping(mat,mapping_type=uv_mapping_mode,mapping_object=obj)
    hdri_file = random.choice(hdri_list)
    SetScene.setup_hdri(
        hdri_file,
        black_background=False,
        background_color=(0.0, 0.0, 0.0, 1.0),
        hdri_strength=1,
    )
    #-------------------------Render---------------------------------------------------------------------------
    SetScene.setup_cycles(cycles_samples=110)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.filepath = out_file_name  # rgb image file name
    bpy.ops.render.render(write_still=True) # render scene




