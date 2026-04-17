"""
OpenPose Data Preprocessing Script
Converts OpenPose JSON keypoints into normalized, smoothed numpy arrays for Blender animation.

Author: Senior CV Engineer
Date: March 2026
Python: 3.10+
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging
from dataclasses import dataclass
from scipy.ndimage import uniform_filter1d

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class OpenPoseConfig:
    """Configuration for OpenPose keypoint extraction."""
    # Number of keypoints per category
    BODY_KEYPOINTS = 25
    HAND_KEYPOINTS = 21
    FACE_KEYPOINTS = 70
    
    # Coordinate format: [x, y, confidence] for each keypoint
    COORDS_PER_KEYPOINT = 3
    
    # Smoothing parameters
    SMOOTHING_WINDOW = 5  # frames
    
    # Confidence threshold for valid detection
    MIN_CONFIDENCE = 0.1
    
    # OpenPose body keypoint indices (BODY_25 model)
    # https://github.com/CMU-Perceptual-Computing-Lab/openpose/blob/master/doc/02_output.md
    NECK = 1
    RIGHT_SHOULDER = 2
    RIGHT_ELBOW = 3
    RIGHT_WRIST = 4
    LEFT_SHOULDER = 5
    LEFT_ELBOW = 6
    LEFT_WRIST = 7
    MID_HIP = 8
    RIGHT_HIP = 9
    LEFT_HIP = 10
    NOSE = 0
    RIGHT_EYE = 15
    LEFT_EYE = 16
    RIGHT_EAR = 17
    LEFT_EAR = 18


class OpenPosePreprocessor:
    """Preprocesses OpenPose JSON keypoints for animation."""
    
    def __init__(
        self,
        input_dir: str = "video/train/train_2D_keypoints/openpose_output/json",
        output_dir: str = "processed_sequences",
        config: Optional[OpenPoseConfig] = None
    ):
        """
        Initialize the preprocessor.
        
        Args:
            input_dir: Path to OpenPose JSON output directory
            output_dir: Path to save processed NPZ files
            config: OpenPose configuration (uses default if None)
        """
        self.input_path = Path(input_dir)
        self.output_path = Path(output_dir)
        self.config = config or OpenPoseConfig()
        
        # Create output directory
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Input directory: {self.input_path.absolute()}")
        logger.info(f"Output directory: {self.output_path.absolute()}")
    
    def scan_sequences(self) -> List[Path]:
        """
        Recursively scan for sequence folders containing OpenPose JSON files.
        
        Returns:
            List of sequence folder paths
        """
        if not self.input_path.exists():
            logger.error(f"Input directory does not exist: {self.input_path}")
            return []
        
        # Find all directories containing *_keypoints.json files
        sequence_dirs = []
        for item in sorted(self.input_path.iterdir()):
            if item.is_dir():
                # Check if directory contains keypoint JSON files
                json_files = list(item.glob("*_keypoints.json"))
                if json_files:
                    sequence_dirs.append(item)
                    logger.debug(f"Found sequence: {item.name} ({len(json_files)} frames)")
        
        logger.info(f"Found {len(sequence_dirs)} sequences to process")
        return sequence_dirs
    
    def load_sequence_frames(self, sequence_dir: Path) -> List[Dict]:
        """
        Load and sort all JSON frames from a sequence directory.
        
        Args:
            sequence_dir: Path to sequence folder
            
        Returns:
            List of parsed JSON data, sorted by frame number
        """
        # Get all keypoint JSON files
        json_files = list(sequence_dir.glob("*_keypoints.json"))
        
        # Sort by filename (numerical order)
        json_files.sort()
        
        frames = []
        for json_file in json_files:
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    frames.append(data)
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse {json_file.name}: {e}")
                # Append empty frame to maintain sequence timing
                frames.append({"people": []})
            except Exception as e:
                logger.error(f"Error reading {json_file.name}: {e}")
                frames.append({"people": []})
        
        logger.debug(f"Loaded {len(frames)} frames from {sequence_dir.name}")
        return frames
    
    def extract_keypoints_from_frame(self, frame_data: Dict) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Extract body, left hand, and right hand keypoints from a single frame.
        
        Args:
            frame_data: Parsed OpenPose JSON data for one frame
            
        Returns:
            Tuple of (body_kpts, left_hand_kpts, right_hand_kpts)
            Each array has shape (num_joints, 3) where 3 = [x, y, confidence]
        """
        # Initialize with zeros (missing detection)
        body_kpts = np.zeros((self.config.BODY_KEYPOINTS, 3), dtype=np.float32)
        left_hand_kpts = np.zeros((self.config.HAND_KEYPOINTS, 3), dtype=np.float32)
        right_hand_kpts = np.zeros((self.config.HAND_KEYPOINTS, 3), dtype=np.float32)
        
        # Check if any person detected
        if not frame_data.get("people"):
            return body_kpts, left_hand_kpts, right_hand_kpts
        
        # Use first detected person
        person = frame_data["people"][0]
        
        # Extract body keypoints
        if "pose_keypoints_2d" in person:
            pose_data = np.array(person["pose_keypoints_2d"], dtype=np.float32)
            # Reshape from flat array to (N, 3)
            if len(pose_data) >= self.config.BODY_KEYPOINTS * 3:
                body_kpts = pose_data[:self.config.BODY_KEYPOINTS * 3].reshape(-1, 3)
        
        # Extract left hand keypoints
        if "hand_left_keypoints_2d" in person:
            hand_data = np.array(person["hand_left_keypoints_2d"], dtype=np.float32)
            if len(hand_data) >= self.config.HAND_KEYPOINTS * 3:
                left_hand_kpts = hand_data[:self.config.HAND_KEYPOINTS * 3].reshape(-1, 3)
        
        # Extract right hand keypoints
        if "hand_right_keypoints_2d" in person:
            hand_data = np.array(person["hand_right_keypoints_2d"], dtype=np.float32)
            if len(hand_data) >= self.config.HAND_KEYPOINTS * 3:
                right_hand_kpts = hand_data[:self.config.HAND_KEYPOINTS * 3].reshape(-1, 3)
        
        return body_kpts, left_hand_kpts, right_hand_kpts
    
    def process_sequence(self, sequence_dir: Path) -> Dict[str, np.ndarray]:
        """
        Process a complete sequence: load, extract, normalize, and smooth.
        
        Args:
            sequence_dir: Path to sequence folder
            
        Returns:
            Dictionary with processed arrays
        """
        logger.info(f"Processing sequence: {sequence_dir.name}")
        
        # Load all frames
        frames = self.load_sequence_frames(sequence_dir)
        num_frames = len(frames)
        
        if num_frames == 0:
            logger.warning(f"No frames found in {sequence_dir.name}")
            return {}
        
        # Initialize arrays for all frames
        body_seq = np.zeros((num_frames, self.config.BODY_KEYPOINTS, 3), dtype=np.float32)
        left_hand_seq = np.zeros((num_frames, self.config.HAND_KEYPOINTS, 3), dtype=np.float32)
        right_hand_seq = np.zeros((num_frames, self.config.HAND_KEYPOINTS, 3), dtype=np.float32)
        
        # Extract keypoints from each frame
        for i, frame_data in enumerate(frames):
            body, left_hand, right_hand = self.extract_keypoints_from_frame(frame_data)
            body_seq[i] = body
            left_hand_seq[i] = left_hand
            right_hand_seq[i] = right_hand
        
        # Normalize coordinates relative to shoulder center
        body_seq = self.normalize_coordinates(body_seq)
        left_hand_seq = self.normalize_hand_coordinates(left_hand_seq, body_seq, is_left=True)
        right_hand_seq = self.normalize_hand_coordinates(right_hand_seq, body_seq, is_left=False)
        
        # Apply temporal smoothing
        body_seq = self.apply_smoothing(body_seq)
        left_hand_seq = self.apply_smoothing(left_hand_seq)
        right_hand_seq = self.apply_smoothing(right_hand_seq)
        
        # Interpolate missing detections
        body_seq = self.interpolate_missing(body_seq)
        left_hand_seq = self.interpolate_missing(left_hand_seq)
        right_hand_seq = self.interpolate_missing(right_hand_seq)
        
        return {
            "body": body_seq,
            "left_hand": left_hand_seq,
            "right_hand": right_hand_seq,
            "num_frames": num_frames,
            "sequence_name": sequence_dir.name
        }
    
    def normalize_coordinates(self, body_keypoints: np.ndarray) -> np.ndarray:
        """
        Normalize body coordinates relative to shoulder center.
        
        Args:
            body_keypoints: Array of shape (frames, 25, 3)
            
        Returns:
            Normalized array with same shape
        """
        normalized = body_keypoints.copy()
        
        for frame_idx in range(len(body_keypoints)):
            # Get shoulder positions
            right_shoulder = body_keypoints[frame_idx, self.config.RIGHT_SHOULDER]
            left_shoulder = body_keypoints[frame_idx, self.config.LEFT_SHOULDER]
            
            # Check if both shoulders detected (confidence > threshold)
            if right_shoulder[2] > self.config.MIN_CONFIDENCE and left_shoulder[2] > self.config.MIN_CONFIDENCE:
                # Calculate shoulder center
                shoulder_center = (right_shoulder[:2] + left_shoulder[:2]) / 2.0
                
                # Normalize all keypoints relative to shoulder center
                for joint_idx in range(self.config.BODY_KEYPOINTS):
                    if normalized[frame_idx, joint_idx, 2] > self.config.MIN_CONFIDENCE:
                        normalized[frame_idx, joint_idx, :2] -= shoulder_center
        
        return normalized
    
    def normalize_hand_coordinates(
        self, 
        hand_keypoints: np.ndarray, 
        body_keypoints: np.ndarray,
        is_left: bool
    ) -> np.ndarray:
        """
        Normalize hand coordinates relative to wrist position.
        
        Args:
            hand_keypoints: Array of shape (frames, 21, 3)
            body_keypoints: Array of shape (frames, 25, 3)
            is_left: True for left hand, False for right hand
            
        Returns:
            Normalized hand array
        """
        normalized = hand_keypoints.copy()
        wrist_idx = self.config.LEFT_WRIST if is_left else self.config.RIGHT_WRIST
        
        for frame_idx in range(len(hand_keypoints)):
            wrist_pos = body_keypoints[frame_idx, wrist_idx]
            
            # If wrist detected, normalize hand relative to it
            if wrist_pos[2] > self.config.MIN_CONFIDENCE:
                for joint_idx in range(self.config.HAND_KEYPOINTS):
                    if normalized[frame_idx, joint_idx, 2] > self.config.MIN_CONFIDENCE:
                        normalized[frame_idx, joint_idx, :2] -= wrist_pos[:2]
        
        return normalized
    
    def apply_smoothing(self, keypoints: np.ndarray) -> np.ndarray:
        """
        Apply temporal smoothing using moving average filter.
        
        Args:
            keypoints: Array of shape (frames, joints, 3)
            
        Returns:
            Smoothed array with same shape
        """
        if len(keypoints) < self.config.SMOOTHING_WINDOW:
            return keypoints  # Not enough frames to smooth
        
        smoothed = keypoints.copy()
        
        # Smooth x and y coordinates separately (don't smooth confidence)
        for coord_idx in range(2):  # x, y
            smoothed[:, :, coord_idx] = uniform_filter1d(
                keypoints[:, :, coord_idx],
                size=self.config.SMOOTHING_WINDOW,
                axis=0,
                mode='nearest'
            )
        
        return smoothed
    
    def interpolate_missing(self, keypoints: np.ndarray) -> np.ndarray:
        """
        Interpolate missing detections (low confidence) using linear interpolation.
        
        Args:
            keypoints: Array of shape (frames, joints, 3)
            
        Returns:
            Array with interpolated values
        """
        interpolated = keypoints.copy()
        num_frames, num_joints, _ = keypoints.shape
        
        for joint_idx in range(num_joints):
            for coord_idx in range(2):  # x, y only
                # Get confidence values for this joint
                confidence = keypoints[:, joint_idx, 2]
                values = keypoints[:, joint_idx, coord_idx]
                
                # Find valid (high confidence) frames
                valid_mask = confidence > self.config.MIN_CONFIDENCE
                
                if not valid_mask.any():
                    continue  # No valid detections for this joint
                
                # Get indices of valid frames
                valid_indices = np.where(valid_mask)[0]
                valid_values = values[valid_mask]
                
                # Interpolate to all frames
                all_indices = np.arange(num_frames)
                interpolated_values = np.interp(all_indices, valid_indices, valid_values)
                
                # Update interpolated array
                interpolated[:, joint_idx, coord_idx] = interpolated_values
        
        return interpolated
    
    def save_sequence(self, processed_data: Dict[str, np.ndarray], sequence_name: str):
        """
        Save processed sequence as NPZ file.
        
        Args:
            processed_data: Dictionary with body, hand keypoints
            sequence_name: Name for output file
        """
        output_file = self.output_path / f"{sequence_name}.npz"
        
        np.savez_compressed(
            output_file,
            body=processed_data["body"],
            left_hand=processed_data["left_hand"],
            right_hand=processed_data["right_hand"],
            num_frames=processed_data["num_frames"],
            sequence_name=processed_data["sequence_name"]
        )
        
        logger.info(f"Saved: {output_file.name} ({processed_data['num_frames']} frames)")
    
    def process_all(self):
        """Process all sequences in the input directory."""
        # Scan for all sequence folders
        sequence_dirs = self.scan_sequences()
        
        if not sequence_dirs:
            logger.warning("No sequences found to process")
            return
        
        # Process each sequence
        successful = 0
        failed = 0
        
        for seq_dir in sequence_dirs:
            try:
                processed_data = self.process_sequence(seq_dir)
                
                if processed_data:
                    self.save_sequence(processed_data, seq_dir.name)
                    successful += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error(f"Failed to process {seq_dir.name}: {e}", exc_info=True)
                failed += 1
        
        # Summary
        logger.info("=" * 60)
        logger.info(f"Processing complete!")
        logger.info(f"  Successful: {successful}")
        logger.info(f"  Failed: {failed}")
        logger.info(f"  Output directory: {self.output_path.absolute()}")
        logger.info("=" * 60)


def main():
    """Main entry point."""
    # Initialize preprocessor
    preprocessor = OpenPosePreprocessor(
        input_dir="video/train/train_2D_keypoints/openpose_output/json",
        output_dir="processed_sequences"
    )
    
    # Process all sequences
    preprocessor.process_all()


if __name__ == "__main__":
    main()
