import json
import os
import shutil

# -----------------------------------
# PATHS
# -----------------------------------

WLASL_JSON = r"C:\wlasl_sign_dataset\wlasl-processed\WLASL_v0.3.json"

VIDEOS_FOLDER = r"C:\wlasl_sign_dataset\wlasl-processed\videos"

OUTPUT_FOLDER = "required_videos"

# -----------------------------------
# CREATE OUTPUT FOLDER
# -----------------------------------

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# -----------------------------------
# LOAD REQUIRED SIGNS
# -----------------------------------

with open("required_signs.json", "r", encoding="utf-8") as f:
    required_signs = json.load(f)

required_signs = set([s.upper() for s in required_signs])

# -----------------------------------
# LOAD WLASL DATA
# -----------------------------------

with open(WLASL_JSON, "r", encoding="utf-8") as f:
    wlasl_data = json.load(f)

# -----------------------------------
# FIND + COPY VIDEOS
# -----------------------------------

found = 0

for item in wlasl_data:

    gloss = item["gloss"].upper()

    if gloss in required_signs:

        instances = item["instances"]

        if len(instances) == 0:
            continue

        video_id = instances[0]["video_id"]

        source_video = os.path.join(
            VIDEOS_FOLDER,
            f"{video_id}.mp4"
        )

        if os.path.exists(source_video):

            destination_video = os.path.join(
                OUTPUT_FOLDER,
                f"{gloss}.mp4"
            )

            shutil.copy(source_video, destination_video)

            print(f"Copied: {gloss}")

            found += 1

print(f"\nTotal copied: {found}")