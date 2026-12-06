"""Render from a JSON file: blender -b --python-exit-code 1 -P render_pbr_json.py -- parameters.json.

Relative paths in the JSON are resolved relative to the JSON file.
"""

import json
import sys
from pathlib import Path

script_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(script_dir))

from Render_PBR_Function import render_mat


def render_from_json(json_path):
    """Load render parameters and render the material described by them."""
    json_path = Path(json_path).resolve()
    with json_path.open(encoding="utf-8") as file:
        parameters = json.load(file)
    for key in ("pbr_path", "out_file_name", "object_dir", "HDRI_DIR"):
        if key in parameters and parameters[key] is not None:
            path = Path(parameters[key]).expanduser()
            parameters[key] = str((json_path.parent / path).resolve())
    return render_mat(**parameters)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1:
        raise ValueError("Pass exactly one JSON file path after --")
    render_from_json(args[0])
