import bpy
import colorsys
import os
import math
import random
import shutil
from mathutils import Vector





######################################################################################################################################################

def set_material_displacement_method_safe(mat, method='DISPLACEMENT'):
    """
    Set material displacement mode across Blender versions.

    Blender 5.x uses mat.displacement_method. Older versions used
    mat.cycles.displacement_method.
    """
    if hasattr(mat, "displacement_method"):
        try:
            mat.displacement_method = method
        except Exception:
            pass

    if hasattr(mat, "cycles") and hasattr(mat.cycles, "displacement_method"):
        try:
            mat.cycles.displacement_method = method
        except Exception:
            pass
######################################################################################################################################################

def set_material_transparency_mode_safe(mat):
    """Enable material transparency settings across Blender versions when alpha is used."""
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass

    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = 'BLENDED'
        except Exception:
            pass

    if hasattr(mat, "use_transparency_overlap"):
        try:
            mat.use_transparency_overlap = True
        except Exception:
            pass



##################################################################################################################################################


#


#####################################################################################################################################
# -----------------------------
# TEXTURE HELPERS
# -----------------------------
TEXTURE_FILE_EXTENSIONS = (".png", ".jpg", ".jpeg")
DISPLACEMENT_FILE_EXTENSIONS = TEXTURE_FILE_EXTENSIONS + (".exr",)
KNOWN_TEXTURE_NAMES = (
    "BaseColor",
    "basecolor",
    "Albedo",
    "albedo",
    "Diffuse",
    "diffuse",
    "Roughness",
    "roughness",
    "Metallic",
    "metallic",
    "Metalness",
    "metalness",
    "Normal",
    "normal",
    "NormalGL",
    "normalgl",
    "AmbientOcclusion",
    "ambientocclusion",
    "AO",
    "ao",
    "Occlusion",
    "occlusion",
    "Specular",
    "specular",
    "SpecularLevel",
    "specularlevel",
    "Transmission",
    "transmission",
    "TransmissionWeight",
    "transmissionweight",
    "Emission",
    "emission",
    "Emissive",
    "emissive",
    "EmissionStrength",
    "emissionstrength",
    "Opacity",
    "opacity",
    "Alpha",
    "alpha",
    "OpacityMask",
    "opacitymask",
    "AlphaMask",
    "alphamask",
    "Cutout",
    "cutout",
    "Displacement",
    "displacement",
    "Height",
    "height",
)

#######################################################################################3
def _texture_name_candidates(possible_names, extensions):
    """Yield unique filename candidates for texture names and allowed extensions."""
    seen = set()

    def add_candidate(candidate_name):
        """Yield a candidate only once while preserving search order."""
        if candidate_name not in seen:
            seen.add(candidate_name)
            yield candidate_name

    for name in possible_names:
        root, ext = os.path.splitext(name)

        # Respect an explicit extension first, then add alternatives when allowed.
        if ext:
            for candidate in add_candidate(name):
                yield candidate

            if ext.lower() not in extensions:
                continue
        else:
            root = name

        for candidate_ext in extensions:
            # Check lower-case and upper-case extensions for files from mixed pipelines.
            for candidate in add_candidate(root + candidate_ext):
                yield candidate

            upper_candidate_ext = candidate_ext.upper()
            if upper_candidate_ext != candidate_ext:
                for candidate in add_candidate(root + upper_candidate_ext):
                    yield candidate

####################################################################################################################
def find_texture(pbr_dir, possible_names, extensions=TEXTURE_FILE_EXTENSIONS):
    """Return the first existing texture path that matches any known name variant."""
    for name in _texture_name_candidates(possible_names, extensions):
        path = os.path.join(pbr_dir, name)

        if os.path.exists(path):
            return path

    return None
#################################################################################################################################333

def validate_pbr_texture_dir(pbr_dir):
    """Fail early when the caller passes a set folder instead of a texture folder."""
    if not os.path.isdir(pbr_dir):
        raise FileNotFoundError(f"PBR directory does not exist: {pbr_dir}")

    for name in KNOWN_TEXTURE_NAMES:
        extensions = DISPLACEMENT_FILE_EXTENSIONS if name.lower() in ("height", "displacement") else TEXTURE_FILE_EXTENSIONS

        if find_texture(pbr_dir, [name], extensions=extensions):
            return

    raise ValueError(
        "No PBR texture files found in "
        f"{pbr_dir}. Pass a folder containing files like BaseColor.jpg, "
        "Roughness.jpg, Metallic.jpg, Height.jpg, not the parent material set folder."
    )
#################################################################################################################################333

def create_texture_node(nodes, links, mapping, image_path, is_data=False, label=None):
    """Create an image texture node, load the image, and connect camera mapping."""
    tex = nodes.new("ShaderNodeTexImage")
    if label:
        tex.label = label
        tex.name = f"{label} Texture"

    tex.image = bpy.data.images.load(image_path)

    if is_data:
        # Scalar maps like roughness, metallic, normal, and height must not be color-managed.
        tex.image.colorspace_settings.name = 'Non-Color'

    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    print(f"Loaded texture: {image_path}")

    return tex

#############################################################################################################################

def get_node_input(node, possible_names):
    """Return the first input socket whose name matches any of the given aliases."""
    for name in possible_names:
        if name in node.inputs:
            return node.inputs[name]
    return None

#############################################################################################################################

def set_node_input_default(node, possible_names, value):
    """Set the first matching input socket default value when it exists."""
    socket = get_node_input(node, possible_names)
    if socket is not None:
        socket.default_value = value
    return socket

#############################################################################################################################

def BSDFMaterialToDictionary(bsdf):
    """Serialize the current Principled BSDF inputs to a plain dictionary."""
    import uuid

    dic = {"id": str(uuid.uuid4())}
    for prop in bsdf.inputs:
        value = prop.default_value
        try:
            dic[prop.name] = list(value)
        except TypeError:
            dic[prop.name] = value
    return dic

#############################################################################################################################

def BSDFMaterialFromDictionary(bsdf, mat_data_dic):
    """Restore Principled BSDF input defaults from a dictionary."""
    for prop in bsdf.inputs:
        if prop.name in mat_data_dic:
            try:
                prop.default_value = mat_data_dic[prop.name]
            except Exception:
                pass

#############################################################################################################################

def create_color_value_node(nodes, color, label):
    """Create a constant RGB node used when AO must modulate a fallback color."""
    rgb = nodes.new("ShaderNodeRGB")
    rgb.label = label
    rgb.name = label
    rgb.outputs["Color"].default_value = color
    return rgb

#############################################################################################################################

def _estimate_node_height(node):
    """Approximate the UI height Blender will use for node editor layout."""
    visible_inputs = sum(1 for socket in node.inputs if not socket.hide)
    visible_outputs = sum(1 for socket in node.outputs if not socket.hide)
    socket_rows = max(visible_inputs, visible_outputs, 1)

    height = 80 + socket_rows * 28

    if node.bl_idname == "ShaderNodeBsdfPrincipled":
        height += 120
    elif node.bl_idname == "ShaderNodeMapping":
        height += 40
    elif node.bl_idname == "ShaderNodeTexCoord":
        height += 20
    elif node.bl_idname == "ShaderNodeTexImage" and (node.show_texture or node.show_preview):
        height += 180

    return height

#############################################################################################################################

def layout_material_nodes(mat, x_gap=160, y_gap=80):
    """Spread material nodes using dependency depth plus approximate UI node sizes."""
    nodes = list(mat.node_tree.nodes)
    links = mat.node_tree.links

    if not nodes:
        return

    upstream_nodes = {node: [] for node in nodes}
    for link in links:
        upstream_nodes.setdefault(link.to_node, []).append(link.from_node)

    depth_cache = {}
    visiting = set()

    def get_depth(node):
        if node in depth_cache:
            return depth_cache[node]

        if node in visiting:
            return 0

        visiting.add(node)
        upstream = upstream_nodes.get(node, [])
        depth = 0
        if upstream:
            depth = max(get_depth(parent) + 1 for parent in upstream)

        visiting.remove(node)
        depth_cache[node] = depth
        return depth

    columns = {}
    for node in nodes:
        columns.setdefault(get_depth(node), []).append(node)

    def sort_key(node):
        label = node.label or node.name
        type_order = {
            "ShaderNodeTexCoord": 0,
            "ShaderNodeMapping": 1,
            "ShaderNodeTexImage": 2,
            "ShaderNodeRGB": 3,
            "ShaderNodeValue": 4,
            "ShaderNodeMixRGB": 5,
            "ShaderNodeCombineRGB": 6,
            "ShaderNodeNormalMap": 7,
            "ShaderNodeDisplacement": 8,
            "ShaderNodeBsdfPrincipled": 9,
            "ShaderNodeOutputMaterial": 10,
        }
        return (type_order.get(node.bl_idname, 99), label.lower())

    column_widths = {}
    column_heights = {}
    for depth, column_nodes in columns.items():
        column_nodes.sort(key=sort_key)
        column_widths[depth] = max(node.width for node in column_nodes)
        column_heights[depth] = sum(_estimate_node_height(node) for node in column_nodes)
        column_heights[depth] += max(len(column_nodes) - 1, 0) * y_gap

    x_positions = {}
    current_x = 0.0
    for depth in sorted(columns):
        x_positions[depth] = current_x
        current_x += column_widths[depth] + x_gap

    for depth, column_nodes in columns.items():
        current_y = column_heights[depth] * 0.5

        for node in column_nodes:
            node.location = (x_positions[depth], current_y)
            current_y -= _estimate_node_height(node) + y_gap

#############################################################################################################################

def get_displacement_texture_path(pbr_dir):
    """Find the height/displacement texture in a PBR folder."""
    return find_texture(pbr_dir, [
        "Displacement",
        "displacement",
        "Height",
        "height"
    ], extensions=DISPLACEMENT_FILE_EXTENSIONS)
##################################################################################################################################

def get_opacity_texture_path(pbr_dir):
    """Find standalone opacity/alpha textures commonly used for cutout transparency."""
    return find_texture(pbr_dir, [
        "Opacity",
        "opacity",
        "Alpha",
        "alpha",
        "OpacityMask",
        "opacitymask",
        "AlphaMask",
        "alphamask",
        "Cutout",
        "cutout"
    ])
##################################################################################################################################

MAPPING_OUTPUT_NAMES = {
    "generated": "Generated",
    "normal": "Normal",
    "uv": "UV",
    "object": "Object",
    "camera": "Camera",
    "window": "Window",
    "reflection": "Reflection",
}
##################################################################################################################################

def create_mapping_nodes(nodes):
    """Create mapping nodes using UV coordinates by default."""
    texcoord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")

    texcoord.label = "Texture Coordinates"
    texcoord.name = "Texture Coordinates"
    mapping.label = "Mapping"
    mapping.name = "Mapping"
    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nodes.id_data.links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])

    return texcoord, mapping
##################################################################################################################################

def get_mapping_nodes(mat):
    """Return the texture-coordinate and mapping nodes created for the material."""
    texcoord = next((node for node in mat.node_tree.nodes if node.bl_idname == "ShaderNodeTexCoord"), None)
    mapping = next((node for node in mat.node_tree.nodes if node.bl_idname == "ShaderNodeMapping"), None)

    if texcoord is None or mapping is None:
        raise ValueError(f"Material {mat.name} does not contain texture-coordinate and mapping nodes.")

    return texcoord, mapping


##################################################################################################################################

def create_random_bsdf():
    """Create a new material with a randomized Principled BSDF node and return it."""
    mat = bpy.data.materials.new(name="RandomBSDF")
    mat.use_nodes = True
    node_tree = mat.node_tree
    node_tree.nodes.clear()

    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    output = node_tree.nodes.new("ShaderNodeOutputMaterial")

    rgb = colorsys.hsv_to_rgb(random.random(), random.random(), random.random())
    set_node_input_default(bsdf, ["Base Color"], (*rgb, 1.0))
    set_node_input_default(bsdf, ["Subsurface Weight"], 0.0)

    transmission = 1.0 if random.random() >= 0.98 else random.random()
    set_node_input_default(bsdf, ["Transmission Weight", "Transmission"], transmission)

    roughness = 0.0 if random.random() >= 0.90 else random.random()
    set_node_input_default(bsdf, ["Roughness"], roughness)

    metallic_roll = random.random()
    if metallic_roll < 0.8:
        metallic = random.random()
    elif metallic_roll < 0.9:
        metallic = 0.0
    else:
        metallic = 1.0
    set_node_input_default(bsdf, ["Metallic"], metallic)

    ior = 1.0 + random.random() * 2.5
    set_node_input_default(bsdf, ["IOR"], ior)

    specular_socket = get_node_input(bsdf, ["Specular IOR Level", "Specular"])
    if specular_socket is not None:
        specular_roll = random.random()
        if specular_roll < 0.12:
            specular_socket.default_value = random.random()
        elif specular_roll < 0.6:
            specular_socket.default_value = 0.5
        else:
            # Schlick approximation normalized to [0, 1]
            specular_socket.default_value = ((ior - 1.0) / (ior + 1.0)) ** 2 / 0.08

    set_node_input_default(bsdf, ["Specular Tint"], (1.0, 1.0, 1.0, 1.0))

    anisotropic = random.random() if random.random() < 0.4 else 0.0
    set_node_input_default(bsdf, ["Anisotropic"], anisotropic)
    anisotropic_rotation = random.random() if random.random() < 0.4 else 0.0
    set_node_input_default(bsdf, ["Anisotropic Rotation"], anisotropic_rotation)

    sheen_weight = random.random() if random.random() < 0.4 else 0.0
    set_node_input_default(bsdf, ["Sheen Weight"], sheen_weight)
    sheen_tint = (1.0, 1.0, 1.0, 1.0) if random.random() < 0.6 else (random.random(), random.random(), random.random(), 1.0)
    set_node_input_default(bsdf, ["Sheen Tint"], sheen_tint)

    set_node_input_default(bsdf, ["Coat Weight"], random.random() * 0.03)
    set_node_input_default(bsdf, ["Coat Roughness"], random.random() * 0.03)

    if random.random() < 0.03:
        emission_color = (random.random(), random.random(), random.random(), 1.0)
        emission_strength = (random.random() ** 2) * 100.0
    else:
        emission_color = (0.0, 0.0, 0.0, 1.0)
        emission_strength = 0.0
    set_node_input_default(bsdf, ["Emission Color", "Emission"], emission_color)
    set_node_input_default(bsdf, ["Emission Strength"], emission_strength)

    set_node_input_default(bsdf, ["Alpha"], 1.0)
    node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    layout_material_nodes(mat)

    return mat

##################################################################################################################################


##################################################################################################################################

def change_mapping(
    mat,
    mapping_type,
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
    mapping_object=None
):
    """Change mapping source and transforms for materials created by this module."""
    mapping_key = mapping_type.strip().lower()
    if mapping_key not in MAPPING_OUTPUT_NAMES:
        valid = ", ".join(sorted(MAPPING_OUTPUT_NAMES))
        raise ValueError(f"Unsupported mapping_type={mapping_type!r}. Use one of: {valid}")

    texcoord, mapping = get_mapping_nodes(mat)
    links = mat.node_tree.links
    vector_input = mapping.inputs["Vector"]

    for link in list(vector_input.links):
        links.remove(link)

    links.new(texcoord.outputs[MAPPING_OUTPUT_NAMES[mapping_key]], vector_input)
    mapping.inputs["Location"].default_value = location
    mapping.inputs["Rotation"].default_value = rotation
    mapping.inputs["Scale"].default_value = scale

    if isinstance(mapping_object, str):
        mapping_object = bpy.data.objects.get(mapping_object)

    # Object references matter for Object mapping and can optionally be used for Camera mapping.
    if mapping_key in {"object", "camera"}:
        texcoord.object = mapping_object
    else:
        texcoord.object = None

    layout_material_nodes(mat)
###########################################################################

# Randomize mapping   translate


###########################################################################
def randomize_translate(mat):
    # Random translation

    texcoord, mapping = get_mapping_nodes(mat)
    print("Mat Location: ", mapping.inputs["Location"])
    for i in range(3):
        mapping.inputs["Location"].default_value[i] = random.uniform(0, 30)
    print("Mat Location: ", mapping.inputs["Location"])
###########################################################################################
def  randomize_rotate(mat):
    texcoord, mapping = get_mapping_nodes(mat)
    print("Mat Rotation: ",mapping.inputs["Rotation"])
    mapping.inputs["Rotation"].default_value = [random.uniform(0, 6.28318530718),0,random.uniform(0, 6.28318530718)]
    print("Mat Rotation: ", mapping.inputs["Rotation"])
######################################################################################
def randomize_scale(mat):
    texcoord, mapping = get_mapping_nodes(mat)
    print("Mat Scale: ", mapping.inputs["Scale"])

    uniform_scale = 10 ** random.uniform(-2, 0.6)
    for i in range(3):
        mapping.inputs["Scale"].default_value[i] = uniform_scale
    print("Mat Scale: ", mapping.inputs["Scale"])
######################################################################################

###################################################################################################
def randomize_mat_mapping(mat,mapping_object=None):

    
    change_mapping( mat,
    mapping_type="uv",
    location=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
    mapping_object=None)
###################################################################################################################################
# -----------------------------
# CREATE PBR MATERIAL
# -----------------------------
def create_pbr_material(
    pbr_dir,
    use_displacement=True,
    displacement_scale=0.03
):
    """Create a Principled BSDF material using UV mapping by default."""
    validate_pbr_texture_dir(pbr_dir)


    mat = bpy.data.materials.new("PBR_Mat")
    mat.use_nodes = True

    if use_displacement:
        set_material_displacement_method_safe(mat, 'DISPLACEMENT')

    # Rebuild the node tree from scratch to avoid carrying Blender defaults.
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    _, mapping = create_mapping_nodes(nodes)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    output = nodes.new("ShaderNodeOutputMaterial")
    base_color_input = get_node_input(bsdf, ["Base Color"])
    specular_input = get_node_input(bsdf, ["Specular IOR Level", "Specular"])
    transmission_input = get_node_input(bsdf, ["Transmission Weight", "Transmission"])
    emission_color_input = get_node_input(bsdf, ["Emission Color", "Emission"])
    emission_strength_input = get_node_input(bsdf, ["Emission Strength"])
    alpha_input = get_node_input(bsdf, ["Alpha"])
    default_base_color = (0.8, 0.8, 0.8, 1.0)

    # Base color drives visible albedo; use a neutral fallback if no texture exists.
    base_path = find_texture(pbr_dir, [
        "BaseColor",
        "basecolor",
        "Albedo",
        "albedo",
        "Diffuse",
        "diffuse"
    ])
    ao_path = find_texture(pbr_dir, [
        "AmbientOcclusion",
        "ambientocclusion",
        "AO",
        "ao",
        "Occlusion",
        "occlusion"
    ])
    base_color_source = None

    if base_path:
        base = create_texture_node(nodes, links, mapping, base_path, is_data=False, label="Base Color")
        base_color_source = base.outputs["Color"]

    # AO usually modulates albedo, so multiply it into the base color branch before the BSDF.
    if ao_path:
        if base_color_source is None:
            base_fallback = create_color_value_node(nodes, default_base_color, "Base Color Fallback")
            base_color_source = base_fallback.outputs["Color"]

        ao = create_texture_node(nodes, links, mapping, ao_path, is_data=True, label="Ambient Occlusion")
        ao_mix = nodes.new("ShaderNodeMixRGB")
        ao_mix.label = "AO Multiply"
        ao_mix.name = "AO Multiply"
        ao_mix.blend_type = 'MULTIPLY'
        ao_mix.inputs["Factor"].default_value = 1.0
        links.new(base_color_source, ao_mix.inputs["Color1"])
        links.new(ao.outputs["Color"], ao_mix.inputs["Color2"])
        base_color_source = ao_mix.outputs["Color"]

    if base_color_source is not None:
        links.new(base_color_source, base_color_input)
    else:
        base_color_input.default_value = default_base_color

    # Roughness and metallic are data maps, so they are loaded as Non-Color.
    rough_path = find_texture(pbr_dir, [
        "Roughness",
        "roughness"
    ])

    if rough_path:
        rough = create_texture_node(nodes, links, mapping, rough_path, is_data=True, label="Roughness")
        links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])

    metal_path = find_texture(pbr_dir, [
        "Metallic",
        "metallic",
        "Metalness",
        "metalness"
    ])

    if metal_path:
        metal = create_texture_node(nodes, links, mapping, metal_path, is_data=True, label="Metallic")
        links.new(metal.outputs["Color"], bsdf.inputs["Metallic"])

    specular_path = find_texture(pbr_dir, [
        "Specular",
        "specular",
        "SpecularLevel",
        "specularlevel"
    ])

    if specular_path and specular_input is not None:
        specular = create_texture_node(nodes, links, mapping, specular_path, is_data=True, label="Specular")
        links.new(specular.outputs["Color"], specular_input)

    transmission_path = find_texture(pbr_dir, [
        "Transmission",
        "transmission",
        "TransmissionWeight",
        "transmissionweight"
    ])

    if transmission_path and transmission_input is not None:
        transmission = create_texture_node(nodes, links, mapping, transmission_path, is_data=True, label="Transmission")
        links.new(transmission.outputs["Color"], transmission_input)

    # Normal maps are converted through Blender's Normal Map node before the BSDF.
    normal_path = find_texture(pbr_dir, [
        "Normal",
        "normal",
        "NormalGL",
        "normalgl"
    ])

    if normal_path:
        normal = create_texture_node(nodes, links, mapping, normal_path, is_data=True, label="Normal")

        nmap = nodes.new("ShaderNodeNormalMap")
        links.new(normal.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    emission_path = find_texture(pbr_dir, [
        "Emission",
        "emission",
        "Emissive",
        "emissive"
    ])

    emission_strength_path = find_texture(pbr_dir, [
        "EmissionStrength",
        "emissionstrength"
    ])
    opacity_path = get_opacity_texture_path(pbr_dir)

    if emission_path and emission_color_input is not None:
        emission = create_texture_node(nodes, links, mapping, emission_path, is_data=False, label="Emission")
        links.new(emission.outputs["Color"], emission_color_input)

        if emission_strength_input is not None:
            emission_strength_input.default_value = 1.0

    if emission_strength_path and emission_strength_input is not None:
        emission_strength = create_texture_node(nodes, links, mapping, emission_strength_path, is_data=True, label="Emission Strength")
        links.new(emission_strength.outputs["Color"], emission_strength_input)

    # Opacity/alpha maps control surface visibility, not glass-like transmission.
    if opacity_path and alpha_input is not None:
        opacity = create_texture_node(nodes, links, mapping, opacity_path, is_data=True, label="Opacity")
        links.new(opacity.outputs["Color"], alpha_input)
        set_material_transparency_mode_safe(mat)

    disp_path = get_displacement_texture_path(pbr_dir)

    if disp_path:
        disp = create_texture_node(nodes, links, mapping, disp_path, is_data=True, label="Height")

        if use_displacement:
            # Shader displacement affects rendered surface detail when enabled on the material.
            disp_node = nodes.new("ShaderNodeDisplacement")
            disp_node.inputs["Scale"].default_value = displacement_scale
            disp_node.inputs["Midlevel"].default_value = 0.5

            links.new(disp.outputs["Color"], disp_node.inputs["Height"])
            links.new(
                disp_node.outputs["Displacement"],
                output.inputs["Displacement"]
            )

            print(f"Real displacement enabled. Scale: {displacement_scale}")
        else:
            bump_node = nodes.new("ShaderNodeBump")
            bump_node.inputs["Strength"].default_value = displacement_scale
            bump_node.inputs["Distance"].default_value = 1.0
            links.new(disp.outputs["Color"], bump_node.inputs["Height"])

            normal_input = bsdf.inputs["Normal"]
            if normal_input.is_linked:
                normal_link = normal_input.links[0]
                links.new(normal_link.from_socket, bump_node.inputs["Normal"])
                links.remove(normal_link)

            links.new(bump_node.outputs["Normal"], normal_input)
            print(f"Bump mapping enabled from height map. Strength: {displacement_scale}")
    elif use_displacement:
        print("use_displacement=True, but no height/displacement texture found.")

    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    layout_material_nodes(mat)

    return mat

#######################################################################################################################################
# -----------------------------
# APPLY MATERIAL
# -----------------------------
def apply_material(obj, mat):
    """Replace all existing object materials with one material."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)

###########################################################################################################################################
# -----------------------------
# CREATE MASK MATERIAL
# -----------------------------
def create_mask_material(
    pbr_dir,
    camera=None,
    use_displacement=True,
    displacement_scale=0.03
):
    """Create a simple white mask material; choose mapping later with change_mapping()."""
    mat = bpy.data.materials.new("Mask_Mat")
    mat.use_nodes = True
    _ = camera  # Kept only for backward compatibility with older call sites.

    if use_displacement:
        set_material_displacement_method_safe(mat, 'DISPLACEMENT')

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    _, mapping = create_mapping_nodes(nodes)

    # A constant white RGB node keeps the mask visible while still allowing alpha cutouts.
    white_rgb = create_color_value_node(nodes, (1.0, 1.0, 1.0, 1.0), "Mask White")

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    links.new(white_rgb.outputs["Color"], bsdf.inputs["Base Color"])
    alpha_input = get_node_input(bsdf, ["Alpha"])
    opacity_path = get_opacity_texture_path(pbr_dir)

    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    if opacity_path and alpha_input is not None:
        opacity = create_texture_node(nodes, links, mapping, opacity_path, is_data=True, label="Opacity")
        links.new(opacity.outputs["Color"], alpha_input)
        set_material_transparency_mode_safe(mat)

    if use_displacement:
        disp_path = get_displacement_texture_path(pbr_dir)

        if disp_path:
            # Keep mask silhouette consistent when shader displacement is used.
            disp = create_texture_node(nodes, links, mapping, disp_path, is_data=True, label="Height")

            disp_node = nodes.new("ShaderNodeDisplacement")
            disp_node.inputs["Scale"].default_value = displacement_scale
            disp_node.inputs["Midlevel"].default_value = 0.5

            links.new(disp.outputs["Color"], disp_node.inputs["Height"])
            links.new(
                disp_node.outputs["Displacement"],
                output.inputs["Displacement"]
            )

    layout_material_nodes(mat)

    return mat
