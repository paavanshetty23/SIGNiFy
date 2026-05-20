"""
Process Single OpenPose Sequence - Quick Test Script

This script processes ONLY ONE sequence for testing purposes.
Perfect for verifying the pipeline works before processing all data.

Usage:
    python process_one_sequence.py
    
Approximate time: 2-5 seconds per sequence
"""

import time
from pathlib import Path
from preprocess_openpose import OpenPosePreprocessor


def process_single_sequence_test():
    """Process just the first sequence found for testing."""
    
    print("=" * 70)
    print("SINGLE SEQUENCE TEST - Quick Preview Mode")
    print("=" * 70)
    print()
    
    # Initialize preprocessor
    preprocessor = OpenPosePreprocessor(
        input_dir="video/train/train_2D_keypoints/openpose_output/json",
        output_dir="processed_sequences"
    )
    
    # Find all sequences
    sequence_dirs = preprocessor.scan_sequences()
    
    if not sequence_dirs:
        print("❌ No sequences found!")
        print("   Check that the path exists:")
        print("   video/train/train_2D_keypoints/openpose_output/json/")
        return
    
    print(f"📊 Found {len(sequence_dirs)} total sequences in dataset")
    print(f"🎯 Processing ONLY the first one for testing...\n")
    
    # Get first sequence
    first_sequence = sequence_dirs[0]
    
    print(f"Selected sequence: {first_sequence.name}")
    print()
    
    # Time the processing
    start_time = time.time()
    
    try:
        # Process single sequence
        processed_data = preprocessor.process_sequence(first_sequence)
        
        if processed_data:
            # Save it
            preprocessor.save_sequence(processed_data, first_sequence.name)
            
            # Calculate time taken
            elapsed_time = time.time() - start_time
            
            # Show results
            print()
            print("=" * 70)
            print("✅ SUCCESS! Single sequence processed")
            print("=" * 70)
            print(f"Sequence name: {processed_data['sequence_name']}")
            print(f"Total frames: {processed_data['num_frames']}")
            print(f"Processing time: {elapsed_time:.2f} seconds")
            print(f"Output file: processed_sequences/{first_sequence.name}.npz")
            print("=" * 70)
            print()
            print("📈 Extrapolated estimates for full dataset:")
            print(f"   Time per sequence: ~{elapsed_time:.2f} seconds")
            print(f"   For {len(sequence_dirs)} sequences: ~{(elapsed_time * len(sequence_dirs) / 60):.1f} minutes")
            print()
            print("=" * 70)
            print("🎬 NEXT STEPS:")
            print("=" * 70)
            print(f"1. Open Blender 5.0")
            print(f"2. Load script: blender_import_keypoints.py")
            print(f"3. Set NPZ path to: processed_sequences/{first_sequence.name}.npz")
            print(f"4. Run the script and preview your animation!")
            print()
            print("If everything looks good, run: python preprocess_openpose.py")
            print("to process all sequences.")
            print("=" * 70)
            
        else:
            print("❌ Failed to process sequence (no data returned)")
            
    except Exception as e:
        elapsed_time = time.time() - start_time
        print()
        print("=" * 70)
        print(f"❌ ERROR after {elapsed_time:.2f} seconds")
        print("=" * 70)
        print(f"Error: {e}")
        print()
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    process_single_sequence_test()
