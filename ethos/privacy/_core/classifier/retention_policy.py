"""
ethos.privacy._core.classifier.retention_policy
================================================
Defines retention policy data structures for vault management.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ExpirationMode(Enum):
    """
    Expiration mode for ephemeral vault tokens.
    
    SINGLE_USE: Token is deleted immediately after first retrieval.
    TIME_LIMITED: Token remains valid until expiration time, can be retrieved multiple times.
    """
    SINGLE_USE = "single_use"
    TIME_LIMITED = "time_limited"


@dataclass
class RetentionPolicy:
    """
    Retention policy configuration for a data type.
    
    Attributes:
        duration_minutes: How long the token remains valid (in minutes).
                         For session vault: typically 60-10080 (1 hour to 7 days).
                         For ephemeral vault: typically 1-60 (1 minute to 1 hour).
        
        expiration_mode: For ephemeral vault only. Determines if token is single-use
                        or time-limited. Ignored for session vault.
        
        extend_on_access: For session vault only. If True, accessing the token
                         resets the retention timer. Ignored for ephemeral vault.
    """
    duration_minutes: int
    expiration_mode: Optional[ExpirationMode] = None
    extend_on_access: bool = False
    
    def __post_init__(self):
        """Validate retention policy parameters."""
        if self.duration_minutes < 1:
            raise ValueError(f"duration_minutes must be at least 1, got {self.duration_minutes}")
        
        # Session vault: 1 hour to 7 days (60 to 10080 minutes)
        # Ephemeral vault: 1 minute to 60 minutes
        # We allow the full range here and let the vault implementations enforce their limits
