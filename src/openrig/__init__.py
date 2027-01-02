"""OpenRig Data Toolkit: quality checks for industrial time-series data."""

from .alignment import align_frames
from .quality import QualityConfig, QualityReport, validate_frame

__all__ = ["QualityConfig", "QualityReport", "align_frames", "validate_frame"]
__version__ = "0.3.2"
