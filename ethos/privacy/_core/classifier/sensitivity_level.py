"""
ethos.privacy._core.classifier.sensitivity_level
=================================================
Defines sensitivity levels for data classification.
"""

from enum import Enum


class SensitivityLevel(Enum):
    """
    Sensitivity level classification for confidential data.
    
    SESSION: Less sensitive data with longer retention periods (24 hours to 7 days).
             Examples: emails, phone numbers, IP addresses, usernames.
    
    EPHEMERAL: Highly sensitive data with short-lived tokens (single-use or 5-15 minutes).
               Examples: passwords, SSN, credit cards, medical records, API keys.
    """
    SESSION = "session"
    EPHEMERAL = "ephemeral"
