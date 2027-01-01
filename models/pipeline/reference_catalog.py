"""Read-only provenance catalog shared by the API and Blender pipeline."""
import json
from pathlib import Path


def load_catalog():
    path = Path(__file__).resolve().parents[1] / "signs/isl_reference_library.json"
    return json.loads(path.read_text(encoding="utf-8"))
