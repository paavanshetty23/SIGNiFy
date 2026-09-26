from faster_whisper import WhisperModel
import json

model = WhisperModel("medium", device="cpu")

segments, info = model.transcribe("audio.wav")

segments_list = []

with open("raw_segments.txt","w",encoding="utf-8") as f:

    for segment in segments:

        text = segment.text.strip()

        f.write(text + "\n")

        segments_list.append({
            "start": segment.start,
            "end": segment.end,
            "text": text
        })


# NEW FILE (timestamps)
with open("whisper_segments.json","w",encoding="utf-8") as f:
    json.dump(segments_list,f,indent=4)

print("Speech to text completed.")