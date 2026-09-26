def resolve_gloss(word):

    word = word.lower().strip()

    # ==========================================
    # SAME SIGN MAPPINGS
    # ==========================================

    replacements = {

        # math
        "maths": "math",

        # analyze
        "analytic": "analyze",

        # creative
        "creativity": "creative",

        # morning
        "mornings": "morning",

        # vice versa
        "vice": "vice_versa",
        "versa": "SKIP",

        # single
        "single": "one"
    }

    # ==========================================
    # APPLY REPLACEMENT
    # ==========================================

    if word in replacements:
        return replacements[word]

    # ==========================================
    # DEFAULT
    # ==========================================

    return word