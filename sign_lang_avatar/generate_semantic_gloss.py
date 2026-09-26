import json
import time
from openai import OpenAI

# -----------------------------------
# CONFIG
# -----------------------------------

client = OpenAI(
    api_key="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",
    base_url="https://api.groq.com/openai/v1"
)

MODEL = "llama-3.1-8b-instant"

# -----------------------------------
# LOAD WHISPER SEGMENTS
# -----------------------------------

with open("whisper_segments.json", "r", encoding="utf-8") as f:
    whisper_segments = json.load(f)

semantic_output = []

# -----------------------------------
# PROCESS
# -----------------------------------

for segment in whisper_segments:

    sentence = segment["text"]

    prompt = f"""
Convert English into concise semantic sign gloss.

Rules:
- Remove helper verbs
- Remove articles
- Keep semantic meaning
- Output uppercase gloss tokens only
- No punctuation
- Keep concise

Examples:

English:
"The man is searching for a book."

Gloss:
MAN SEARCH BOOK

English:
"Do not drink water."

Gloss:
NO DRINK WATER

Sentence:
"{sentence}"

Gloss:
"""

    try:

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2
        )

        gloss = response.choices[0].message.content.strip()

        semantic_output.append({
            "original": sentence,
            "semantic": gloss
        })

        print("\nINPUT :", sentence)
        print("GLOSS :", gloss)

        time.sleep(0.5)

    except Exception as e:

        print("ERROR:", e)
        break

# -----------------------------------
# SAVE OUTPUT
# -----------------------------------

with open("semantic_output.json", "w", encoding="utf-8") as f:
    json.dump(semantic_output, f, indent=4)

print("\nSemantic gloss generation complete.")