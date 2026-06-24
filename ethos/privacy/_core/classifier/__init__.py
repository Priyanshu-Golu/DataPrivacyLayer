"""
ethos.privacy._core.classifier
==============================
Classification components for sensitivity levels and retention policies.
"""

from ethos.privacy._core.classifier.sensitivity_level import SensitivityLevel
from ethos.privacy._core.classifier.retention_policy import RetentionPolicy, ExpirationMode

__all__ = ["SensitivityLevel", "RetentionPolicy", "ExpirationMode"]
