"""Render a PBR material on a randomly selected object."""

import os
import sys

import bpy
import Create_Scene_And_Render


# Preserve the relative-path behavior used when a Blender file is open.
filepath = bpy.data.filepath
homedir = os.path.dirname(filepath)
if homedir:
    sys.path.append(homedir)
    os.chdir(homedir)


def render_mat(pbr_path, out_file_name, resolution=(800, 800),
               object_dir="Objects/", HDRI_DIR="HDRI_BackGround/",
               use_displacement=False, uv="camera",
               use_subsurface_division=False):
    """Collect objects and HDRIs, then render the material to an image."""
    hdri_list = [
        os.path.join(HDRI_DIR, name)
        for name in os.listdir(HDRI_DIR)
        if ".hdr" in name or ".exr" in name
    ]
    obj_list = None
    if object_dir is not None:
        obj_list = [
            os.path.join(object_dir, name)
            for name in os.listdir(object_dir)
            if os.path.splitext(name)[1].lower() in (".glb", ".obj", ".gltf")
        ]
        if not obj_list:
            raise ValueError(f"No supported objects found in {object_dir}")
    if not hdri_list:
        raise ValueError(f"No HDRI images found in {HDRI_DIR}")

    return Create_Scene_And_Render.render_mat(
        out_file_name=out_file_name,
        mat_path=pbr_path,
        obj_list=obj_list,
        hdri_list=hdri_list,
        pbr_dic=None,
        use_real_displacement=use_displacement,
        uv_mapping_mode=uv,
        use_subsurface_division=use_subsurface_division,
        resolution=resolution,
    )
