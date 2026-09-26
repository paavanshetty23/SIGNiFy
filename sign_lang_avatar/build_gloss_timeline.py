import json

with open("semantic_output.json","r",encoding="utf-8") as f:
    semantic_data = json.load(f)

with open("whisper_segments.json","r",encoding="utf-8") as f:
    whisper_data = json.load(f)

timeline = []

for i in range(len(semantic_data)):

    start = whisper_data[i]["start"]
    end = whisper_data[i]["end"]

    words = semantic_data[i]["semantic"].split()

    if len(words) == 0:
        continue

    duration = end - start
    step = duration / len(words)

    current = start

    for word in words:

        entry = {
            "gloss": word,
            "start": round(current,2),
            "end": round(current + step,2)
        }

        timeline.append(entry)

        current += step

with open("gloss_timeline.json","w",encoding="utf-8") as f:
    json.dump(timeline,f,indent=4)

print("Gloss timeline generated.")