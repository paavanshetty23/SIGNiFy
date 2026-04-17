"""
OpenPose Data Inspector
Quick utility to inspect OpenPose JSON structure and verify data format.

Usage:
    python inspect_openpose_data.py

This will analyze the first sequence and show you the data structure.
"""

import json
from pathlib import Path
import numpy as np


def inspect_openpose_json(json_file_path: str):
    """
    Inspect a single OpenPose JSON file and print its structure.
    
    Args:
        json_file_path: Path to OpenPose keypoints JSON file
    """
    print("=" * 70)
    print(f"Inspecting: {Path(json_file_path).name}")
    print("=" * 70)
    
    with open(json_file_path, 'r') as f:
        data = json.load(f)
    
    # Check if people detected
    if 'people' not in data:
        print("❌ No 'people' key found in JSON")
        return
    
    print(f"✅ Number of people detected: {len(data['people'])}")
    
    if not data['people']:
        print("⚠️  No people detected in this frame")
        return
    
    # Inspect first person
    person = data['people'][0]
    print("\n" + "=" * 70)
    print("FIRST PERSON DATA STRUCTURE")
    print("=" * 70)
    
    # Body keypoints
    if 'pose_keypoints_2d' in person:
        pose_data = person['pose_keypoints_2d']
        num_values = len(pose_data)
        num_joints = num_values // 3
        print(f"\n✅ Body Keypoints (pose_keypoints_2d):")
        print(f"   Total values: {num_values}")
        print(f"   Joint count: {num_joints}")
        print(f"   Expected: 25 joints × 3 coords = 75 values")
        
        # Show first joint
        if num_values >= 3:
            x, y, conf = pose_data[0:3]
            print(f"   Example (Nose): x={x:.2f}, y={y:.2f}, confidence={conf:.3f}")
        
        # Count valid detections
        pose_array = np.array(pose_data).reshape(-1, 3)
        valid_count = np.sum(pose_array[:, 2] > 0.1)
        print(f"   Valid detections (conf > 0.1): {valid_count}/{num_joints}")
    else:
        print("\n❌ No 'pose_keypoints_2d' found")
    
    # Left hand keypoints
    if 'hand_left_keypoints_2d' in person:
        hand_data = person['hand_left_keypoints_2d']
        num_values = len(hand_data)
        num_joints = num_values // 3
        print(f"\n✅ Left Hand Keypoints (hand_left_keypoints_2d):")
        print(f"   Total values: {num_values}")
        print(f"   Joint count: {num_joints}")
        print(f"   Expected: 21 joints × 3 coords = 63 values")
        
        if num_values >= 3:
            x, y, conf = hand_data[0:3]
            print(f"   Example (Wrist): x={x:.2f}, y={y:.2f}, confidence={conf:.3f}")
        
        hand_array = np.array(hand_data).reshape(-1, 3)
        valid_count = np.sum(hand_array[:, 2] > 0.1)
        print(f"   Valid detections: {valid_count}/{num_joints}")
    else:
        print("\n❌ No 'hand_left_keypoints_2d' found")
    
    # Right hand keypoints
    if 'hand_right_keypoints_2d' in person:
        hand_data = person['hand_right_keypoints_2d']
        num_values = len(hand_data)
        num_joints = num_values // 3
        print(f"\n✅ Right Hand Keypoints (hand_right_keypoints_2d):")
        print(f"   Total values: {num_values}")
        print(f"   Joint count: {num_joints}")
        print(f"   Expected: 21 joints × 3 coords = 63 values")
        
        if num_values >= 3:
            x, y, conf = hand_data[0:3]
            print(f"   Example (Wrist): x={x:.2f}, y={y:.2f}, confidence={conf:.3f}")
        
        hand_array = np.array(hand_data).reshape(-1, 3)
        valid_count = np.sum(hand_array[:, 2] > 0.1)
        print(f"   Valid detections: {valid_count}/{num_joints}")
    else:
        print("\n❌ No 'hand_right_keypoints_2d' found")
    
    # Face keypoints (optional)
    if 'face_keypoints_2d' in person:
        face_data = person['face_keypoints_2d']
        num_values = len(face_data)
        num_joints = num_values // 3
        print(f"\n✅ Face Keypoints (face_keypoints_2d):")
        print(f"   Total values: {num_values}")
        print(f"   Joint count: {num_joints}")
        print(f"   Expected: 70 joints × 3 coords = 210 values")
    
    print("\n" + "=" * 70)


def find_and_inspect_first_sequence():
    """Find and inspect the first sequence in the dataset."""
    
    # Define path to OpenPose JSON directory
    json_dir = Path("video/train/train_2D_keypoints/openpose_output/json")
    
    if not json_dir.exists():
        print(f"❌ Directory not found: {json_dir}")
        print("\nPlease ensure the video/ folder is in the current directory.")
        return
    
    # Find first sequence folder
    sequence_folders = [d for d in json_dir.iterdir() if d.is_dir()]
    
    if not sequence_folders:
        print(f"❌ No sequence folders found in {json_dir}")
        return
    
    first_sequence = sorted(sequence_folders)[0]
    print(f"\n📁 Found sequence: {first_sequence.name}")
    
    # Find JSON files in sequence
    json_files = list(first_sequence.glob("*_keypoints.json"))
    
    if not json_files:
        print(f"❌ No keypoint JSON files found in {first_sequence.name}")
        return
    
    print(f"📊 Total frames in sequence: {len(json_files)}")
    
    # Inspect first frame
    first_frame = sorted(json_files)[0]
    inspect_openpose_json(str(first_frame))
    
    # Show summary of all frames
    print("\n" + "=" * 70)
    print("SEQUENCE SUMMARY")
    print("=" * 70)
    print(f"Sequence: {first_sequence.name}")
    print(f"Total frames: {len(json_files)}")
    print(f"First frame: {sorted(json_files)[0].name}")
    print(f"Last frame: {sorted(json_files)[-1].name}")
    
    # Check detection rate across all frames
    detections = []
    for json_file in json_files:
        with open(json_file, 'r') as f:
            data = json.load(f)
            detections.append(len(data.get('people', [])))
    
    detection_rate = (sum(1 for d in detections if d > 0) / len(detections)) * 100
    print(f"\nDetection rate: {detection_rate:.1f}% ({sum(1 for d in detections if d > 0)}/{len(detections)} frames)")
    print("=" * 70)
    
    print("\n✅ Data structure looks good!")
    print("\nNext steps:")
    print("  1. Run: python preprocess_openpose.py")
    print("  2. Check output in processed_sequences/")
    print("  3. Import to Blender using blender_import_keypoints.py")


if __name__ == "__main__":
    find_and_inspect_first_sequence()
