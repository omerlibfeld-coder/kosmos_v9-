"""
KOSMOS V9 - Self-Contained Biomarker Discovery Pipeline
========================================================

Claude orchestrates the 8-block, 23-phase pipeline using this self-contained module.

Key V9 Innovations:
- Block C: Control Theory (Observability Analysis)
- Block D: Causal Inference (PC Algorithm, MR)
- 7-Factor Scoring (adds Observability 20%, Causality 10%)
- Block H: Validation Engine

Usage:
    Read WORLD_MODEL_KOSMOS_V9.md for orchestration instructions.
"""

__version__ = "9.0.0"
__author__ = "KOSMOS Team"

from .models.world_model import KosmosV9WorldModel
from .utils.scoring_engine import SevenFactorScorer

__all__ = [
    "KosmosV9WorldModel",
    "SevenFactorScorer",
]
