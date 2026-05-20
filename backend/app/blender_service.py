"""
Blender render service for generating GLB assets from transcript text.
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

from .utils import get_storage_dir


class BlenderService:
    """Wrapper for Blender subprocess-based GLB rendering."""

    def __init__(self):
        self.enabled = os.getenv("BLENDER_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
        self.blender_path = os.getenv("BLENDER_PATH", "blender")
        self.sentiment_mode = os.getenv("BLENDER_SENTIMENT_MODE", "lexicon")
        self.timeout_seconds = int(os.getenv("BLENDER_TIMEOUT", "300"))
        self.max_text_chars = int(os.getenv("MAX_RENDER_TEXT_CHARS", "1200"))

        default_model_root = Path(__file__).resolve().parents[2] / "models"
        configured_model_root = Path(os.getenv("MODEL_ROOT", str(default_model_root))).resolve()
        self.model_root, self.run_script = self._resolve_render_paths(configured_model_root)

    def _resolve_render_paths(self, configured_model_root: Path) -> tuple[Path, Path]:
        """Resolve model root and render script for both dev and production layouts."""
        candidate_roots = [
            configured_model_root,
            configured_model_root.parent / "models",
            Path("/app/models"),
            Path("/models"),
            Path.cwd() / "models",
        ]

        seen = set()
        for root in candidate_roots:
            root = root.resolve()
            if root in seen:
                continue
            seen.add(root)
            run_script = root / "run_render.py"
            if run_script.exists():
                return root, run_script

        # Preserve configured/default paths in error messages for easier diagnosis.
        return configured_model_root, configured_model_root / "run_render.py"

    async def render_text_to_glb(self, job_id: str, text: str, language: str = "isl") -> Path:
        """Render transcript text into a GLB file and return output path."""
        if not self.enabled:
            raise RuntimeError("BLENDER_ENABLED=false")

        if not self.run_script.exists():
            raise RuntimeError(f"Render script not found: {self.run_script}")

        output_path = get_storage_dir() / f"{job_id}.glb"

        compact_text = " ".join((text or "").split())
        if not compact_text:
            raise RuntimeError("Cannot render empty transcript")
        compact_text = compact_text[: self.max_text_chars]

        cmd = [
            self.blender_path,
            "--background",
            "--python",
            str(self.run_script),
            "--",
            "--text",
            compact_text,
            "--language",
            language,
            "--sentiment-mode",
            self.sentiment_mode,
            "--output",
            str(output_path),
            "--format",
            "glb",
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=str(self.model_root.parent),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            process.kill()
            raise RuntimeError(f"Blender render timed out after {self.timeout_seconds}s")

        stdout_text = stdout.decode(errors="replace")
        stderr_text = stderr.decode(errors="replace")
        stdout_tail = stdout_text[-1200:]
        stderr_tail = stderr_text[-1200:]

        if "Traceback (most recent call last)" in stdout_text or "Traceback (most recent call last)" in stderr_text:
            raise RuntimeError(
                "Blender render reported a Python traceback: "
                f"{stderr_tail or stdout_tail}"
            )

        if process.returncode != 0:
            raise RuntimeError(f"Blender render failed ({process.returncode}): {stderr_tail or stdout_tail}")

        if not output_path.exists():
            raise RuntimeError(
                "Blender completed without producing GLB output. "
                f"Expected: {output_path}. Blender output: {stdout_tail or stderr_tail}"
            )

        return output_path