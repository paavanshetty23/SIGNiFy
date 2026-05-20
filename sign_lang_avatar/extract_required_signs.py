import json

# -----------------------------------
# LOAD GLOSS TIMELINE
# -----------------------------------

with open("gloss_timeline.json", "r", encoding="utf-8") as f:
    timeline = json.load(f)

required_signs = set()

# -----------------------------------
# EXTRACT UNIQUE GLOSSES
# -----------------------------------

for item in timeline:

    gloss = item["gloss"].upper()

    required_signs.add(gloss)

# -----------------------------------
# SORT
# -----------------------------------

required_signs = sorted(list(required_signs))

# -----------------------------------
# SAVE
# -----------------------------------

with open("required_signs.json", "w", encoding="utf-8") as f:
    json.dump(required_signs, f, indent=4)

print("\nRequired Signs:\n")

for sign in required_signs:
    print(sign)

print(f"\nTotal signs needed: {len(required_signs)}")