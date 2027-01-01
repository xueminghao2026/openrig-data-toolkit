"""OpenRig Data Toolkit: quality checks for industrial time-series data."""

from .quality import QualityConfig, QualityReport, validate_frame
from .alignment import align_frames

__all__ = ["QualityConfig", "QualityReport", "validate_frame", "align_frames"]
__version__ = "0.3.2"
