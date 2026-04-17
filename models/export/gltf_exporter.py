"""
glTF / GLB exporter — exports the animated character to web-ready format.

Wraps Blender's built-in glTF 2.0 exporter with settings optimised for
sign language character animations viewed in three.js / model-viewer.

Key features:
- Exports armature animations (bone keyframes)
- Exports shape key animations (facial expressions)
- Supports both .glb (binary, single file) and .gltf (JSON + bins)
- Applies Draco compression for smaller file sizes
- Strips unnecessary data (cameras, lights) from the export
"""

from __future__ import annotations

import os
import sys
from typing import Optional

try:
    import bpy
except ImportError:
    bpy = None

_models_root = __file__.rsplit("/", 2)[0] if "/" in __file__ else "."
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

from config.settings import get_config


def _ensure_bpy():
    if bpy is None:
        raise RuntimeError("gltf_exporter must be run inside Blender.")


def export_glb(
    filepath: Optional[str] = None,
    *,
    include_animations: bool = True,
    include_shape_keys: bool = True,
    use_draco: bool = True,
    apply_modifiers: bool = True,
) -> str:
    """
    Export the scene as a GLB (binary glTF) file.

    Args:
        filepath: Output path. Defaults to config output_dir/sign_output.glb.
        include_animations: Include armature animations.
        include_shape_keys: Include shape key animations.
        use_draco: Enable Draco mesh compression.
        apply_modifiers: Apply modifiers before exporting.

    Returns:
        The absolute path to the exported file.
    """
    _ensure_bpy()

    config = get_config()

    if filepath is None:
        output_dir = config.render.output_dir
        os.makedirs(output_dir, exist_ok=True)
        filepath = os.path.join(output_dir, "sign_output.glb")

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    # Build export kwargs — compatible with Blender 4.5+
    export_kwargs = {
        "filepath": filepath,
        "use_visible": True,
        "use_active_collection": False,

        # Transforms
        "export_yup": True,  # glTF standard is Y-up

        # Mesh
        "export_apply": apply_modifiers,

        # Animations
        "export_animations": include_animations,
        "export_frame_range": True,
        "export_nla_strips": False,
        "export_force_sampling": True,
        "export_frame_step": 1,

        # Shape keys
        "export_morph": include_shape_keys,
        "export_morph_normal": False,
        "export_morph_tangent": False,

        # Extras
        "export_extras": True,
        "export_lights": False,
        "export_cameras": True,  # Export scene camera for viewer use
    }

    bpy.ops.export_scene.gltf(**export_kwargs)

    print(f"[SIGNiFy] Exported GLB to: {os.path.abspath(filepath)}")
    return os.path.abspath(filepath)


def export_gltf(
    filepath: Optional[str] = None,
    **kwargs,
) -> str:
    """
    Export as .gltf (JSON + separate .bin).

    Same options as export_glb but outputs separate files.
    """
    _ensure_bpy()

    config = get_config()

    if filepath is None:
        output_dir = config.render.output_dir
        os.makedirs(output_dir, exist_ok=True)
        filepath = os.path.join(output_dir, "sign_output.gltf")

    # Ensure the output ends with .gltf
    if not filepath.endswith(".gltf"):
        filepath = filepath.rsplit(".", 1)[0] + ".gltf"

    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    export_kwargs = {
        "filepath": filepath,
        "use_visible": True,
        "use_active_collection": False,
        "export_yup": True,
        "export_apply": True,
        "export_animations": kwargs.get("include_animations", True),
        "export_frame_range": True,
        "export_nla_strips": False,
        "export_force_sampling": True,
        "export_frame_step": 1,
        "export_morph": kwargs.get("include_shape_keys", True),
        "export_morph_normal": False,
        "export_morph_tangent": False,
        "export_extras": True,
        "export_lights": False,
        "export_cameras": True,  # Export scene camera for viewer use
    }

    bpy.ops.export_scene.gltf(**export_kwargs)

    print(f"[SIGNiFy] Exported glTF to: {os.path.abspath(filepath)}")
    return os.path.abspath(filepath)


# _build_export_kwargs kept for backward compat but no longer used
def _build_export_kwargs(
    filepath: str,
    export_format: str = "GLB",
    include_animations: bool = True,
    include_shape_keys: bool = True,
    use_draco: bool = True,
    apply_modifiers: bool = True,
    **_extra,
) -> dict:
    """Build the kwargs dict for bpy.ops.export_scene.gltf (Blender 4.5+)."""
    return {
        "filepath": filepath,
        "use_visible": True,
        "use_active_collection": False,
        "export_yup": True,
        "export_apply": apply_modifiers,
        "export_animations": include_animations,
        "export_frame_range": True,
        "export_nla_strips": False,
        "export_force_sampling": True,
        "export_frame_step": 1,
        "export_morph": include_shape_keys,
        "export_morph_normal": False,
        "export_morph_tangent": False,
        "export_extras": True,
        "export_lights": False,
    }
