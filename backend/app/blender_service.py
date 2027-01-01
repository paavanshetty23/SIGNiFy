"""
Blender render service for generating GLB assets from transcript text.
"""
from __future__ import annotations

import asyncio
import os
import json
import sys
from pathlib import Path

from .utils import get_storage_dir


class GrammarPlanBlocked(RuntimeError):
    def __init__(self, plan):
        super().__init__('Sentence animation needs resources or review; inspect the grammar plan.')
        self.plan = plan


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

    def plan_text(self, text, segments=None, mode='grammar', tone=None):
        """Plan the signs, and give each sentence one tone: detected, or chosen by the user."""
        if str(self.model_root) not in sys.path:
            sys.path.insert(0, str(self.model_root))
        from pipeline.planner import plan_text
        return plan_text(text, segments, mode, tone)

    async def render_text_to_glb(self, job_id: str, text: str, language: str = "isl", segments=None, mode='grammar',
                                 allow_reference_preview=False, tone=None) -> Path:
        """Render transcript text into a GLB file and return output path."""
        output_path = get_storage_dir().resolve() / f"{job_id}.glb"

        compact_text = " ".join((text or "").split())
        if not compact_text:
            raise RuntimeError("Cannot render empty transcript")
        too_long = len(compact_text) > self.max_text_chars
        if too_long and not allow_reference_preview:
            raise RuntimeError(f"Demo supports up to {self.max_text_chars} transcript characters. Please upload a shorter clip.")
        if language != "isl":
            raise RuntimeError("This demonstration supports ISL only.")
        if str(self.model_root) not in sys.path:
            sys.path.insert(0, str(self.model_root))
        plan = self.plan_text(compact_text, segments, mode, tone)
        preview_units = []
        preview_scope = None
        if allow_reference_preview and (not plan['can_render'] or too_long):
            from pipeline.signing_space import select_preview
            preview_scope, preview_units = select_preview(plan)
        if not plan['can_render'] and not preview_units:
            raise GrammarPlanBlocked(plan)
        if too_long and not preview_units:
            raise RuntimeError(f"Demo supports up to {self.max_text_chars} transcript characters. Please upload a shorter clip.")
        if not self.enabled:
            raise RuntimeError('BLENDER_ENABLED=false')
        if not self.run_script.exists():
            raise RuntimeError(f'Render script not found: {self.run_script}')
        input_path = output_path.with_suffix(".render.json")
        payload = {"words": preview_units or plan['units'], "language": "isl", "demo_isl": True}
        if preview_units:
            payload['reference_plan'] = plan
            payload['preview_scope'] = preview_scope
        else:
            payload['grammar_plan'] = plan
        input_path.write_text(json.dumps(payload), encoding="utf-8")

        cmd = [
            self.blender_path,
            "--background",
            "--python-exit-code", "1",
            "--python",
            str(self.run_script),
            "--",
            "--input",
            str(input_path.resolve()),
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
            await process.communicate()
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

        if not output_path.with_suffix(".metadata.json").exists():
            raise RuntimeError("Blender did not produce animation timing metadata.")
        return output_path
