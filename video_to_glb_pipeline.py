import os
import json
import logging
from pathlib import Path
import numpy as np
import pygltflib

from preprocess_openpose import OpenPosePreprocessor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("video_to_glb_pipeline")

def create_gltf_animation(body, num_frames):
    """
    Creates an animated glTF representing the moving 2D joints in 3D space.
    body: np.ndarray of shape (frames, 25, 3) (x, y, confidence)
    """
    fps = 30.0
    times = np.arange(num_frames, dtype=np.float32) / fps

    blob = bytearray()
    buffer_views = []
    accessors = []

    def add_buffer_view(data, target=None):
        data_bytes = data.tobytes()
        padding = (4 - (len(data_bytes) % 4)) % 4
        padded_bytes = data_bytes + b'\x00' * padding
        offset = len(blob)
        blob.extend(padded_bytes)
        
        bv = pygltflib.BufferView(
            buffer=0,
            byteOffset=offset,
            byteLength=len(data_bytes),
            target=target
        )
        buffer_views.append(bv)
        return len(buffer_views) - 1
        
    def add_accessor(bv_idx, component_type, count, type_str, min_val=None, max_val=None):
        acc = pygltflib.Accessor(
            bufferView=bv_idx,
            byteOffset=0,
            componentType=component_type,
            count=count,
            type=type_str,
            min=min_val,
            max=max_val
        )
        accessors.append(acc)
        return len(accessors) - 1

    # 1. Cube Mesh Data (approx joint sphere)
    # Size 2cm radius
    cube_verts = np.array([
        [-1, -1, -1], [ 1,  -1, -1], [ 1,  1, -1], [-1,  1, -1],
        [-1, -1,  1], [ 1,  -1,  1], [ 1,  1,  1], [-1,  1,  1],
    ], dtype=np.float32) * 0.02
    
    cube_indices = np.array([
        0, 2, 1, 0, 3, 2,  
        1, 6, 5, 1, 2, 6,  
        5, 7, 4, 5, 6, 7,  
        4, 3, 0, 4, 7, 3,  
        3, 6, 2, 3, 7, 6,  
        4, 1, 5, 4, 0, 1   
    ], dtype=np.uint16)

    idx_bv = add_buffer_view(cube_indices, 34963) # ELEMENT_ARRAY_BUFFER
    vert_bv = add_buffer_view(cube_verts, 34962) # ARRAY_BUFFER

    acc_indices = add_accessor(idx_bv, 5123, 36, "SCALAR") # UNSIGNED_SHORT
    cube_min = [float(v) for v in cube_verts.min(axis=0)]
    cube_max = [float(v) for v in cube_verts.max(axis=0)]
    acc_verts = add_accessor(vert_bv, 5126, 8, "VEC3", min_val=cube_min, max_val=cube_max) # FLOAT
    
    # 2. Time steps for animation
    time_bv = add_buffer_view(times)
    acc_time = add_accessor(time_bv, 5126, num_frames, "SCALAR", [float(times[0])], [float(times[-1])])

    # 3. Create nodes for the 25 body joints
    nodes = []
    for i in range(25):
        nodes.append(pygltflib.Node(mesh=0, name=f"joint_{i}"))

    # 4. Create Animation channels (Translations)
    samplers = []
    channels = []
    
    pixels_to_meters = 0.002  # Heuristic scale mapping 2D pixels to meters

    for i in range(25):
        translations = np.zeros((num_frames, 3), dtype=np.float32)
        # Use OpenPose X for X
        translations[:, 0] = body[:, i, 0] * pixels_to_meters
        # Invert OpenPose Y (which goes down) to 3D Y (which goes up)
        translations[:, 1] = -body[:, i, 1] * pixels_to_meters
        # Z-heuristic depth: for simple point tracking, keep it near 0
        translations[:, 2] = 0.0

        trans_bv = add_buffer_view(translations)
        t_min = [float(v) for v in translations.min(axis=0)]
        t_max = [float(v) for v in translations.max(axis=0)]
        acc_trans = add_accessor(trans_bv, 5126, num_frames, "VEC3", t_min, t_max)
        
        samplers.append(pygltflib.AnimationSampler(
            input=acc_time,
            output=acc_trans,
            interpolation="LINEAR"
        ))
        
        channels.append(pygltflib.AnimationChannel(
            sampler=len(samplers)-1,
            target=pygltflib.AnimationChannelTarget(node=i, path="translation")
        ))
    
    # Assembly
    gltf = pygltflib.GLTF2(
        scene=0,
        scenes=[pygltflib.Scene(nodes=list(range(25)))],
        nodes=nodes,
        meshes=[
            pygltflib.Mesh(primitives=[
                pygltflib.Primitive(
                    attributes=pygltflib.Attributes(POSITION=acc_verts),
                    indices=acc_indices
                )
            ])
        ],
        accessors=accessors,
        bufferViews=buffer_views,
        buffers=[pygltflib.Buffer(byteLength=len(blob))],
        animations=[
            pygltflib.Animation(
                name="SkeletalMotion",
                channels=channels,
                samplers=samplers
            )
        ]
    )
    gltf.set_binary_blob(bytes(blob))
    return gltf

def determine_asset_id(sequence_dir: Path) -> str:
    """Returns the pure asset ID matching JSON convention."""
    return sequence_dir.name

def main():
    input_openpose_dir = "video/train/train_2D_keypoints/openpose_output/json"
    output_glb_dir = "models/output/train"
    log_file = "models/output/pipeline_log.json"
    MAX_SAMPLES = 10
    
    os.makedirs(output_glb_dir, exist_ok=True)
    
    # Initialize our preprocessor
    preprocessor = OpenPosePreprocessor(
        input_dir=input_openpose_dir,
        output_dir="processed_sequences" 
    )
    
    logger.info("Scanning sequences...")
    sequences = preprocessor.scan_sequences()
    
    logger.info(f"Taking first {MAX_SAMPLES} sequences for validation.")
    sequences = sequences[:MAX_SAMPLES]
    
    pipeline_log = {}
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            try:
                pipeline_log = json.load(f)
            except json.JSONDecodeError:
                pipeline_log = {}

    processed_count = 0
    for seq_dir in sequences:
        asset_id = determine_asset_id(seq_dir)
        output_glb_path = os.path.join(output_glb_dir, f"{asset_id}.glb")
        
        logger.info(f"Processing ({processed_count+1}/{MAX_SAMPLES}): {asset_id}")
        
        try:
            # Re-use OpenPose module logic to get cleaned np array
            data = preprocessor.process_sequence(seq_dir)
            
            if not data or data.get('num_frames', 0) == 0:
                logger.warning(f"Skipping {asset_id}: No valid frame data found.")
                pipeline_log[asset_id] = {"status": "failed", "reason": "No valid frame data"}
                continue
                
            body_coords = data['body']
            num_frames = data['num_frames']
            
            # Generate animated GLTF
            gltf = create_gltf_animation(body_coords, num_frames)
            
            # Save to GLB
            gltf.save_binary(output_glb_path)
            
            pipeline_log[asset_id] = {
                "status": "success",
                "output_glb": output_glb_path,
                "num_frames": num_frames
            }
            processed_count += 1
            logger.info(f"Saved GLB: {output_glb_path}")
            
        except Exception as e:
            logger.error(f"Error converting {asset_id}: {e}")
            pipeline_log[asset_id] = {"status": "error", "message": str(e)}

    # Save log
    with open(log_file, "w") as f:
        json.dump(pipeline_log, f, indent=4)
        
    logger.info(f"Validation run completed. Processed {processed_count} files.")
    logger.info(f"Log written to {log_file}")

if __name__ == "__main__":
    main()
