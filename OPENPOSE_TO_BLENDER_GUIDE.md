# OpenPose to Blender Animation Pipeline

Complete pipeline for converting OpenPose 2D keypoints into Blender armature animations for sign language avatar systems.

## 📋 Overview

This pipeline consists of three production-ready Python scripts:

1. **`preprocess_openpose.py`** - Converts OpenPose JSON files to normalized NPZ arrays
2. **`blender_import_keypoints.py`** - Imports NPZ files as animated empty objects in Blender
3. **`retarget_to_armature.py`** - Maps empties to Mixamo-style armature using constraints

---

## 🔧 Requirements

### Software
- **Python 3.10+** (for preprocessing)
- **Blender 5.0** (scripts tested with Blender 5.0+)
- **NumPy** and **SciPy** (for preprocessing)

### Install Python Dependencies

```bash
pip install numpy scipy
```

### Data Structure
Your OpenPose data should be organized as:
```
video/
├── train/
│   └── train_2D_keypoints/
│       └── openpose_output/
│           ├── json/
│           │   ├── sequence_1/
│           │   │   ├── 000000000000_keypoints.json
│           │   │   ├── 000000000001_keypoints.json
│           │   │   └── ...
│           │   └── sequence_2/
│           └── video/
└── validate/
```

---

## 🚀 Usage Workflow

### STEP 1: Preprocess OpenPose Data

Converts raw JSON keypoints into normalized, smoothed NPZ files.

#### Run the Script

```bash
python preprocess_openpose.py
```

#### What It Does

1. ✅ Scans `video/train/train_2D_keypoints/openpose_output/json/`
2. ✅ Loads all JSON files per sequence (sorted by frame number)
3. ✅ Extracts body (25 joints), left hand (21 joints), right hand (21 joints)
4. ✅ Normalizes coordinates relative to shoulder center
5. ✅ Applies temporal smoothing (moving average filter)
6. ✅ Interpolates missing detections
7. ✅ Saves as `processed_sequences/<sequence_name>.npz`

#### Output

```
processed_sequences/
├── _-adcxjm1R4_0-8-rgb_front.npz
├── _-adcxjm1R4_1-8-rgb_front.npz
└── ...
```

Each NPZ file contains:
- `body`: (frames, 25, 3) - Body keypoints
- `left_hand`: (frames, 21, 3) - Left hand keypoints
- `right_hand`: (frames, 21, 3) - Right hand keypoints
- `num_frames`: Total frame count
- `sequence_name`: Original sequence name

#### Configuration

Edit the script to customize:

```python
@dataclass
class OpenPoseConfig:
    SMOOTHING_WINDOW = 5        # Frames for moving average
    MIN_CONFIDENCE = 0.1        # Detection confidence threshold
```

---

### STEP 2: Import to Blender as Empties

Creates animated empty objects in Blender from NPZ files.

#### Run in Blender

1. Open Blender
2. Switch to **Scripting** workspace (top menu)
3. Open `blender_import_keypoints.py`
4. **Configure the NPZ path:**

```python
NPZ_FILE_PATH = "processed_sequences/_-adcxjm1R4_0-8-rgb_front.npz"
```

5. Click **Run Script** (or press `Alt+P`)

#### What It Does

1. ✅ Loads NPZ keypoint data
2. ✅ Creates empty objects for:
   - 25 body joints (Neck, Shoulders, Elbows, Wrists, etc.)
   - 21 left hand joints
   - 21 right hand joints
3. ✅ Converts 2D coordinates to Blender 3D space:
   - `X ← x` (horizontal)
   - `Y ← 0` (no depth from 2D data)
   - `Z ← -y` (vertical, flipped)
4. ✅ Inserts keyframes for all joints across all frames
5. ✅ Applies Bezier curve smoothing
6. ✅ Sets timeline FPS and frame range

#### Result

- **Collections created:**
  - `OpenPose_<sequence>_Body`
  - `OpenPose_<sequence>_LeftHand`
  - `OpenPose_<sequence>_RightHand`
  
- **Empties named:**
  - `Body_Neck`, `Body_RShoulder`, `Body_RWrist`, etc.
  - `LHand_Thumb_Tip`, `LHand_Index_Tip`, etc.
  - `RHand_Thumb_Tip`, `RHand_Index_Tip`, etc.

#### Preview Animation

Press **SPACE** to play the animation of moving empties!

---

### STEP 3: Retarget to Mixamo Armature

Maps empty objects to armature bones using constraints.

#### Prerequisites

You need a **Mixamo-rigged character** in your scene:

**Option A: Import Mixamo FBX**
1. Go to [Mixamo](https://www.mixamo.com/)
2. Download a character (FBX format)
3. In Blender: `File → Import → FBX`
4. Note the armature name (usually "Armature" or "mixamorig")

**Option B: Use Any Armature**
- Ensure bone names follow Mixamo convention:
  - `Neck`, `LeftShoulder`, `RightShoulder`
  - `LeftArm`, `LeftForeArm`, `LeftHand`
  - `RightArm`, `RightForeArm`, `RightHand`
  - `Hips`, `Spine`, `Head`

#### Run in Blender

1. **Select your armature** in the outliner
2. Open `retarget_to_armature.py` in Scripting workspace
3. **Configure settings:**

```python
ARMATURE_NAME = "Armature"              # Your armature's name
EMPTY_COLLECTION_PREFIX = "OpenPose_"   # From import script
USE_IK = True                           # IK for arms (recommended)
CONSTRAINT_INFLUENCE = 0.8              # Adjust 0.0-1.0
SETUP_HANDS = False                     # Only if you have finger bones
BAKE_ANIMATION = False                  # Set True for final export
```

4. Click **Run Script**

#### What It Does

1. ✅ Finds all OpenPose empties
2. ✅ Maps empties to armature bones:
   - `Body_RWrist` → `RightHand` bone
   - `Body_RElbow` → `RightForeArm` bone
   - `Body_Neck` → `Neck` bone
   - etc.
3. ✅ Adds constraints:
   - **IK constraints** for arms (natural bending)
   - **Copy Location** for wrists, shoulders
   - **Damped Track** for orientation
4. ✅ Smooths animation curves (Bezier interpolation)
5. ✅ Optionally bakes to keyframes

#### Result

Your armature now **animates in sync with the OpenPose data**! 🎉

#### Fine-Tuning

**Adjust Constraint Influence:**
- Select armature → Pose Mode
- Select a bone
- Properties Panel → Bone Constraints
- Adjust "Influence" slider (0.0 - 1.0)

**Preview Different Sequences:**
- Run script again with different NPZ file
- Constraints will update automatically

---

## 🎯 Advanced Usage

### Custom Bone Mapping

Edit `retarget_to_armature.py` to match your armature's bone names:

```python
BONE_MAPPING = {
    'Body_Neck': ('MyCustomNeckBone', 'COPY_LOCATION'),
    'Body_RWrist': ('MyRightHandBone', 'COPY_LOCATION'),
    # ... add your mappings
}
```

### Multiple Sequences

Process multiple sequences:

```python
sequences = [
    "processed_sequences/sequence_1.npz",
    "processed_sequences/sequence_2.npz",
]

for seq in sequences:
    importer = BlenderKeypointImporter(npz_file_path=seq)
    importer.import_animation()
```

### Export for Game Engines

After retargeting:

1. Set `BAKE_ANIMATION = True` in retargeting script
2. Run script to bake constraints to keyframes
3. Select armature
4. `File → Export → FBX`
5. Enable "Bake Animation" in export settings
6. Import FBX in Unity/Unreal Engine

### Batch Processing All Sequences

Create a batch script:

```python
# batch_process.py
from preprocess_openpose import OpenPosePreprocessor

preprocessor = OpenPosePreprocessor()
preprocessor.process_all()
print("All sequences processed!")
```

---

## 🔍 Troubleshooting

### Problem: "No sequences found"
- **Solution:** Check that `video/train/train_2D_keypoints/openpose_output/json/` exists
- Verify JSON files are named `*_keypoints.json`

### Problem: "Bone not found"
- **Solution:** Your armature uses different bone names
- Print bone names: `print([b.name for b in bpy.data.objects['Armature'].pose.bones])`
- Update `BONE_MAPPING` in retargeting script

### Problem: Arms look unnatural
- **Solution:** Try switching between IK and FK:
  - `USE_IK = True` → IK (better for reaching)
  - `USE_IK = False` → FK (more direct mapping)

### Problem: Animation is jittery
- **Solution:** Increase smoothing window in preprocessing:
  ```python
  SMOOTHING_WINDOW = 7  # Increase from 5
  ```

### Problem: Empties are too small/large
- **Solution:** Adjust scale in import script:
  ```python
  SCALE = 0.01      # Increase/decrease as needed
  EMPTY_SIZE = 0.1  # Make empties more visible
  ```

---

## 📊 Performance Tips

### Large Datasets
- Process sequences in batches (50-100 at a time)
- Use `np.savez_compressed()` for smaller files (already implemented)

### Blender Performance
- Hide empty collections after retargeting (not needed for playback)
- Use Blender's Simplify settings for viewport
- Cache animation data (Properties → Scene → Rigid Body World → Cache)

### Memory Optimization
```python
# Process one sequence at a time
import gc

for seq_dir in sequence_dirs:
    process_sequence(seq_dir)
    gc.collect()  # Free memory
```

---

## 🎨 Rendering Final Animation

1. **Setup Scene:**
   - Add lighting (3-point lighting recommended)
   - Add camera and frame your character
   - Set background (solid color or HDRI)

2. **Configure Render Settings:**
   - `Properties → Output Properties`
   - Set resolution (1920×1080 for HD)
   - Choose file format (MP4, PNG sequence, etc.)
   - Set frame range

3. **Render:**
   - `Render → Render Animation` or `Ctrl+F12`
   - Output saved to `/tmp/` by default (change in Output Properties)

---

## 📚 Technical Details

### Coordinate System Conversion

**OpenPose (2D image space):**
- Origin: Top-left corner
- X-axis: Right (0 → width)
- Y-axis: Down (0 → height)

**Blender (3D world space):**
- Origin: World center
- X-axis: Right
- Y-axis: Forward (depth)
- Z-axis: Up

**Conversion Applied:**
```python
blender_x = openpose_x * scale
blender_y = 0.0  # No depth info
blender_z = -openpose_y * scale  # Flip vertical
```

### Normalization

Coordinates are normalized relative to **shoulder center**:
```python
shoulder_center = (right_shoulder + left_shoulder) / 2
normalized_point = point - shoulder_center
```

Benefits:
- ✅ Translation-invariant (person can move in frame)
- ✅ More stable tracking
- ✅ Easier retargeting to different armatures

### Smoothing Algorithm

Temporal smoothing uses **uniform filter** (moving average):
```python
smoothed = uniform_filter1d(data, size=5, mode='nearest')
```

Only X and Y coordinates are smoothed; confidence values are preserved.

---

## 🚀 Next Steps

### Enhance the Pipeline

1. **Add 3D Pose Estimation:**
   - Use **VideoPose3D** or **MediaPipe** for depth estimation
   - Update Y-coordinate with depth data

2. **Train ML Model:**
   - Build text → sign language pose generator
   - Use this processed data as training set

3. **Facial Animation:**
   - Extract `face_keypoints_2d` from OpenPose
   - Map to facial blend shapes

4. **Hand Shape Recognition:**
   - Use hand keypoints for finger pose classification
   - Improve sign language accuracy

### Integration Ideas

- **Real-time Avatar:** Use MediaPipe Holistic for live tracking
- **Web Export:** Export as GLB for Three.js/A-Frame
- **VR/AR:** Import into Unity with XR toolkit
- **Animation Library:** Build database of sign animations

---

## 📝 License

These scripts are production-ready and can be used in commercial projects.
Ensure you have rights to use your OpenPose dataset.

---

## 🤝 Contributing

Improvements welcome:
- Support for other skeleton formats (MediaPipe, AlphaPose)
- Better bone mapping presets
- Automatic rig detection
- GPU-accelerated preprocessing

---

## 📧 Support

For issues:
1. Check Blender console for error messages (`Window → Toggle System Console`)
2. Verify OpenPose JSON structure matches expected format
3. Test with a single small sequence first

---

**Happy animating! 🎬**
