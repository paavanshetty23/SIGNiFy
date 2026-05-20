# Sign Language Avatar System

## Project Overview

This project converts spoken English from YouTube videos into animated sign language using AI models and a 3D VRM avatar in Unity.

The system extracts audio from YouTube videos, converts speech into text, generates semantic gloss using an LLM, creates motion animations using QuickMagic AI, and finally plays those animations on a humanoid VRM avatar inside Unity.

The objective is to provide accessible sign language communication using AI-driven animation generation.

---

# Complete Pipeline

YouTube URL
↓
Audio Download
↓
Audio Conversion (.wav)
↓
Whisper Speech-to-Text
↓
English Transcript
↓
Semantic Gloss Generation (Groq AI LLM)
↓
Gloss Normalization
↓
QuickMagic AI Motion Generation
↓
FBX Export
↓
Unity Animation Import
↓
Animator Controller Playback
↓
VRM Avatar Animation

Output:

3D avatar performs sign language animation.

---

# System Architecture

Frontend:

- Unity 6.3 LTS
- VRM Avatar
- Animator Controller
- Animation Rigging Package
- UniGLTF

Backend:

- Flask Server
- Python

AI Models:

Speech Recognition:

- Whisper AI

Semantic Gloss Translation:

- Groq AI
- Model:
  llama-3.1-8b-instant

Motion Generation:

- QuickMagic AI and DeepMotion

---

# Avatar Creation

Avatar Tool:

```
VRoid Studio
```

Purpose:

Create humanoid 3D avatar for sign language playback.

Process:

1. Create avatar inside VRoid Studio

2. Customize:

- Hair
- Face
- Clothes
- Body proportions

3. Export avatar as:

```
.vrm
```

4. Import VRM into Unity

Required Unity Packages:

- VRM Package
- UniGLTF

Unity Import:

```
Assets
↓
Avatar_ai
↓
Avatar.vrm
```

Result:

Humanoid VRM avatar compatible with:

- Animator Controller
- Animation Rigging
- FBX Motion Retargeting

Additional Avatar Modifications:

- Shirt color changed for sign visibility
- Dark upper clothing for better hand contrast
- Animation Rigging added to reduce torso/skirt clipping

Purpose:

Improve sign readability and accessibility.

# Folder Structure

Assets/

Avatar_ai/

- VRM Avatar
- Materials
- Meshes
- BlendShapes
- Avatar Configuration

Animations/

- Generated Animation Clips (.anim)

FBX/

- Imported QuickMagic FBX Files

Controllers/

- SignController.controller

Scripts/

- GlossAnimationPlayer.cs
- MotionPlayer.cs
- JsonHelper.cs

StreamingAssets/

- JSON Landmark Motion Files

Scenes/

- MainScene.unity

Backend/

- server.py

---

# Installation

## Python Dependencies

Install:

```bash
pip install flask
pip install whisper
pip install torch
pip install transformers
pip install yt-dlp
pip install moviepy
pip install numpy
pip install pandas
pip install groq
```

---

# Unity Requirements

Unity Version:

```
Unity 6.3 LTS
```

Required Packages:

- VRM Package
- UniGLTF
- Animation Rigging
- Newtonsoft JSON

Install Animation Rigging:

Window
→ Package Manager

Search:

```
Animation Rigging
```

Install package.

---

# Backend Pipeline

## Step 1: YouTube Audio Extraction

Input:

```
YouTube URL
```

Example:

```
https://youtube.com/...
```

Process:

1. Download audio
2. Convert audio into WAV
3. Prepare for speech recognition

Libraries:

- yt-dlp
- moviepy

Output:

```
speech.wav
```

---

## Step 2: Speech To Text

Model:

```
Whisper AI
```

Purpose:

Convert speech into English transcript.

Example:

Input Audio:

```
Can you help me today?
```

Output:

```
can you help me today
```

---

# Step 3: Semantic Gloss Generation

LLM Provider:

```
Groq AI
```

Model:

```
llama-3.1-8b-instant
```

Purpose:

Convert English transcript into sign-language-friendly gloss.

Prompt Objectives:

- Remove filler words
- Preserve semantic meaning
- Simplify spoken grammar
- Convert English sentence structure into sign-friendly structure

Example:

English:

```
Can you help me today?
```

Gloss:

```
help me today
```

Example:

English:

```
I am going to school tomorrow
```

Gloss:

```
tomorrow school go
```

Example:

English:

```
She carefully reads a book every morning
```

Gloss:

```
she careful read book morning
```

---

# Step 4: Gloss Normalization

Purpose:

Map unavailable glosses to existing animations.

Example:

```python
def resolve_gloss(word):

    word = word.lower().strip()

    replacements = {

        "maths":"math",

        "analytic":"analyze",

        "creativity":"creative",

        "mornings":"morning",

        "vice":"vice_versa",

        "versa":"SKIP",

        "one":"single"

    }

    if word in replacements:
        return replacements[word]

    return word
```

Purpose:

- Case insensitive matching
- Gloss normalization
- Handle unavailable animations
- Merge same-sign words

Example:

```
one
↓
single
```

Example:

```
Maths
↓
math
```

---

# Step 5: Motion Generation

Tool:

```
QuickMagic AI
```

Process:

1. Generate gloss animation
2. Export FBX
3. Download FBX

Output:

```
.glb / .fbx motion files
```

---

# Step 6: Unity Import

Import FBX into:

```
Assets/FBX/
```

FBX Settings:

Rig:

```
Animation Type:
Humanoid
```

Animation:

```
Import Animation ✓
```

Warnings:

Example:

```
translation animation discarded
```

Safe to ignore.

---

# Animator Controller Setup

Create:

```
SignController
```

Create States:

```
idle
a
book
care
habit
love
single
wake
...
```

Drag .anim files into Animator.

Assign:

Avatar

↓

Animator

↓

Controller

↓

```
SignController
```

---

# GlossAnimationPlayer.cs

Purpose:

- Fetch gloss timeline from Flask backend
- Check animation availability
- Play matching animation

Features:

- Case insensitive playback
- Missing animation warnings
- Transition blending

Parameters:

Transition Time:

```
0.22
```

Speed Multiplier:

```
1
```

---

# Animation Rigging

Purpose:

Prevent:

- Hand entering torso
- Hand entering skirt
- Robotic arm movement

Setup:

Install:

```
Animation Rigging
```

Add:

```
Rig Builder
```

Create:

```
Rig
```

Create:

```
LeftArmIK
RightArmIK
```

Component:

```
Two Bone IK Constraint
```

LeftArmIK:

Root:

```
J_Bip_L_UpperArm
```

Mid:

```
J_Bip_L_LowerArm
```

Tip:

```
J_Bip_L_Hand
```

Target:

```
LeftHandTarget
```

Hint:

```
LeftElbowHint
```

RightArmIK:

Root:

```
J_Bip_R_UpperArm
```

Mid:

```
J_Bip_R_LowerArm
```

Tip:

```
J_Bip_R_Hand
```

Target:

```
RightHandTarget
```

Hint:

```
RightElbowHint
```

Target Positions:

LeftHandTarget:

```
X=-0.45
Y=1.2
Z=0.25
```

RightHandTarget:

```
X=0.45
Y=1.2
Z=0.25
```

LeftElbowHint:

```
X=-0.25
Y=1.15
Z=-0.15
```

RightElbowHint:

```
X=0.25
Y=1.15
Z=-0.15
```

IK Weight:

```
0.25
```

Purpose:

Maintain natural signing while reducing clipping.

---

# Avatar Adjustments

Problem:

Skin and shirt colors similar.

Solution:

Modify material colors inside Unity.

Body:

```
N00_000_00_Body_00_SKIN
```

Clothes:

```
N00_002_03_Tops_01_CLOTH
```

Adjust colors for visual clarity.

---

# Common Issues

## Animation Missing

Console:

```
Animation missing: care
```

Fix:

Missing .anim state.

Add animation into Animator.

---

## Animator Controller Missing

Console:

```
Animator is not playing AnimatorController
```

Fix:

Assign:

```
SignController
```

Inside:

Animator → Controller

---

## Robotic Motion

Cause:

IK Weight too high.

Fix:

```
0.29
```

---

## Hand Through Body

Fix:

Animation Rigging

Two Bone IK Constraint

---

## GPU Crash

Example:

```
D3D11 swapchain device reset
```

Fix:

- Restart Unity
- Reduce heavy workload
- Save frequently

---

# Future Improvements

- Dynamic IK adjustment
- Better collision handling
- Facial expressions
- Real-time animation generation
- Better transition smoothing
- Continuous sign blending

---

# AI Models Used

Speech Recognition:

```
Whisper AI
```

Semantic Gloss:

```
Groq AI
llama-3.1-8b-instant
```

Motion Generation:

```
QuickMagic AI and DeepMotion
```

Rendering:

```
Unity VRM
```

---

# Author

Project:

AI Sign Language Avatar System

Purpose:

Accessible communication using AI-powered sign language animation.
