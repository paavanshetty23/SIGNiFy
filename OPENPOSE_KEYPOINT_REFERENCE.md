# OpenPose Keypoint Reference
# Visual guide to OpenPose BODY_25 model keypoint indices

## Body Keypoints (25 joints)

### Index Map

```
         0 (Nose)
        / \
   15 /   \ 16
  (REye)  (LEye)
      |   |
   17 |   | 18
  (REar) (LEar)
       \ /
        1 (Neck)
        |
   2----+----5
(RShoulder) (LShoulder)
   |         |
   3         6
(RElbow)  (LElbow)
   |         |
   4         7
(RWrist)  (LWrist)
        |
        8 (MidHip)
       / \
   9 /   \ 12
(RHip)   (LHip)
  |         |
  10        13
(RKnee)  (LKnee)
  |         |
  11        14
(RAnkle) (LAnkle)
  |\        /|
  | 22  19  |
  | |   |   |
  24 23 20  21
(RHeel) (LHeel)
(RSmallToe) (LSmallToe)
(RBigToe) (LBigToe)
```

### Complete List

| Index | Joint Name    | Description              |
|-------|---------------|--------------------------|
| 0     | Nose          | Nose tip                 |
| 1     | Neck          | Base of neck             |
| 2     | RShoulder     | Right shoulder           |
| 3     | RElbow        | Right elbow              |
| 4     | RWrist        | Right wrist              |
| 5     | LShoulder     | Left shoulder            |
| 6     | LElbow        | Left elbow               |
| 7     | LWrist        | Left wrist               |
| 8     | MidHip        | Center of hips           |
| 9     | RHip          | Right hip                |
| 10    | RKnee         | Right knee               |
| 11    | RAnkle        | Right ankle              |
| 12    | LHip          | Left hip                 |
| 13    | LKnee         | Left knee                |
| 14    | LAnkle        | Left ankle               |
| 15    | REye          | Right eye                |
| 16    | LEye          | Left eye                 |
| 17    | REar          | Right ear                |
| 18    | LEar          | Left ear                 |
| 19    | LBigToe       | Left big toe             |
| 20    | LSmallToe     | Left small toe           |
| 21    | LHeel         | Left heel                |
| 22    | RBigToe       | Right big toe            |
| 23    | RSmallToe     | Right small toe          |
| 24    | RHeel         | Right heel               |

---

## Hand Keypoints (21 joints per hand)

### Hand Structure

```
       0 (Wrist)
      /|\
     / | \
    /  |  \
   1   5   9  13  17
(Thumb)(Index)(Middle)(Ring)(Pinky)
   |   |   |   |   |
   2   6  10  14  18
(CMC) (MCP)(MCP)(MCP)(MCP)
   |   |   |   |   |
   3   7  11  15  19
(MCP) (PIP)(PIP)(PIP)(PIP)
   |   |   |   |   |
   4   8  12  16  20
(IP) (DIP)(DIP)(DIP)(DIP)
 Tip  Tip Tip Tip Tip
```

### Complete List

| Index | Joint Name     | Description                  |
|-------|----------------|------------------------------|
| 0     | Wrist          | Wrist base                   |
| 1     | Thumb_CMC      | Thumb carpometacarpal        |
| 2     | Thumb_MCP      | Thumb metacarpophalangeal    |
| 3     | Thumb_IP       | Thumb interphalangeal        |
| 4     | Thumb_Tip      | Thumb tip                    |
| 5     | Index_MCP      | Index metacarpophalangeal    |
| 6     | Index_PIP      | Index prox. interphalangeal  |
| 7     | Index_DIP      | Index dist. interphalangeal  |
| 8     | Index_Tip      | Index fingertip              |
| 9     | Middle_MCP     | Middle metacarpophalangeal   |
| 10    | Middle_PIP     | Middle prox. interphalangeal |
| 11    | Middle_DIP     | Middle dist. interphalangeal |
| 12    | Middle_Tip     | Middle fingertip             |
| 13    | Ring_MCP       | Ring metacarpophalangeal     |
| 14    | Ring_PIP       | Ring prox. interphalangeal   |
| 15    | Ring_DIP       | Ring dist. interphalangeal   |
| 16    | Ring_Tip       | Ring fingertip               |
| 17    | Pinky_MCP      | Pinky metacarpophalangeal    |
| 18    | Pinky_PIP      | Pinky prox. interphalangeal  |
| 19    | Pinky_DIP      | Pinky dist. interphalangeal  |
| 20    | Pinky_Tip      | Pinky fingertip              |

---

## Data Format

Each keypoint is stored as **3 values**: `[x, y, confidence]`

### Example JSON Structure

```json
{
  "version": 1.3,
  "people": [
    {
      "person_id": [-1],
      "pose_keypoints_2d": [
        x0, y0, c0,    // Nose
        x1, y1, c1,    // Neck
        x2, y2, c2,    // Right Shoulder
        ...            // 25 joints total = 75 values
      ],
      "hand_left_keypoints_2d": [
        x0, y0, c0,    // Wrist
        x1, y1, c1,    // Thumb CMC
        ...            // 21 joints = 63 values
      ],
      "hand_right_keypoints_2d": [
        x0, y0, c0,    // Wrist
        ...            // 21 joints = 63 values
      ],
      "face_keypoints_2d": [
        ...            // 70 joints = 210 values (optional)
      ]
    }
  ]
}
```

### Confidence Values

- **0.0**: No detection / joint not visible
- **0.0 - 0.5**: Low confidence (possibly occluded)
- **0.5 - 0.8**: Medium confidence
- **0.8 - 1.0**: High confidence (clear detection)

**Recommended threshold:** `0.1` (used in preprocessing script)

---

## Important Joints for Sign Language

### Critical Upper Body Joints

```
Priority 1 (Essential):
  1  - Neck
  2  - Right Shoulder
  5  - Left Shoulder
  3  - Right Elbow
  6  - Left Elbow
  4  - Right Wrist
  7  - Left Wrist

Priority 2 (Important):
  0  - Nose (head position)
  15 - Right Eye
  16 - Left Eye

Priority 3 (Context):
  8  - Mid Hip (body center)
  17 - Right Ear
  18 - Left Ear
```

### Hand Configuration

All 21 hand joints are important for sign language as hand shapes are critical for meaning differentiation.

**Key hand positions:**
- Fingertips (indices: 4, 8, 12, 16, 20)
- Palm base (wrist: 0)
- Knuckles (MCP joints: 2, 5, 9, 13, 17)

---

## Coordinate System

### OpenPose (2D Image Space)

```
(0,0) ────────────> X (right)
  |
  |      Image Frame
  |
  v
  Y (down)

Example:
  Image size: 1920×1080
  X range: 0 - 1920 pixels
  Y range: 0 - 1080 pixels
```

### After Preprocessing (Normalized)

Coordinates are normalized relative to shoulder center:

```
Shoulder Center = (Right Shoulder + Left Shoulder) / 2

Normalized X = Original X - Shoulder Center X
Normalized Y = Original Y - Shoulder Center Y

Range: approximately -500 to +500 pixels
       (depending on person size in frame)
```

### In Blender (3D World Space)

```
         Z (up)
         |
         |
         +-────> X (right)
        /
       /
      Y (forward/depth)

Conversion:
  Blender X = Normalized X × scale
  Blender Y = 0 (no depth from 2D)
  Blender Z = -Normalized Y × scale  (flip vertical)
  
Default scale: 0.01 (1 pixel = 0.01 Blender units)
```

---

## Skeleton Connections (for visualization)

### Body Pairs (which joints connect)

```python
BODY_PAIRS = [
    (0, 1),     # Nose → Neck
    (1, 2),     # Neck → Right Shoulder
    (2, 3),     # Right Shoulder → Right Elbow
    (3, 4),     # Right Elbow → Right Wrist
    (1, 5),     # Neck → Left Shoulder
    (5, 6),     # Left Shoulder → Left Elbow
    (6, 7),     # Left Elbow → Left Wrist
    (1, 8),     # Neck → Mid Hip
    (8, 9),     # Mid Hip → Right Hip
    (9, 10),    # Right Hip → Right Knee
    (10, 11),   # Right Knee → Right Ankle
    (8, 12),    # Mid Hip → Left Hip
    (12, 13),   # Left Hip → Left Knee
    (13, 14),   # Left Knee → Left Ankle
    (0, 15),    # Nose → Right Eye
    (15, 17),   # Right Eye → Right Ear
    (0, 16),    # Nose → Left Eye
    (16, 18),   # Left Eye → Left Ear
]
```

### Hand Pairs (finger chains)

```python
# Thumb chain
THUMB_PAIRS = [(0,1), (1,2), (2,3), (3,4)]

# Index finger chain
INDEX_PAIRS = [(0,5), (5,6), (6,7), (7,8)]

# Middle finger chain
MIDDLE_PAIRS = [(0,9), (9,10), (10,11), (11,12)]

# Ring finger chain
RING_PAIRS = [(0,13), (13,14), (14,15), (15,16)]

# Pinky finger chain
PINKY_PAIRS = [(0,17), (17,18), (18,19), (19,20)]
```

---

## Usage in Code

### Accessing Specific Joints

```python
# In preprocessing script
NECK = 1
RIGHT_SHOULDER = 2
RIGHT_ELBOW = 3
RIGHT_WRIST = 4
LEFT_SHOULDER = 5
LEFT_ELBOW = 6
LEFT_WRIST = 7

# Get wrist position from body keypoints
body_keypoints = data['body']  # shape: (frames, 25, 3)
right_wrist_x = body_keypoints[frame_idx, RIGHT_WRIST, 0]
right_wrist_y = body_keypoints[frame_idx, RIGHT_WRIST, 1]
right_wrist_conf = body_keypoints[frame_idx, RIGHT_WRIST, 2]
```

### Checking Detection Quality

```python
# Check if joint is reliably detected
MIN_CONFIDENCE = 0.1

if keypoint[2] > MIN_CONFIDENCE:
    # Use this keypoint
    x, y = keypoint[0], keypoint[1]
else:
    # Low confidence - interpolate or skip
    pass
```

---

## References

- **OpenPose GitHub:** https://github.com/CMU-Perceptual-Computing-Lab/openpose
- **Output Format:** https://github.com/CMU-Perceptual-Computing-Lab/openpose/blob/master/doc/02_output.md
- **BODY_25 Model:** https://github.com/CMU-Perceptual-Computing-Lab/openpose/blob/master/doc/04_output.md

---

**Quick reminder:** 
- Body = 25 joints × 3 = 75 values
- Hand = 21 joints × 3 = 63 values
- Face = 70 joints × 3 = 210 values (optional)
