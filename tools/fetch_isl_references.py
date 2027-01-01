"""Fetch catalog references for local research, never for redistribution.

Requires yt-dlp. Source terms and attribution are in the tracked manifest.
Run: python tools/fetch_isl_references.py
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "models/signs/isl_reference_library.json").read_text(encoding="utf-8"))
    output = ROOT / "data/isl_references"
    output.mkdir(parents=True, exist_ok=True)

    def fetch(entry):
        name = entry["word"].replace(" ", "-")
        path = output / (name + ".mp4")
        reference = entry["reference"]
        if not path.exists():
            if reference.get("format") == "mp4":
                with urlopen(reference["url"], timeout=20) as response:
                    data = response.read()
                if hashlib.sha256(data).hexdigest() != reference["local_research_sha256"]:
                    raise ValueError(f"Publisher video changed: {name}")
                path.write_bytes(data)
            else:
                subprocess.run([
                    sys.executable, "-m", "yt_dlp", "--js-runtimes", "node",
                    "--no-playlist", "--socket-timeout", "20", "--retries", "1",
                    "-f", "136/134/bestvideo[ext=mp4]", "-o", str(path), reference["url"],
                ], check=True, capture_output=True)
        return {"id": entry["id"], "file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    words = set(sys.argv[1:])
    entries = [entry for entry in manifest["entries"] if not words or entry["word"] in words]
    if words - {entry["word"] for entry in entries}:
        raise ValueError("Unknown catalog words: " + ", ".join(sorted(words - {entry["word"] for entry in entries})))
    report = output / "acquisition.json"
    records = {record["id"]: record for record in json.loads(report.read_text(encoding="utf-8"))} if words and report.exists() else {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        fetched = list(pool.map(fetch, entries))
    records.update((record["id"], record) for record in fetched)
    report.write_text(json.dumps(list(records.values()), indent=2), encoding="utf-8")
    print(f"Fetched or checked {len(fetched)} official reference videos in {output}")


if __name__ == "__main__":
    main()
