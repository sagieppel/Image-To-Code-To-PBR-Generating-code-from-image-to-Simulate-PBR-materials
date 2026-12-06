# Rendering and saving images depth maps and normal maps
###############################Dependcies######################################################################################3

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
if len(directory)>0:
    sys.path.append(directory)
    os.chdir(directory)

import ObjectsHandling as Objects
########################################################################################################

# Render scene as RGB + Depth Map + Normal map

#################################################################################################
def RenderDepthNormalAndImageToFiles(OutputFolder,FileName, RenderImage=True,RenderDepth=True,RenderNormal=True):
    if not os.path.exists(OutputFolder): os.mkdir(OutputFolder)
   # else: print("Warning output folder: "+ OutputFolder+ " Already exists")



    #=========================Get Scene compostion tree=======================================
    bpy.context.scene.use_nodes = True
    tree = bpy.context.scene.node_tree
    links = tree.links
    #================remove/clear existing composition node tree======================================
    # clear default nodes
    for n in tree.nodes:
        tree.nodes.remove(n)
    #===========================Create new composition tree=====================================================
    scene = bpy.context.scene
    scene.render.use_multiview = False  #True # Use stereo
    #scene.render.views_format = 'STEREO_3D'
    r1 = tree.nodes.new(type="CompositorNodeRLayers") # Add node
    composite = tree.nodes.new(type = "CompositorNodeComposite") # Add another node
    composite.location = 200,0 # panel location on the board meaningles

    # Add passes for computing surface normals
    scene.view_layers['View Layer'].use_pass_normal = True
    #scene.render.image_settings.color_depth = '16'


    scene.render.image_settings.file_format = "JPEG"#'OPEN_EXR' # output format
  
    #============Render image=============================================================
    if  RenderImage:
        bpy.context.scene.render.engine = 'CYCLES' # Rendering engine
        links.new(r1.outputs['Image'],composite.inputs['Image']) # link image node to output
        scene = bpy.context.scene  # Initialize scene
        scene.render.use_multiview = False # multiview stereo features #https://docs.blender.org/manual/en/2.79/render/workflows/multiview/usage.html
        scene.render.filepath=OutputFolder+"/"+FileName+"_RGB" # rgb image file name        
        bpy.ops.render.render(write_still=True) # render scene
    #============Render Normal map=============================================================
    
    if  RenderNormal:
        Objects.ReplacePBRbyBSDFMaterials() # PBR material doesnt give good normals replace them
        #scene.render.image_settings.file_format = "PNG"#'OPEN_EXR' # File format
        bpy.context.scene.render.engine = 'BLENDER_EEVEE'  # Rendering engine
        links.new(r1.outputs['Normal'], composite.inputs['Image']) # Link the nORmal mode to the output node
        scene.render.use_multiview = False # Disable  stereo/displacement images 
        scene.view_layers['View Layer'].use_pass_normal = True
        scene.render.filepath=OutputFolder+"/"+FileName+"_Normal" # set save file name
        bpy.ops.render.render(write_still=True) # Save file 
        
        scene.render.image_settings.file_format = 'OPEN_EXR' # File format with higher depth
        scene.render.image_settings.color_depth = '16'#'16'# depth of image (number of bytes)    
        scene.render.filepath=OutputFolder+"/"+FileName+"_Normal" # Save Again as exr
        bpy.ops.render.render(write_still=True) # Save file
        
        Objects.ReplacePBRbyBSDFMaterials(Inverse=True) # Replace back to the original PBR material
    #===========Render Depth EXR Image=============================================================
    if  RenderDepth:
        bpy.context.scene.render.engine = 'BLENDER_EEVEE'  # Rendering engine
        scene.render.image_settings.file_format = 'OPEN_EXR' # File format with higher depth
        scene.render.image_settings.color_depth = '32'#'16'# depth of image (number of bytes)    
        scene = bpy.context.scene
        links.new(r1.outputs['Depth'],composite.inputs['Image']) # link depth node to vfile output node
        scene.render.use_multiview = False # Disable  stereo/displacement images 
        scene.render.filepath = OutputFolder+"/"+FileName+"_Depth" # set depth file path
        bpy.ops.render.render(write_still=True) # save depth file
    #================================================================================================
    links.new(r1.outputs['Image'],composite.inputs['Image']) # link image node to output
        
###############################################################################################################   
############################################################################################################

#                 Render image and save to file

###########################################################################################
def RenderImageAndSave(FileNamePrefix,OutputFolder, RenderImage=True,RenderDepth=True,RenderNormal=True):
    if not os.path.exists(OutputFolder): os.mkdir(OutputFolder)
    else: print("Warining output folder: "+ OutputFolder+ " Already exists")
    #================set render  need to be done once======================================
  #  bpy.ops.object.select_all(action="DESELECT")
    render=bpy.context.scene.render
    #==================go over Selected frames========================================================
#    for k in FramesToRender:
#        bpy.context.scene.frame_set(k)
        #============Render image+depth map + normal=============================================================
    RenderDepthNormalAndImageToFiles(OutputFolder,FileNamePrefix, RenderImage=True,RenderDepth=False,RenderNormal=False) # render scene
#        render.filepath=OutputFolder+"/"+FileNamePrefix+"_Frame_"+str(k)+".jpg"      
#        bpy.ops.render.render(write_still=True)
    print(OutputFolder+"/"+FileNamePrefix+" Saved")

####################################################################################################

#           Save object mask (only unocludded region of the object) turn objects in the name list to white and all other object to black (also turn back ground to black)

###############################################################################################
def make_mask_mat(name, value):
    # Create material
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    # Use emission so lighting and shadows do not affect mask values
    nodes = mat.node_tree.nodes
    nodes.clear()

    emission = nodes.new("ShaderNodeEmission")
    output = nodes.new("ShaderNodeOutputMaterial")

    # value=1 -> white, value=0 -> black
    emission.inputs["Color"].default_value = (value, value, value, 1)
    emission.inputs["Strength"].default_value = 1

    mat.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])

    return mat


def save_object_mask(obj, out_path, resolution=(1024, 1024)):
    scene = bpy.context.scene
    target = obj
    mask = None
    mask_path = bpy.path.ensure_ext(out_path, ".png")

    # Save original state so the RGB render setup survives the mask pass.
    old_mats = {}
    for scene_obj in scene.objects:
        if scene_obj.type == "MESH":
            old_mats[scene_obj] = list(scene_obj.data.materials)

    old_world = scene.world
    old_render_engine = scene.render.engine
    old_resolution = (scene.render.resolution_x, scene.render.resolution_y)
    old_resolution_percentage = scene.render.resolution_percentage
    old_filepath = scene.render.filepath
    old_file_format = scene.render.image_settings.file_format
    old_film_transparent = scene.render.film_transparent
    old_view_transform = scene.view_settings.view_transform
    old_look = scene.view_settings.look
    old_exposure = scene.view_settings.exposure
    old_gamma = scene.view_settings.gamma

    mask_world = bpy.data.worlds.new("MASK_WORLD")
    mask_world.use_nodes = True
    mask_nodes = mask_world.node_tree.nodes
    mask_links = mask_world.node_tree.links
    mask_nodes.clear()
    mask_bg = mask_nodes.new("ShaderNodeBackground")
    mask_bg.inputs["Color"].default_value = (0, 0, 0, 1)
    mask_bg.inputs["Strength"].default_value = 0
    mask_output = mask_nodes.new("ShaderNodeOutputWorld")
    mask_links.new(mask_bg.outputs["Background"], mask_output.inputs["Surface"])

    white = make_mask_mat("MASK_WHITE", 1)
    black = make_mask_mat("MASK_BLACK", 0)

    try:
        scene.world = mask_world

        # Target object becomes white, every other mesh becomes black.
        for scene_obj in scene.objects:
            if scene_obj.type == "MESH":
                scene_obj.data.materials.clear()
                scene_obj.data.materials.append(white if scene_obj == target else black)

        # Render settings for a clean black/white mask.
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = resolution[0]
        scene.render.resolution_y = resolution[1]
        scene.render.resolution_percentage = 100
        scene.render.filepath = mask_path
        scene.render.image_settings.file_format = "PNG"
        scene.render.film_transparent = False

        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0
        scene.view_settings.gamma = 1

        bpy.ops.render.render(write_still=True)

        mask_image = bpy.data.images.load(mask_path)
        try:
            pixels = np.array(mask_image.pixels[:])
            if pixels.size == 0:
                raise RuntimeError("Mask image has no pixels.")

            width, height = mask_image.size
            pixels = pixels.reshape((height, width, 4))
            mask = (pixels[:, :, 0] > 0.5).astype(np.uint8)
        finally:
            bpy.data.images.remove(mask_image)
    finally:
        for scene_obj, mats in old_mats.items():
            scene_obj.data.materials.clear()
            for mat in mats:
                scene_obj.data.materials.append(mat)

        scene.world = old_world
        scene.render.engine = old_render_engine
        scene.render.resolution_x = old_resolution[0]
        scene.render.resolution_y = old_resolution[1]
        scene.render.resolution_percentage = old_resolution_percentage
        scene.render.filepath = old_filepath
        scene.render.image_settings.file_format = old_file_format
        scene.render.film_transparent = old_film_transparent
        scene.view_settings.view_transform = old_view_transform
        scene.view_settings.look = old_look
        scene.view_settings.exposure = old_exposure
        scene.view_settings.gamma = old_gamma

        bpy.data.materials.remove(white)
        bpy.data.materials.remove(black)
        bpy.data.worlds.remove(mask_world)

    return mask
