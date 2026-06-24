"""
ethos.privacy._core.vault.vault_tier
=====================================
Defines vault tier enumeration for multi-tier vault architecture.
"""

from enum import Enum


class VaultTier(Enum):
    """
    Vault tier classification for token storage.
    
    SESSION: Session vault for less sensitive data with longer retention.
             Token prefix: STKN
    
    EPHEMERAL: Ephemeral vault for highly sensitive data with short-lived tokens.
               Token prefix: ETKN
    """
    SESSION = "session"
    EPHEMERAL = "ephemeral"
