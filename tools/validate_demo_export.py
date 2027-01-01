"""Inspect an actual Blender GLB and its timing sidecar.

Usage: python tools/validate_demo_export.py data/<job>.glb
Checks mechanical output integrity, not linguistic sign correctness.
"""
import json
from pathlib import Path
import struct
import sys

import numpy as np


def validate(path):
    blob = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", blob)
    assert (magic, version, length) == (b"glTF", 2, len(blob)), "Invalid GLB header"
    size, kind = struct.unpack_from("<II", blob, 12)
    assert kind == 0x4E4F534A, "Missing JSON chunk"
    document = json.loads(blob[20:20 + size])
    binary_offset = 20 + size + 8
    metadata = json.loads(path.with_suffix(".metadata.json").read_text(encoding="utf-8"))
    assert document.get("skins") and document.get("animations"), "Missing rig or animations"
    assert metadata["language"] == "isl" and metadata["timeline"], "Missing ISL timeline"
    if metadata.get("references"):
        assert metadata["max_wrist_placement_error_m"] < .005, "Wrist placement exceeded tolerance"
        assert any(node.get('name') == 'SignerFingers' and 'mesh' in node for node in document['nodes']), "Missing visible articulated fingers"
        for reference in metadata['references']:
            assert reference['animation']['signer_review'] == 'pending', "Unexpected signer approval"
            source = reference['reference']
            if source.get('format') == 'mp4':
                assert source['url'].startswith(source['publisher_url']) and source['url'].endswith('.mp4')
            else:
                assert source['video_id'] in source['url'], "Missing exact source link"

    def values(index):
        accessor = document["accessors"][index]
        view = document["bufferViews"][accessor["bufferView"]]
        assert accessor["componentType"] == 5126, "Expected float animation data"
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[accessor["type"]]
        offset = binary_offset + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return np.frombuffer(blob, dtype="<f4", count=accessor["count"] * width, offset=offset).reshape(-1, width)

    checked = 0
    for item in metadata["timeline"]:
        assert item["source_end"] > item["source_start"] >= 0
        if not item["unsupported"]:
            continue
        for animation in document["animations"]:
            for channel in animation["channels"]:
                target = channel["target"]
                name = document["nodes"][target["node"]].get("name", "")
                if target["path"] != "rotation" or not any(part in name for part in ["UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Pinky"]):
                    continue
                sampler = animation["samplers"][channel["sampler"]]
                times = values(sampler["input"])[:, 0]
                rotations = values(sampler["output"])
                start = item["start_frame"] / metadata["fps"]
                end = (item["end_frame"] - 1) / metadata["fps"]
                held = rotations[(times >= start - .001) & (times <= end + .001)]
                assert len(held) > 1 and np.allclose(held, held[0], atol=1e-5), f"Motion during unsupported word {item['word']}: {name}"
                checked += 1
    if any(item["unsupported"] for item in metadata["timeline"]):
        assert checked, "No unsupported-word rotation tracks were inspected"
    print(f"PASS: valid animated ISL GLB ({len(blob):,} bytes), {len(metadata['timeline'])} timed units, {checked} unsupported-word rotation track checks.")


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
