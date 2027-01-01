"""
Global settings for the SIGNiFy 3D sign language rendering system.
All paths, defaults, and tunable parameters are centralized here.
"""

from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path


@dataclass
class RenderSettings:
    """Core rendering configuration."""

    # Output
    output_format: str = "glb"  # "glb", "gltf", "blend"
    output_dir: str = "output"
    fps: int = 30
    resolution_x: int = 1920
    resolution_y: int = 1080

    # Animation timing
    frames_per_sign: int = 30        # Base frames for a single sign (~1 second at 30fps)
    transition_frames: int = 8       # Frames for inter-sign transitions
    hold_frames: int = 6             # Frames to hold at sign apex
    rest_frames: int = 10            # Frames for rest pose between sentences
    fingerspelling_frames_per_char: int = 9  # Per-character pacing for unknown words
    fingerspelling_hold_frames: int = 4       # Hold on final spelled character

    # Character
    character_scale: float = 1.0
    character_position: tuple = (0.0, 0.0, 0.0)
    character_yaw_degrees: float = 0.0  # Z-axis rotation for front-facing control

    # Scene
    background_color: tuple = (0.15, 0.15, 0.18, 1.0)  # Dark neutral
    camera_distance: float = 3.0
    camera_height: float = 1.5
    light_energy: float = 500.0


@dataclass
class LanguageSettings:
    """Sign language selection and fallback configuration."""

    primary_language: str = "isl"     # "isl", "bsl", "asl"
    demo_mode: bool = False
    fallback_language: str = "asl"    # Fallback when sign not found
    enable_fingerspelling: bool = True  # Fingerspell unknown words

    # Supported languages in priority order
    supported_languages: list = field(
        default_factory=lambda: ["isl", "bsl", "asl"]
    )

    # Whether to allow the system to use algorithmically composed
    # approximate fallback signs when an exact verified mapping is
    # missing. Composed approximations are always marked
    # `review_status='approximation'` and must be validated by a
    # human reviewer before being considered canonical.
    enable_approximate_fallbacks: bool = True

    # If true, generated fallback motions are only created when a
    # source-verified seed sign is available (prevents unsupported
    # motion synthesis from weak aliases).
    require_verified_source_for_generated_signs: bool = True

    # Convenience aliases used by the pipeline
    @property
    def primary(self) -> str:
        return self.primary_language

    @primary.setter
    def primary(self, value: str):
        self.primary_language = value

    @property
    def fallback_chain(self) -> list:
        """Return fallback languages (everything except primary)."""
        chain = [self.fallback_language]
        for lang in self.supported_languages:
            if lang != self.primary_language and lang not in chain:
                chain.append(lang)
        return chain


@dataclass
class SentimentSettings:
    """
    Sentiment processing configuration.

    NOTE: The sentiment analyzer is not yet built. These settings define
    the expected interface and default mappings. When the sentiment
    system is integrated, only this config and the SentimentAdapter
    need to change — the rest of the rendering pipeline is decoupled.
    """

    # Sentiment score range (normalized)
    score_min: float = -1.0
    score_max: float = 1.0

    # Thresholds for categorical mapping
    very_positive_threshold: float = 0.7
    positive_threshold: float = 0.3
    neutral_threshold: float = 0.3    # abs(score) < this → neutral
    negative_threshold: float = -0.3
    very_negative_threshold: float = -0.7

    # Facial expression intensity scaling
    expression_intensity_min: float = 0.0
    expression_intensity_max: float = 1.0

    # How much sentiment affects animation speed (1.0 = no effect)
    tempo_scale_positive: float = 1.1   # Slightly faster when happy
    tempo_scale_negative: float = 0.9   # Slightly slower when sad

    # Available sentiment labels (extensible)
    sentiment_labels: list = field(
        default_factory=lambda: [
            "very_positive", "positive", "neutral",
            "negative", "very_negative",
            "question", "emphasis", "surprise",
            "concerned", "anger", "urgent", "serious"
        ]
    )

    # Analyzer backend selection
    sentiment_backend: str = "lexicon"     # "lexicon", "auto", "simple", "neutral"
    enable_nlp_enrichment: bool = True     # attempt NLP enrichment if libs available
    negation_window_size: int = 3          # tokens ahead affected by a negation word

    # Convenience properties used by the animation engine
    @property
    def expression_intensity(self) -> float:
        return self.expression_intensity_max

    @property
    def tempo_scale_range(self) -> tuple:
        return (self.tempo_scale_negative, self.tempo_scale_positive)


@dataclass
class AppConfig:
    """Top-level application configuration."""

    render: RenderSettings = field(default_factory=RenderSettings)
    language: LanguageSettings = field(default_factory=LanguageSettings)
    sentiment: SentimentSettings = field(default_factory=SentimentSettings)

    # Paths (relative to models/ directory)
    models_dir: Optional[str] = None  # Auto-detected

    def __post_init__(self):
        if self.models_dir is None:
            self.models_dir = str(Path(__file__).parent.parent.resolve())

    @property
    def output_path(self) -> Path:
        return Path(self.models_dir) / self.render.output_dir

    @property
    def assets_path(self) -> Path:
        return Path(self.models_dir) / "assets"


# Global singleton instance
DEFAULT_CONFIG = AppConfig()


def get_config() -> AppConfig:
    """Get the global configuration instance."""
    return DEFAULT_CONFIG


def update_config(overrides=None, **kwargs) -> AppConfig:
    """
    Update config with runtime overrides.

    Accepts either a nested dict or flat kwargs:
        update_config({"render": {"fps": 24}})
        update_config(primary_language="bsl", fps=24)
    """
    config = get_config()

    # Handle nested dict form
    if overrides and isinstance(overrides, dict):
        for section, values in overrides.items():
            sub = getattr(config, section, None)
            if sub is not None and isinstance(values, dict):
                for k, v in values.items():
                    if hasattr(sub, k):
                        setattr(sub, k, v)
            elif hasattr(config, section):
                setattr(config, section, values)

    # Handle flat kwargs
    for key, value in kwargs.items():
        if hasattr(config.render, key):
            setattr(config.render, key, value)
        elif hasattr(config.language, key):
            setattr(config.language, key, value)
        elif hasattr(config.sentiment, key):
            setattr(config.sentiment, key, value)
        elif hasattr(config, key):
            setattr(config, key, value)

    return config
