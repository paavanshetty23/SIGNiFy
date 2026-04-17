import bpy
import traceback

# ============================================================
# FINAL SIGN LANGUAGE RETARGETER (With Offset & Anatomical Mapping)
# ============================================================

# CONFIGURATION
# Ensure your armature is named exactly this in the Outliner
ARMATURE_NAME = "Armature" 

def get_bone(arm, name):
    """Helper to find Mixamo bones with standard prefixes."""
    variants = [name, f"mixamorig:{name}"]
    for v in variants:
        if v in arm.pose.bones:
            return arm.pose.bones[v]
    return None

def find_target_obj(search_term):
    """Searches for OpenPose empties (handles .003 suffixes and case)."""
    search_term = search_term.lower()
    for obj in bpy.data.objects:
        if search_term in obj.name.lower():
            return obj
    return None

def connect_fingers_and_hands():
    print("\n" + "="*40)
    print("STARTING SIGN LANGUAGE RETARGET")
    print("="*40)

    # 1. Get the Armature
    arm = bpy.data.objects.get(ARMATURE_NAME)
    if not arm:
        arm = bpy.context.active_object
        if not arm or arm.type != 'ARMATURE':
            print(f"ERROR: Armature '{ARMATURE_NAME}' not found. Select it first.")
            return

    # 2. Set to Pose Mode
    bpy.ops.object.mode_set(mode='POSE')
    
    # 3. Mapping Tables
    # Joint Map: Bone Numbers -> Anatomical Names found in your Outliner
    joint_map = {"1": "MCP", "2": "PIP", "3": "DIP"}
    fingers = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
    sides = [("Right", "R"), ("Left", "L")]

    success_count = 0

    for full, s in sides:
        # --- PART A: Wrist/Hand Control (IK) ---
        hand_bone = get_bone(arm, f"{full}Hand")
        wrist_target = find_target_obj(f"Body_{s}Wrist")
        
        if hand_bone and wrist_target:
            # Clear old constraints to prevent stacking
            for c in list(hand_bone.constraints): 
                hand_bone.constraints.remove(c)
            
            ik = hand_bone.constraints.new('IK')
            ik.target = wrist_target
            ik.chain_count = 2 # Affects Forearm and Upper Arm
            print(f"Connected Wrist: {hand_bone.name} -> {wrist_target.name}")

        # --- PART B: Finger Mapping (Copy Location with Offset) ---
        for f in fingers:
            for b_num, anat in joint_map.items():
                bone_name = f"{full}Hand{f}{b_num}"
                target_search = f"{s}Hand_{f}_{anat}"
                
                bone = get_bone(arm, bone_name)
                target = find_target_obj(target_search)
                
                if bone and target:
                    # Clear old constraints
                    for c in list(bone.constraints): 
                        bone.constraints.remove(c)
                    
                    con = bone.constraints.new('COPY_LOCATION')
                    con.target = target
                    
                    # REMEDY: Use Offset to prevent "breaking" if arms were manually posed
                    con.use_offset = True 
                    
                    success_count += 1
                    print(f"Linked: {bone.name} -> {target.name}")

    print("="*40)
    print(f"PROCESS FINISHED: {success_count} finger joints connected.")
    print("Next step: Scrub the timeline to check motion.")
    print("="*40)

# Run the function
if __name__ == "__main__":
    try:
        connect_fingers_and_hands()
    except Exception:
        traceback.print_exc()