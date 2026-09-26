import json
import os
import shutil

# ==========================================
# REQUIRED SIGNS
# ==========================================

SIGNS = [

    "adult",
    "accept",
    "single",
    "choose",
    "answer",
    "memorize",
    "challenge",
    "morning",
    "out",
    "believe",
    "experiment",
    "for",
    "better",
    "hate",
    "plan",
    "schedule",
    "then",
    "analyze",
    "math",
    "change",
    "early",
    "all",
    "away",
    "day",
    "fact",
    "give",
    "now",
    "people",
    "today",
    "what",
    "when",
    "you"
]

# ==========================================
# PATHS
# ==========================================

WLASL_JSON = r"C:\wlasl_sign_dataset\wlasl-processed\WLASL_v0.3.json"

VIDEOS_FOLDER = r"C:\wlasl_sign_dataset\wlasl-processed\videos"

OUTPUT_FOLDER = "kaggle_signs"

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)

# ==========================================
# LOAD JSON
# ==========================================

with open(
    WLASL_JSON,
    "r",
    encoding="utf-8"
) as f:

    data = json.load(f)

# ==========================================
# COPY VIDEOS
# ==========================================

copied = 0

for target_sign in SIGNS:

    found = False

    for entry in data:

        gloss = entry["gloss"].lower().strip()

        if gloss != target_sign:
            continue

        instances = entry.get(
            "instances",
            []
        )

        if len(instances) == 0:
            continue

        # use first instance
        video_id = str(
            instances[0]["video_id"]
        )

        # search local files
        for file in os.listdir(VIDEOS_FOLDER):

            filename_no_ext = os.path.splitext(file)[0]

            try:

                if int(filename_no_ext) == int(video_id):

                    source_path = os.path.join(
                        VIDEOS_FOLDER,
                        file
                    )

                    destination_path = os.path.join(
                        OUTPUT_FOLDER,
                        f"{target_sign}.mp4"
                    )

                    shutil.copy(
                        source_path,
                        destination_path
                    )

                    print(
                        "COPIED:",
                        target_sign
                    )

                    copied += 1
                    found = True
                    break

            except:
                pass

        if found:
            break

    if not found:

        print(
            "NOT FOUND:",
            target_sign
        )

# ==========================================
# DONE
# ==========================================

print("\n================================")
print("TOTAL COPIED:", copied)
print("================================")