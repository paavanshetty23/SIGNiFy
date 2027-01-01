"""Turn tracked faces into avatar expression channels, measured against the signer's own resting face."""
import gzip
import json
from pathlib import Path

import numpy as np

FACES = Path(__file__).resolve().parents[1] / 'data/auto-motion/faces'
MOUTH = ('smile', 'smile_closed', 'mouth_frown', 'mouth_open', 'mouth_teeth', 'mouth_round')
UPPER = ('brow_raise', 'brow_lower', 'brow_sad', 'eye_wide', 'eye_squint', 'blink')
CHANNELS = MOUTH + UPPER
# A typical resting face across the dictionary clips. Some signers start with a smile or a frown.
TYPICAL = {'corner': -.013, 'width': .55}


def load_faces(clip, sha256, folder=FACES):
    path = Path(folder) / f'{clip}.json.gz'
    if not path.exists():
        return None
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        data = json.load(handle)
    return data if data['source_sha256'] == sha256 else None


def measure(points):
    """Head-pose-free distances in units of the eye-corner distance."""
    p = {name: np.array(value) for name, value in points.items()}
    across = p['eye_left_out'] - p['eye_right_out']
    unit = np.linalg.norm(across)
    x = across / unit
    down = p['chin'] - p['forehead']
    y = down - x * (down @ x)
    y /= np.linalg.norm(y)
    size = lambda a, b: np.linalg.norm(p[a] - p[b]) / unit
    low = lambda a, b: ((p[a] - p[b]) @ y) / unit
    corners = (p['mouth_right'] + p['mouth_left']) / 2
    lips = (p['lip_top_in'] + p['lip_low_in']) / 2
    return {
        'open': size('lip_top_in', 'lip_low_in'), 'width': size('mouth_right', 'mouth_left'),
        'corner': ((lips - corners) @ y) / unit,  # Positive when the corners sit above the lips.
        'corner_nose': ((corners - p['nose_base']) @ y) / unit,
        'brow': (low('eye_right_in', 'brow_right_mid') + low('eye_left_in', 'brow_left_mid')) / 2,
        'brow_inner': (low('eye_right_in', 'brow_right_inner') + low('eye_left_in', 'brow_left_inner')) / 2,
        'brow_gap': size('brow_right_inner', 'brow_left_inner'),
        'eye': (size('eye_right_top', 'eye_right_low') / size('eye_right_out', 'eye_right_in') + size('eye_left_top', 'eye_left_low') / size('eye_left_out', 'eye_left_in')) / 2}


def series(data):
    frames = data['frames']
    seen = np.array([f is not None for f in frames])
    if seen.sum() < 8:
        return None
    names = None
    rows = []
    for frame in frames:
        m = measure(frame['points']) if frame else None
        names = names or (list(m) if m else None)
        rows.append(m)
    values = {n: np.array([r[n] if r else np.nan for r in rows]) for n in names}
    hidden = {part: np.array([bool(f) and part in f['covered'] for f in frames]) for part in ('mouth', 'eyes')}
    return values, seen, hidden


def ramp(value, low, high):
    return np.clip((value - low) / (high - low), 0, 1)


def smooth(values, sigma):
    radius = max(1, int(3 * sigma))
    kernel = np.exp(-.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    return np.convolve(np.pad(values, radius, mode='edge'), kernel / kernel.sum(), 'valid')


def expressions(data, active):
    """Channel values from 0 to 1 for every video frame, or None when the face was not seen."""
    measured = series(data)
    if measured is None:
        return None
    values, seen, hidden = measured
    count, (start, end) = len(seen), active
    index = np.arange(count)
    # The resting face: frames well before and after the sign.
    rest = (index < max(4, .6 * start)) | (index > min(count - 4, end + .6 * (count - end)))
    change, resting = {}, {}
    for name, raw in values.items():
        part = 'mouth' if name in ('open', 'width', 'corner', 'corner_nose') else 'eyes'
        good = seen & ~hidden[part]
        if good.sum() < 8:
            good = seen
        filled = np.interp(index, index[good], raw[good])
        base = filled[rest & good] if (rest & good).sum() >= 4 else filled[good]
        resting[name] = float(np.median(base))
        change[name] = smooth(filled - resting[name], data['fps'] * (.03 if name == 'eye' else .05))
    opened = np.maximum(change['open'], 0)
    # Opening the mouth drops the lower lip, which alone makes the corners look raised.
    # A signer who starts out smiling is still smiling; one with a downturned mouth is usually just at rest.
    usual = resting['corner'] - TYPICAL['corner']
    corner = change['corner'] + (.8 if usual > 0 else .2) * usual
    # The lower lip's share of the drop varies, so each reading takes the cautious end.
    raised, lowered = corner - .5 * opened, corner - .25 * opened
    width = change['width'] + .25 * (resting['width'] - TYPICAL['width'])
    brow = (change['brow'] + change['brow_inner']) / 2
    lower = ramp(-brow, .012, .042)
    smile = ramp(raised + .25 * np.maximum(width, 0), .012, .045) * (1 - ramp(-brow, .008, .022))
    parted = ramp(opened, .05, .11)
    down = ramp(-lowered, .010, .035)
    teeth = ramp(width, .02, .07) * parted * (1 - smile)
    # Lowered brows read as sadness with a closed, turned-down mouth, otherwise as effort or anger.
    # A closed mouth stretched sideways under lowered brows is a wince, as in SORRY.
    sad = np.maximum(lower * np.maximum(ramp(-lowered, .005, .02), ramp(width, .01, .03)) * (1 - parted), ramp(change['brow_inner'] - change['brow'], .006, .02) * .8)
    out = {
        'smile': smile * parted, 'smile_closed': smile * (1 - parted), 'mouth_frown': down * (1 - .6 * parted),
        'mouth_teeth': teeth, 'mouth_open': ramp(opened, .03, .22) * (1 - teeth) * (1 - smile * parted),
        'mouth_round': ramp(-width, .03, .10) * (1 - parted),
        'brow_raise': ramp(brow, .012, .050), 'brow_lower': lower * (1 - sad), 'brow_sad': sad,
        'eye_wide': ramp(change['eye'], .045, .11), 'eye_squint': ramp(-change['eye'], .03, .11), 'blink': ramp(-change['eye'], .11, .22)}
    return {name: np.clip(out[name], 0, 1) for name in CHANNELS}
