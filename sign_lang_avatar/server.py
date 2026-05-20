from flask import Flask, jsonify
import json

from resolve_gloss import resolve_gloss

app = Flask(__name__)

# ==========================================
# LOAD TIMELINE
# ==========================================

with open(
    "gloss_timeline.json",
    "r",
    encoding="utf-8"
) as f:

    timeline = json.load(f)

# ==========================================
# API
# ==========================================

@app.route("/gloss")

def get_gloss():

    resolved_timeline = []

    i = 0

    while i < len(timeline):

        item = timeline[i]

        gloss = item["gloss"].lower().strip()

        # ==========================================
        # TARUN FINGERSPELL
        # ==========================================

        if gloss == "tarun":

            letters = [
                "T",
                "A",
                "R",
                "U",
                "N"
            ]

            total_duration = (
                item["end"] - item["start"]
            )

            step = total_duration / len(letters)

            current = item["start"]

            for letter in letters:

                resolved_timeline.append({

                    "gloss": letter,

                    "start": round(current, 2),

                    "end": round(current + step, 2)
                })

                current += step

            i += 1
            continue

        # ==========================================
        # VICE VERSA MERGE
        # ==========================================

        if (
            gloss == "vice"
            and i + 1 < len(timeline)
            and timeline[i + 1]["gloss"].lower().strip() == "versa"
        ):

            merged_entry = {

                "gloss": "vice_versa",

                "start": item["start"],

                "end": timeline[i + 1]["end"]
            }

            resolved_timeline.append(
                merged_entry
            )

            i += 2
            continue

        # ==========================================
        # NORMAL GLOSS RESOLUTION
        # ==========================================

        resolved_gloss = resolve_gloss(
            gloss
        )

        # ==========================================
        # SKIP INVALID GLOSSES
        # ==========================================

        if resolved_gloss == "SKIP":

            i += 1
            continue

        # ==========================================
        # ADD NORMAL ENTRY
        # ==========================================

        resolved_timeline.append({

            "gloss": resolved_gloss,

            "start": item["start"],

            "end": item["end"]
        })

        i += 1

    return jsonify(
        resolved_timeline
    )

# ==========================================
# RUN SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000
    )