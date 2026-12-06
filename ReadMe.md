# Image-to-Code PBR Material Generator

Given an rgb reference image of a material or texture, a Vision-Language Model (VLM) writes simulation code that captures the underlying rules and mechanisms forming the image and simulate them to generate PBR materials. The saved code is then executed to generate multiple Physically Based Rendering (PBR) material maps at arbitrary resolutions, which can optionally be rendered into preview images using Blender. All within single automated pipeline with no human intervention (OpenRouter API key is required to run VLM)/

---

## How to Use

### 1. Set Up API Key

Obtain an OpenRouter API key (with available credits) and add it to `API_KEYS.py`.

### 2. Configure Parameters *(Optional)*

The pipeline runs out of the box with default settings. To customize it, edit the input parameters section in `Run_Generation.py`:

* **`input_dir`**: Path to the folder containing your reference `.jpg` images.
* **`Render_PBR`**: If true use blender to render PBR to image preview thee resulsSet to `False` if you do not have Blender installed.

### 3. Run the Pipeline

Execute `Run_Generation.py`:
 
#### Output:

The generated PBR material maps (and Blender renders, if enabled) will be saved to the output directory.
![Image to Code to PBR: Pipeline Scheme](Scheme1.jpg)

# More Details


[`Run_Generation.py`](Run_Generation.py) sends each `.jpg` in `textures/` to OpenRouter with the prompt in [`queries/pbr_from_image_mechanistic`](queries/pbr_from_image_mechanistic). It runs the returned Python code to generate physically based rendering (PBR) texture maps and can render previews in Blender.

1. Install the Python dependencies with `python -m pip install numpy opencv-python`. The generated scripts may need additional libraries.
2. Set `openrouter` in `API_KEYS.py` to your OpenRouter API key and place your `.jpg` reference textures in `textures/`.
3. For previews, make sure `blender` is on your `PATH`. To generate only the maps, set `RednderPBR = False` in the script’s main block.
4. From the project root, run `python Run_Generation.py`.

Each model and image pair writes to `<model>/<image>/`, using only ASCII letters and digits from the model ID and image stem. The directory contains the resized reference (`origin.jpg`), the generated script (`generate.py`), and the maps in `PBR0/`. If the model reports nondeterministic output, the script also generates `PBR1/` and `PBR2/`. When rendering is enabled, `render*.jpg` includes previews with and without displacement. Reruns skip directories that contain a `finished` marker.

![Image to Code to PBR: Pipeline Scheme](Scheme2.jpg)