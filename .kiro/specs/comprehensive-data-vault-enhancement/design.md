# Design Document: Comprehensive Data Vault Enhancement

## Overview

This design document specifies the technical architecture for enhancing the Ethos privacy framework with comprehensive confidential data detection (140+ data types across 13 categories) and a multi-tier vault management system. The enhancement introduces two vault tiers with differentiated retention policies based on data sensitivity.

### Current System

The existing Ethos framework provides:
- Single-tier vault with uniform token expiration
- Pattern-based detection for ~40 data types across 4 categories (PII, Financial, Infrastructure, Secrets)
- Five detection engines: Pattern, Entropy, Context, Structure, NLP
- Multiple backend support: Memory, Redis, Encrypted Database
- Token format: `⟨TKN_{TYPE}_{8-HEX}⟩`
- Access control, audit logging, and alert mechanisms

### Enhancement Goals

1. **Expand Detection Coverage**: Add 100+ new data type patterns across 9 new categories
2. **Multi-Tier Vault Architecture**: Implement Session Vault (longer retention) and Ephemeral Vault (short-lived tokens)
3. **Automatic Classification**: Route detected data to appropriate vault tier based on sensitivity
4. **Flexible Retention Policies**: Support configurable retention per data type and vault tier
5. **Enhanced Token Format**: Distinguish vault tier in token structure
6. **Backward Compatibility**: Migrate existing single-tier vault data seamlessly

### Key Design Decisions

**Decision 1: Two-Tier Vault Architecture**
- Rationale: Different data types have different sensitivity levels and retention requirements. Session-level data (emails, usernames) can be cached longer for user convenience, while highly sensitive data (passwords, SSNs) should be ephemeral.
- Trade-off: Increased complexity vs. improved security posture and compliance alignment.

**Decision 2: Token Prefix-Based Vault Routing**
- Rationale: Embedding vault tier in token format enables O(1) vault selection during retrieval without metadata lookups.
- Trade-off: Token format change requires migration vs. runtime efficiency.

**Decision 3: Shared Backend Interface**
- Rationale: Both vault tiers use the same backend interface, allowing independent backend selection per tier.
- Trade-off: Simpler implementation vs. potential for tier-specific optimizations.

**Decision 4: Pattern-First Detection Expansion**
- Rationale: Pattern engine provides highest precision for structured data types. Expand pattern definitions before enhancing other engines.
- Trade-off: Maintenance overhead vs. detection accuracy.

## Architecture

### High-Level Component Diagram

```mermaid
graph TB
    subgraph "Detection Layer"
        US[Universal Scanner]
        PE[Pattern Engine]
        EE[Entropy Engine]
        CE[Context Engine]
        SE[Structure Engine]
        NE[NLP Engine]
        
        US --> PE
        US --> EE
        US --> CE
        US --> SE
        US --> NE
    end
    
    subgraph "Classification Layer"
        SC[Sensitivity Classifier]
        CM[Configuration Manager]
        
        SC --> CM
    end
    
    subgraph "Vault Layer"
        VO[Vault Orchestrator]
        SV[Session Vault]
        EV[Ephemeral Vault]
        TE[Token Engine]
        
        VO --> SV
        VO --> EV
        VO --> TE
    end
    
    subgraph "Storage Layer"
        MB[Memory Backend]
        RB[Redis Backend]
        DB[Encrypted DB Backend]
        
        SV -.-> MB
        SV -.-> RB
        SV -.-> DB
        EV -.-> MB
        EV -.-> RB
        EV -.-> DB
    end
    
    subgraph "Cross-Cutting Concerns"
        AL[Audit Log]
        AE[Alert Engine]
        AC[Access Control]
        CL[Cleanup Manager]
    end
    
    US --> SC
    SC --> VO
    VO --> AL
    VO --> AE
    VO --> AC
    VO --> CL
    
    style US fill:#e1f5ff
    style SC fill:#fff4e1
    style VO fill:#ffe1f5
    style SV fill:#e1ffe1
    style EV fill:#ffe1e1
```

### Component Responsibilities

**Detection Layer**
- Universal Scanner: Orchestrates all detection engines and deduplicates results
- Pattern Engine: Regex-based detection with validators (Luhn, Verhoeff, etc.)
- Entropy Engine: Shannon entropy analysis for unknown secrets
- Context Engine: Key-value pair detection and confidence boosting
- Structure Engine: Structured format detection (.env, JSON, YAML)
- NLP Engine: Named entity recognition using spaCy

**Classification Layer**
- Sensitivity Classifier: Maps detected data types to sensitivity levels (session/ephemeral)
- Configuration Manager: Loads and validates retention policies and classification overrides

**Vault Layer**
- Vault Orchestrator: Routes operations to appropriate vault tier based on sensitivity
- Session Vault: Manages longer-lived tokens for less sensitive data
- Ephemeral Vault: Manages short-lived tokens for highly sensitive data
- Token Engine: Generates and validates tokens with vault tier prefixes

**Storage Layer**
- Backend implementations provide persistent storage with encryption

**Cross-Cutting Concerns**
- Audit Log: Records all vault operations for compliance
- Alert Engine: Fires alerts for critical data types
- Access Control: Enforces session-based access restrictions
- Cleanup Manager: Periodic removal of expired tokens

### Data Flow: Masking Operation

```mermaid
sequenceDiagram
    participant User
    participant Scanner as Universal Scanner
    participant Classifier as Sensitivity Classifier
    participant Orchestrator as Vault Orchestrator
    participant SessionV as Session Vault
    participant EphemeralV as Ephemeral Vault
    participant Backend as Storage Backend
    participant Audit as Audit Log
    
    User->>Scanner: scan(text)
    Scanner->>Scanner: Run all detection engines
    Scanner->>Classifier: classify(scan_results)
    
    loop For each detected value
        Classifier->>Classifier: Determine sensitivity level
        Classifier->>Orchestrator: store(value, data_type, sensitivity)
        
        alt Session-level sensitivity
            Orchestrator->>SessionV: store(value, data_type)
            SessionV->>SessionV: Check for existing token
            alt Value already vaulted
                SessionV-->>Orchestrator: Return existing token
            else New value
                SessionV->>SessionV: Generate session token
                SessionV->>Backend: store(token, encrypted_entry)
                SessionV->>Audit: log(create, token)
                SessionV-->>Orchestrator: Return new token
            end
        else Ephemeral-level sensitivity
            Orchestrator->>EphemeralV: store(value, data_type)
            EphemeralV->>EphemeralV: Generate ephemeral token
            EphemeralV->>Backend: store(token, encrypted_entry)
            EphemeralV->>Audit: log(create, token)
            EphemeralV-->>Orchestrator: Return new token
        end
        
        Orchestrator-->>Scanner: token
    end
    
    Scanner->>Scanner: Replace values with tokens
    Scanner-->>User: masked_text
```

### Data Flow: Unmasking Operation

```mermaid
sequenceDiagram
    participant User
    participant Resolver as Token Resolver
    participant Orchestrator as Vault Orchestrator
    participant SessionV as Session Vault
    participant EphemeralV as Ephemeral Vault
    participant Backend as Storage Backend
    participant Audit as Audit Log
    
    User->>Resolver: resolve(token, session_id)
    Resolver->>Resolver: Parse token prefix
    Resolver->>Orchestrator: retrieve(token, session_id)
    
    alt Session token (STKN prefix)
        Orchestrator->>SessionV: retrieve(token, session_id)
        SessionV->>Backend: retrieve(token)
        Backend-->>SessionV: encrypted_entry
        SessionV->>SessionV: Check expiration
        SessionV->>SessionV: Decrypt value
        SessionV->>SessionV: Update last_access_time
        SessionV->>Audit: log(retrieve, token, success)
        SessionV-->>Orchestrator: decrypted_value
    else Ephemeral token (ETKN prefix)
        Orchestrator->>EphemeralV: retrieve(token, session_id)
        EphemeralV->>Backend: retrieve(token)
        Backend-->>EphemeralV: encrypted_entry
        EphemeralV->>EphemeralV: Check expiration
        EphemeralV->>EphemeralV: Decrypt value
        
        alt Single-use mode
            EphemeralV->>Backend: delete(token)
            EphemeralV->>Audit: log(consume, token)
        else Time-limited mode
            EphemeralV->>Audit: log(retrieve, token, success)
        end
        
        EphemeralV-->>Orchestrator: decrypted_value
    end
    
    Orchestrator-->>Resolver: decrypted_value
    Resolver-->>User: original_value
```

### Data Flow: Cleanup Process

```mermaid
sequenceDiagram
    participant Timer as Cleanup Timer
    participant Manager as Cleanup Manager
    participant SessionV as Session Vault
    participant EphemeralV as Ephemeral Vault
    participant Backend as Storage Backend
    participant Audit as Audit Log
    
    Timer->>Manager: trigger_cleanup()
    
    par Session Vault Cleanup
        Manager->>SessionV: cleanup_expired()
        SessionV->>Backend: list_all_tokens()
        Backend-->>SessionV: token_list
        
        loop For each token
            SessionV->>SessionV: Check retention period
            alt Expired
                SessionV->>Backend: delete(token)
                SessionV->>Audit: log(delete, token, expired)
            end
        end
        
        SessionV-->>Manager: cleanup_count
    and Ephemeral Vault Cleanup
        Manager->>EphemeralV: cleanup_expired()
        EphemeralV->>Backend: list_all_tokens()
        Backend-->>EphemeralV: token_list
        
        loop For each token
            EphemeralV->>EphemeralV: Check expiration timestamp
            alt Expired
                EphemeralV->>Backend: delete(token)
                EphemeralV->>Audit: log(delete, token, expired)
            end
        end
        
        EphemeralV-->>Manager: cleanup_count
    end
    
    Manager->>Audit: log(cleanup_summary, counts)
```

## Components and Interfaces

### 1. Sensitivity Classifier

**Purpose**: Automatically classify detected data types into session or ephemeral sensitivity levels.

**Location**: `ethos/privacy/_core/classifier/sensitivity_classifier.py`

**Interface**:
```python
class SensitivityLevel(Enum):
    SESSION = "session"
    EPHEMERAL = "ephemeral"

class SensitivityClassifier:
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize classifier with optional configuration overrides.
        
        Args:
            config: Dict with 'sensitivity_overrides' mapping data_type -> level
        """
        pass
    
    def classify(self, data_type: str, family: str) -> SensitivityLevel:
        """
        Determine sensitivity level for a data type.
        
        Args:
            data_type: Specific data type (e.g., "SSN", "EMAIL")
            family: Data family (e.g., "PII", "SECRETS")
            
        Returns:
            SensitivityLevel.SESSION or SensitivityLevel.EPHEMERAL
        """
        pass
    
    def get_retention_policy(
        self, 
        data_type: str, 
        sensitivity: SensitivityLevel
    ) -> RetentionPolicy:
        """
        Get retention policy for a data type and sensitivity level.
        
        Returns:
            RetentionPolicy with duration and mode (time-limited/single-use)
        """
        pass
```

**Default Classification Rules**:
- **Ephemeral**: passwords, private_keys, api_keys, oauth_tokens, ssn, credit_card, cvv, bank_account, medical_record, patient_id, encryption_key, database_password
- **Session**: email, phone, postal_address, name, ip_address, device_id, user_agent, session_id, social_media_handle, username (non-auth)
- **Default**: Unclassified types default to ephemeral (fail-safe)

### 2. Enhanced Token Engine

**Purpose**: Generate vault-tier-specific tokens with distinguishable prefixes.

**Location**: `ethos/privacy/_core/vault/token_engine.py` (enhanced)

**Token Format Changes**:

**Session Vault Token**: `⟨STKN_{TYPE}_{8-HEX}⟩`
- Prefix: `STKN` (Session ToKeN)
- Example: `⟨STKN_EMAIL_A3F2B7C1⟩`

**Ephemeral Vault Token**: `⟨ETKN_{TYPE}_{8-HEX}⟩`
- Prefix: `ETKN` (Ephemeral ToKeN)
- Example: `⟨ETKN_SSN_X9K2M3P7⟩`

**Interface**:
```python
class VaultTier(Enum):
    SESSION = "session"
    EPHEMERAL = "ephemeral"

def generate_token(type_name: str, vault_tier: VaultTier) -> str:
    """
    Generate a unique token for a given type and vault tier.
    
    Args:
        type_name: Data type (e.g., "EMAIL", "SSN")
        vault_tier: VaultTier.SESSION or VaultTier.EPHEMERAL
        
    Returns:
        Token string with appropriate prefix
    """
    pass

def parse_token(token: str) -> Optional[TokenInfo]:
    """
    Parse a token and extract vault tier, type, and random hex.
    
    Returns:
        TokenInfo(vault_tier, type_name, random_hex) or None if invalid
    """
    pass

def get_vault_tier(token: str) -> Optional[VaultTier]:
    """
    Determine vault tier from token prefix.
    
    Returns:
        VaultTier.SESSION, VaultTier.EPHEMERAL, or None if invalid
    """
    pass
```

### 3. Session Vault

**Purpose**: Manage longer-lived tokens for less sensitive data with token reuse.

**Location**: `ethos/privacy/_core/vault/session_vault.py`

**Interface**:
```python
class SessionVault:
    def __init__(
        self,
        backend: BaseVaultBackend,
        default_retention_hours: int = 24,
        retention_policies: Optional[Dict[str, int]] = None,
        extend_on_access: bool = False,
    ):
        """
        Initialize Session Vault.
        
        Args:
            backend: Storage backend instance
            default_retention_hours: Default retention period (1-168 hours)
            retention_policies: Per-type retention overrides (data_type -> hours)
            extend_on_access: Whether access resets retention timer
        """
        pass
    
    def store(
        self,
        real_value: str,
        data_type: str,
        family: str,
        alert_level: str,
        session_id: str,
    ) -> str:
        """
        Store a value and return token. Reuses existing token if value
        already vaulted within retention period.
        
        Returns:
            Session token (STKN prefix)
        """
        pass
    
    def retrieve(
        self,
        token: str,
        session_id: str,
        caller: str = Caller.RESOLVER,
    ) -> str:
        """
        Retrieve original value for a session token.
        
        Raises:
            VaultAccessError: If token not found, session mismatch, or revoked
            TokenExpiredError: If retention period expired
        """
        pass
    
    def cleanup_expired(self) -> int:
        """
        Remove all tokens past their retention period.
        
        Returns:
            Number of tokens deleted
        """
        pass
```

**Storage Entry Schema**:
```python
{
    "encrypted_value": bytes,      # Encrypted original value
    "session_id": str,              # Owning session
    "data_type": str,               # e.g., "EMAIL"
    "family": str,                  # e.g., "PII"
    "alert_level": str,             # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    "created_at": str,              # ISO timestamp
    "last_access_at": str,          # ISO timestamp
    "expires_at": str,              # ISO timestamp (created_at + retention)
    "revoked": bool,                # Soft delete flag
    "value_hash": str,              # SHA-256 hash for deduplication
}
```

### 4. Ephemeral Vault

**Purpose**: Manage short-lived tokens for highly sensitive data with single-use or time-limited modes.

**Location**: `ethos/privacy/_core/vault/ephemeral_vault.py`

**Interface**:
```python
class ExpirationMode(Enum):
    SINGLE_USE = "single_use"
    TIME_LIMITED = "time_limited"

class EphemeralVault:
    def __init__(
        self,
        backend: BaseVaultBackend,
        default_expiration_minutes: int = 15,
        expiration_policies: Optional[Dict[str, int]] = None,
        mode_policies: Optional[Dict[str, ExpirationMode]] = None,
    ):
        """
        Initialize Ephemeral Vault.
        
        Args:
            backend: Storage backend instance
            default_expiration_minutes: Default expiration (1-60 minutes)
            expiration_policies: Per-type expiration overrides (data_type -> minutes)
            mode_policies: Per-type mode overrides (data_type -> ExpirationMode)
        """
        pass
    
    def store(
        self,
        real_value: str,
        data_type: str,
        family: str,
        alert_level: str,
        session_id: str,
    ) -> str:
        """
        Store a value and return token. Always generates new unique token.
        
        Returns:
            Ephemeral token (ETKN prefix)
        """
        pass
    
    def retrieve(
        self,
        token: str,
        session_id: str,
        caller: str = Caller.RESOLVER,
    ) -> str:
        """
        Retrieve original value for an ephemeral token.
        In single-use mode, deletes token after retrieval.
        
        Raises:
            VaultAccessError: If token not found, session mismatch, or consumed
            TokenExpiredError: If expiration time passed
        """
        pass
    
    def cleanup_expired(self) -> int:
        """
        Remove all tokens past their expiration timestamp.
        
        Returns:
            Number of tokens deleted
        """
        pass
```

**Storage Entry Schema**:
```python
{
    "encrypted_value": bytes,      # Encrypted original value
    "session_id": str,              # Owning session
    "data_type": str,               # e.g., "SSN"
    "family": str,                  # e.g., "PII"
    "alert_level": str,             # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    "created_at": str,              # ISO timestamp
    "expires_at": str,              # ISO timestamp (created_at + expiration)
    "expiration_mode": str,         # "single_use" or "time_limited"
    "consumed": bool,               # True after first retrieval in single-use mode
    "revoked": bool,                # Soft delete flag
}
```

### 5. Vault Orchestrator

**Purpose**: Route vault operations to appropriate tier based on sensitivity classification.

**Location**: `ethos/privacy/_core/vault/vault_orchestrator.py`

**Interface**:
```python
class VaultOrchestrator:
    def __init__(
        self,
        session_vault: SessionVault,
        ephemeral_vault: EphemeralVault,
        classifier: SensitivityClassifier,
        audit_log: AuditLog,
        alert_engine: AlertEngine,
    ):
        """Initialize orchestrator with both vault tiers and supporting components."""
        pass
    
    def store(
        self,
        real_value: str,
        data_type: str,
        family: str,
        alert_level: str,
        session_id: str,
    ) -> str:
        """
        Store value in appropriate vault tier based on sensitivity.
        
        Returns:
            Token (STKN or ETKN prefix depending on tier)
        """
        pass
    
    def retrieve(
        self,
        token: str,
        session_id: str,
        caller: str = Caller.RESOLVER,
    ) -> str:
        """
        Retrieve value from appropriate vault tier based on token prefix.
        
        Returns:
            Original decrypted value
        """
        pass
    
    def revoke(self, session_id: str) -> Dict[str, int]:
        """
        Revoke all tokens for a session across both vault tiers.
        
        Returns:
            {"session": count, "ephemeral": count}
        """
        pass
    
    def purge(self, session_id: str) -> Dict[str, int]:
        """
        Permanently delete all tokens for a session across both vault tiers.
        
        Returns:
            {"session": count, "ephemeral": count}
        """
        pass
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        Get health status of both vault tiers.
        
        Returns:
            {
                "session_vault": {"status": "healthy", "token_count": 1234, ...},
                "ephemeral_vault": {"status": "healthy", "token_count": 567, ...}
            }
        """
        pass
```

### 6. Cleanup Manager

**Purpose**: Coordinate periodic cleanup of expired tokens across both vault tiers.

**Location**: `ethos/privacy/_core/vault/cleanup_manager.py`

**Interface**:
```python
class CleanupManager:
    def __init__(
        self,
        session_vault: SessionVault,
        ephemeral_vault: EphemeralVault,
        session_interval_seconds: int = 3600,  # 1 hour
        ephemeral_interval_seconds: int = 60,  # 1 minute
        audit_log: Optional[AuditLog] = None,
    ):
        """
        Initialize cleanup manager with configurable intervals.
        
        Args:
            session_vault: Session vault instance
            ephemeral_vault: Ephemeral vault instance
            session_interval_seconds: Cleanup interval for session vault (60-3600)
            ephemeral_interval_seconds: Cleanup interval for ephemeral vault (10-300)
            audit_log: Optional audit log for recording cleanup operations
        """
        pass
    
    def start(self) -> None:
        """Start background cleanup threads for both vault tiers."""
        pass
    
    def stop(self) -> None:
        """Stop background cleanup threads gracefully."""
        pass
    
    def run_cleanup_now(self) -> Dict[str, int]:
        """
        Manually trigger cleanup on both vaults immediately.
        
        Returns:
            {"session": deleted_count, "ephemeral": deleted_count}
        """
        pass
```

### 7. Enhanced Pattern Definitions

**Purpose**: Expand pattern detection to cover 140+ data types across 13 categories.

**New Pattern Files**:
- `ethos/privacy/_core/scanner/patterns/medical.py` - Medical & Health Data (10 types)
- `ethos/privacy/_core/scanner/patterns/business.py` - Business & Corporate (12 types)
- `ethos/privacy/_core/scanner/patterns/network.py` - Network & System Data (11 types)
- `ethos/privacy/_core/scanner/patterns/device.py` - Device & Application Data (7 types)
- `ethos/privacy/_core/scanner/patterns/legal.py` - Legal & Compliance Data (6 types)
- `ethos/privacy/_core/scanner/patterns/social.py` - Social & Communication Data (8 types)
- `ethos/privacy/_core/scanner/patterns/education.py` - Education Data (4 types)
- `ethos/privacy/_core/scanner/patterns/ai_ml.py` - AI & ML Confidential Data (6 types)
- `ethos/privacy/_core/scanner/patterns/metadata.py` - Metadata (5 types)

**Enhanced Existing Files**:
- `ethos/privacy/_core/scanner/patterns/secrets.py` - Expand from 8 to 21 types
- `ethos/privacy/_core/scanner/patterns/pii.py` - Expand from 12 to 15 types
- `ethos/privacy/_core/scanner/patterns/financial.py` - Expand from 10 to 14 types
- `ethos/privacy/_core/scanner/patterns/infra.py` - Rename to `auth.py`, expand to 15 types

**Pattern Definition Structure**:
```python
# Example: medical.py
from ethos.core.data_types import DataFamily, PatternDef

MEDICAL_PATTERNS = [
    PatternDef(
        name="MEDICAL_RECORD_NUMBER",
        family=DataFamily.MEDICAL,
        pattern=r"\b(?:MRN|Medical Record|Patient ID)[:\s#]*([A-Z0-9]{6,12})\b",
        confidence=0.85,
        alert_level="HIGH",
        description="Medical record number or patient identifier",
    ),
    PatternDef(
        name="PRESCRIPTION_NUMBER",
        family=DataFamily.MEDICAL,
        pattern=r"\b(?:Rx|Prescription)[:\s#]*([0-9]{7,10})\b",
        confidence=0.80,
        alert_level="MEDIUM",
        description="Prescription number",
    ),
    # ... more patterns
]
```

### 8. Configuration Schema

**Purpose**: Define retention policies, sensitivity overrides, and domain presets.

**Location**: `ethos/privacy/config/vault_config.py`

**Configuration Structure**:
```python
{
    "vault": {
        "session": {
            "default_retention_hours": 24,
            "extend_on_access": false,
            "retention_policies": {
                "EMAIL": 48,
                "PHONE": 48,
                "IP_ADDRESS": 12,
                "USERNAME": 72
            }
        },
        "ephemeral": {
            "default_expiration_minutes": 15,
            "expiration_policies": {
                "PASSWORD": 5,
                "API_KEY": 10,
                "SSN": 15,
                "CREDIT_CARD": 5
            },
            "mode_policies": {
                "PASSWORD": "single_use",
                "PRIVATE_KEY": "single_use",
                "API_KEY": "time_limited",
                "SSN": "time_limited"
            }
        },
        "sensitivity_overrides": {
            "EMAIL": "session",
            "API_KEY": "ephemeral"
        },
        "cleanup": {
            "session_interval_seconds": 3600,
            "ephemeral_interval_seconds": 60
        }
    }
}
```

**Domain Presets**:
```python
# ethos/privacy/config/presets/banking.yaml
vault:
  sensitivity_overrides:
    ACCOUNT_NUMBER: ephemeral
    ROUTING_NUMBER: ephemeral
    CREDIT_CARD: ephemeral
    CVV: ephemeral
  ephemeral:
    expiration_policies:
      CREDIT_CARD: 5
      CVV: 5
      ACCOUNT_NUMBER: 10
    mode_policies:
      CVV: single_use
      CREDIT_CARD: single_use

# ethos/privacy/config/presets/medical.yaml
vault:
  sensitivity_overrides:
    MEDICAL_RECORD_NUMBER: ephemeral
    PATIENT_ID: ephemeral
    DIAGNOSIS: ephemeral
    PRESCRIPTION: ephemeral
  ephemeral:
    expiration_policies:
      MEDICAL_RECORD_NUMBER: 10
      PATIENT_ID: 10
      DIAGNOSIS: 15
```


## Data Models

### Token Lifecycle State Machine

**Session Vault Token States**:

```mermaid
stateDiagram-v2
    [*] --> Created: store()
    Created --> Active: Within retention period
    Active --> Active: retrieve() [extend_on_access=true]
    Active --> Expired: Retention period elapsed
    Active --> Revoked: revoke()
    Active --> Purged: purge()
    Expired --> Purged: cleanup_expired()
    Revoked --> Purged: purge()
    Purged --> [*]
    
    note right of Active
        Token can be retrieved
        multiple times
    end note
    
    note right of Expired
        retrieve() raises
        TokenExpiredError
    end note
```

**Ephemeral Vault Token States (Single-Use Mode)**:

```mermaid
stateDiagram-v2
    [*] --> Created: store()
    Created --> Active: Within expiration time
    Active --> Consumed: retrieve() [first access]
    Active --> Expired: Expiration time elapsed
    Active --> Revoked: revoke()
    Consumed --> Purged: Immediate deletion
    Expired --> Purged: cleanup_expired()
    Revoked --> Purged: purge()
    Purged --> [*]
    
    note right of Consumed
        Second retrieve() raises
        VaultAccessError (consumed)
    end note
```

**Ephemeral Vault Token States (Time-Limited Mode)**:

```mermaid
stateDiagram-v2
    [*] --> Created: store()
    Created --> Active: Within expiration time
    Active --> Active: retrieve() [multiple allowed]
    Active --> Expired: Expiration time elapsed
    Active --> Revoked: revoke()
    Active --> Purged: purge()
    Expired --> Purged: cleanup_expired()
    Revoked --> Purged: purge()
    Purged --> [*]
    
    note right of Active
        Token can be retrieved
        until expiration
    end note
```

### Data Type Categories

**Category 1: Authentication & Access Credentials (15 types)**
- PASSWORD, API_KEY, OAUTH_TOKEN, OAUTH_REFRESH_TOKEN, JWT_TOKEN
- PRIVATE_KEY, PUBLIC_KEY, CERTIFICATE, SSH_KEY, PGP_KEY
- BEARER_TOKEN, SESSION_TOKEN, ACCESS_TOKEN, REFRESH_TOKEN, SAML_ASSERTION

**Category 2: Developer & Infrastructure Secrets (21 types)**
- AWS_ACCESS_KEY, AWS_SECRET_KEY, AZURE_KEY, GCP_KEY, GITHUB_TOKEN
- GITLAB_TOKEN, BITBUCKET_TOKEN, NPM_TOKEN, PYPI_TOKEN, DOCKER_TOKEN
- DATABASE_URL, DATABASE_PASSWORD, REDIS_URL, MONGODB_URI, POSTGRES_URI
- ENCRYPTION_KEY, SIGNING_KEY, WEBHOOK_SECRET, SLACK_WEBHOOK, DISCORD_WEBHOOK
- STRIPE_KEY

**Category 3: Personally Identifiable Information (15 types)**
- SSN, PASSPORT_NUMBER, DRIVERS_LICENSE, NATIONAL_ID, TAX_ID
- EMAIL, PHONE, POSTAL_ADDRESS, FULL_NAME, DATE_OF_BIRTH
- BIOMETRIC_DATA, FINGERPRINT, FACIAL_RECOGNITION, IRIS_SCAN, VOICE_PRINT

**Category 4: Financial Data (14 types)**
- CREDIT_CARD, CVV, BANK_ACCOUNT, ROUTING_NUMBER, IBAN
- SWIFT_CODE, SORT_CODE, BSB_NUMBER, IFSC_CODE, MICR_CODE
- DEBIT_CARD, PAYMENT_TOKEN, WALLET_ADDRESS, TRANSACTION_ID

**Category 5: Medical & Health Data (10 types)**
- MEDICAL_RECORD_NUMBER, PATIENT_ID, DIAGNOSIS, PRESCRIPTION, MEDICATION
- HEALTH_INSURANCE_NUMBER, MEDICARE_NUMBER, MEDICAID_NUMBER, NHS_NUMBER, BLOOD_TYPE

**Category 6: Business & Corporate Confidential (12 types)**
- TRADE_SECRET, CONTRACT, NDA, FINANCIAL_REPORT, EARNINGS_REPORT
- MERGER_PLAN, ACQUISITION_PLAN, BUSINESS_STRATEGY, PRICING_STRATEGY, CUSTOMER_LIST
- EMPLOYEE_SALARY, COMPENSATION_PLAN

**Category 7: Network & System Data (11 types)**
- IP_ADDRESS, IPV6_ADDRESS, MAC_ADDRESS, HOSTNAME, DOMAIN_NAME
- NETWORK_CREDENTIAL, VPN_KEY, FIREWALL_RULE, SSL_CERTIFICATE, TLS_KEY
- NETWORK_TOPOLOGY

**Category 8: Device & Application Data (7 types)**
- DEVICE_ID, IMEI, SERIAL_NUMBER, UUID, GUID
- COOKIE, LOCAL_STORAGE_DATA

**Category 9: Legal & Compliance Data (6 types)**
- CASE_NUMBER, DOCKET_NUMBER, ATTORNEY_CLIENT_COMM, LEGAL_OPINION, COURT_ORDER
- SUBPOENA

**Category 10: Social, Communication & Behavioral Data (8 types)**
- SOCIAL_MEDIA_HANDLE, TWITTER_HANDLE, LINKEDIN_PROFILE, FACEBOOK_ID, INSTAGRAM_HANDLE
- CHAT_LOG, MESSAGE_HISTORY, BROWSING_HISTORY

**Category 11: Education Data (4 types)**
- STUDENT_ID, TRANSCRIPT, GRADE_REPORT, EDUCATION_RECORD

**Category 12: AI & ML Specific Confidential Data (6 types)**
- TRAINING_DATA, MODEL_PARAMETERS, MODEL_WEIGHTS, DATASET, EMBEDDING
- PROMPT_TEMPLATE

**Category 13: Metadata (5 types)**
- GEOLOCATION, GPS_COORDINATES, TIMESTAMP_WITH_PII, IP_GEOLOCATION, DEVICE_FINGERPRINT

### Sensitivity Classification Matrix

| Data Type | Default Sensitivity | Rationale |
|-----------|-------------------|-----------|
| PASSWORD | Ephemeral | Authentication credential, highest risk |
| API_KEY | Ephemeral | Infrastructure access, high risk |
| SSN | Ephemeral | Government ID, regulatory requirement |
| CREDIT_CARD | Ephemeral | Financial instrument, PCI-DSS compliance |
| MEDICAL_RECORD | Ephemeral | Protected health information, HIPAA |
| EMAIL | Session | Contact info, lower sensitivity |
| PHONE | Session | Contact info, lower sensitivity |
| IP_ADDRESS | Session | Network identifier, moderate sensitivity |
| USERNAME | Session | Public identifier, low sensitivity |
| SOCIAL_MEDIA_HANDLE | Session | Public identifier, low sensitivity |

### Retention Policy Defaults

**Session Vault**:
- Default: 24 hours
- EMAIL, PHONE, POSTAL_ADDRESS: 48 hours
- IP_ADDRESS, DEVICE_ID: 12 hours
- USERNAME, SOCIAL_MEDIA_HANDLE: 72 hours

**Ephemeral Vault**:
- Default: 15 minutes
- PASSWORD, PRIVATE_KEY, CVV: 5 minutes (single-use)
- API_KEY, OAUTH_TOKEN: 10 minutes (time-limited)
- SSN, CREDIT_CARD, MEDICAL_RECORD: 15 minutes (time-limited)
- DATABASE_PASSWORD, ENCRYPTION_KEY: 5 minutes (single-use)

### Backend Storage Schema

**Redis Backend Key Structure**:
```
# Session Vault
ethos:vault:session:{token} -> JSON entry
ethos:vault:session:index:{session_id} -> Set of tokens
ethos:vault:session:value_hash:{hash} -> token (for deduplication)

# Ephemeral Vault
ethos:vault:ephemeral:{token} -> JSON entry
ethos:vault:ephemeral:index:{session_id} -> Set of tokens

# TTL automatically set on keys for expiration
```

**Encrypted Database Schema**:
```sql
-- Session Vault Table
CREATE TABLE session_vault (
    token VARCHAR(64) PRIMARY KEY,
    encrypted_value BYTEA NOT NULL,
    session_id VARCHAR(64) NOT NULL,
    data_type VARCHAR(64) NOT NULL,
    family VARCHAR(32) NOT NULL,
    alert_level VARCHAR(16) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    last_access_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    revoked BOOLEAN DEFAULT FALSE,
    value_hash VARCHAR(64) NOT NULL,
    INDEX idx_session_id (session_id),
    INDEX idx_expires_at (expires_at),
    INDEX idx_value_hash (value_hash)
);

-- Ephemeral Vault Table
CREATE TABLE ephemeral_vault (
    token VARCHAR(64) PRIMARY KEY,
    encrypted_value BYTEA NOT NULL,
    session_id VARCHAR(64) NOT NULL,
    data_type VARCHAR(64) NOT NULL,
    family VARCHAR(32) NOT NULL,
    alert_level VARCHAR(16) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    expiration_mode VARCHAR(16) NOT NULL,
    consumed BOOLEAN DEFAULT FALSE,
    revoked BOOLEAN DEFAULT FALSE,
    INDEX idx_session_id (session_id),
    INDEX idx_expires_at (expires_at)
);
```

### Migration Data Model

**Migration Metadata**:
```python
{
    "migration_id": str,           # UUID for this migration run
    "started_at": str,             # ISO timestamp
    "completed_at": str,           # ISO timestamp
    "source_backend": str,         # "memory", "redis", "encrypted_db"
    "total_tokens": int,           # Total tokens in source vault
    "migrated_to_session": int,    # Count moved to session vault
    "migrated_to_ephemeral": int,  # Count moved to ephemeral vault
    "failed": int,                 # Count that failed to migrate
    "errors": List[Dict],          # Error details
}
```

**Legacy Token Mapping**:
```python
# Old format: ⟨TKN_{TYPE}_{8-HEX}⟩
# New format: ⟨STKN_{TYPE}_{8-HEX}⟩ or ⟨ETKN_{TYPE}_{8-HEX}⟩

# Migration creates mapping table for compatibility mode
{
    "legacy_token": "⟨TKN_EMAIL_A3F2B7C1⟩",
    "new_token": "⟨STKN_EMAIL_A3F2B7C1⟩",
    "vault_tier": "session",
    "migrated_at": "2024-01-15T10:30:00Z"
}
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all 18 requirements with 140+ acceptance criteria, I identified the following redundancies:

**Redundancy Group 1: Detection Coverage (Requirements 1.1-1.13)**
- All 13 criteria test the same pattern: "scanner detects all N types in category X"
- These can be consolidated into a single comprehensive property that tests detection across all 140+ types
- Eliminates 12 redundant properties

**Redundancy Group 2: Sensitivity Classification (Requirements 2.1-2.7)**
- Criteria 2.1-2.4 all test ephemeral classification for different types
- Criteria 2.5-2.7 all test session classification for different types
- These can be combined into two properties: one for ephemeral, one for session
- Eliminates 5 redundant properties

**Redundancy Group 3: Token Lifecycle (Requirements 4.3-4.4, 5.2-5.3)**
- Multiple criteria test timestamp storage and updates
- These can be combined into properties about timestamp correctness
- Eliminates 2 redundant properties

**Redundancy Group 4: Round-Trip Properties (Requirements 11.1-11.2, 12.1, 17.7)**
- Requirements 11.1, 11.2, 12.1, and 17.7 all test the same fundamental property: masking then unmasking returns original value
- This is the core round-trip property that subsumes the others
- Eliminates 3 redundant properties

**Redundancy Group 5: Deduplication (Requirements 3.5, 4.2, 12.2)**
- All three test that session vault reuses tokens for same values
- Can be combined into one comprehensive deduplication property
- Eliminates 2 redundant properties

**Redundancy Group 6: Audit Logging (Requirements 8.1-8.4)**
- All four test that audit logs contain required fields for different event types
- Can be combined into one property about audit log completeness
- Eliminates 3 redundant properties

After reflection, the unique properties that provide distinct validation value are listed below.

### Property 1: Comprehensive Data Type Detection

*For any* valid instance of any of the 140+ confidential data types across all 13 categories, the scanner SHALL detect it and correctly identify its data type and family.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, 1.11, 1.12, 1.13**

### Property 2: Highest Confidence Detection Wins

*For any* text where multiple scanner engines detect overlapping spans, the framework SHALL return the detection result with the highest confidence score.

**Validates: Requirements 1.14**

### Property 3: Ephemeral Sensitivity Classification

*For any* data type classified as ephemeral (passwords, private keys, API keys, SSN, credit cards, medical records, etc.), the sensitivity classifier SHALL return SensitivityLevel.EPHEMERAL.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

### Property 4: Session Sensitivity Classification

*For any* data type classified as session-level (emails, phone numbers, IP addresses, usernames, social media handles, etc.), the sensitivity classifier SHALL return SensitivityLevel.SESSION.

**Validates: Requirements 2.5, 2.6, 2.7**

### Property 5: Configuration Override Precedence

*For any* data type with a configured sensitivity override, the classifier SHALL use the override value instead of the default classification.

**Validates: Requirements 2.8**

### Property 6: Default to Ephemeral for Unknown Types

*For any* data type not explicitly classified in the default rules or configuration, the classifier SHALL default to SensitivityLevel.EPHEMERAL.

**Validates: Requirements 2.9**

### Property 7: Session Vault Token Reuse (Deduplication)

*For any* session-level data value, if it is stored twice within the retention period, the session vault SHALL return the same token both times.

**Validates: Requirements 3.5, 4.2, 12.2**

### Property 8: Ephemeral Vault Single-Use Consumption

*For any* ephemeral token in single-use mode, after the first successful retrieval, the second retrieval attempt SHALL fail with a "consumed" error.

**Validates: Requirements 3.6, 5.4, 5.9, 17.9**

### Property 9: Vault Routing by Sensitivity

*For any* detected confidential data, the framework SHALL route it to the session vault if sensitivity is SESSION, and to the ephemeral vault if sensitivity is EPHEMERAL.

**Validates: Requirements 3.7**

### Property 10: Token Prefix Determines Vault Tier

*For any* token, the resolver SHALL route retrieval requests to the session vault if the token has STKN prefix, and to the ephemeral vault if the token has ETKN prefix.

**Validates: Requirements 3.8, 6.6**

### Property 11: Session Vault Retention Period Enforcement

*For any* session token, if the retention period has elapsed since creation (or last access if extend_on_access is enabled), retrieval SHALL fail with TokenExpiredError.

**Validates: Requirements 4.5, 17.10**

### Property 12: Ephemeral Vault Expiration Enforcement

*For any* ephemeral token in time-limited mode, if the expiration time has elapsed since creation, retrieval SHALL fail with TokenExpiredError.

**Validates: Requirements 5.5, 5.8, 17.10**

### Property 13: Ephemeral Vault No Deduplication

*For any* ephemeral-level data value, storing it multiple times SHALL generate a unique token each time (no token reuse).

**Validates: Requirements 5.10, 12.3**

### Property 14: Session Token Format Correctness

*For any* session vault token, it SHALL match the format `⟨STKN_{TYPE}_{8-HEX}⟩` where TYPE is alphanumeric and HEX is 8 uppercase hexadecimal characters.

**Validates: Requirements 6.1, 6.3, 6.5**

### Property 15: Ephemeral Token Format Correctness

*For any* ephemeral vault token, it SHALL match the format `⟨ETKN_{TYPE}_{8-HEX}⟩` where TYPE is alphanumeric and HEX is 8 uppercase hexadecimal characters.

**Validates: Requirements 6.2, 6.3, 6.5**

### Property 16: Global Token Uniqueness

*For any* two tokens generated by the framework (across both vault tiers), they SHALL be distinct unless they represent the same value in the session vault within the retention period.

**Validates: Requirements 6.4**

### Property 17: Token Parsing Completeness

*For any* valid token (STKN or ETKN format), parsing SHALL successfully extract the vault tier, data type, and unique identifier.

**Validates: Requirements 6.7**

### Property 18: Cleanup Removes Expired Tokens

*For any* vault tier, when cleanup runs, all tokens past their expiration/retention time SHALL be deleted.

**Validates: Requirements 7.5, 7.6**

### Property 19: Cleanup Reports Deletion Count

*For any* cleanup operation, the cleanup process SHALL return the count of tokens deleted.

**Validates: Requirements 7.7**

### Property 20: Audit Log Completeness

*For any* vault operation (create, retrieve, delete, failure), the audit log SHALL contain an entry with the operation type, token ID, timestamp, and operation-specific details (data type for create, failure reason for errors, etc.).

**Validates: Requirements 8.1, 8.2, 8.3, 8.4**

### Property 21: Audit Log Correlation IDs

*For any* sequence of related vault operations (e.g., mask then unmask), the audit log entries SHALL share the same correlation ID.

**Validates: Requirements 8.6**

### Property 22: Audit Logs Exclude Confidential Values

*For any* audit log entry, it SHALL NOT contain the original confidential data value, only the token ID and metadata.

**Validates: Requirements 8.7**

### Property 23: Configuration Precedence Order

*For any* data type with multiple configuration sources (explicit override, domain preset, default), the framework SHALL apply the highest precedence configuration (explicit > preset > default).

**Validates: Requirements 9.4**

### Property 24: Invalid Configuration Fallback

*For any* invalid configuration file, the framework SHALL log the validation error and fall back to default policies without crashing.

**Validates: Requirements 9.6**

### Property 25: Runtime Configuration Applies to New Tokens Only

*For any* configuration update at runtime, newly created tokens SHALL use the new policies, but existing tokens SHALL retain their original retention/expiration times.

**Validates: Requirements 9.8, 9.9**

### Property 26: Independent Backend Selection

*For any* vault configuration, the session vault and ephemeral vault SHALL be able to use different backend implementations (e.g., session uses Redis, ephemeral uses encrypted DB).

**Validates: Requirements 10.7**

### Property 27: Encrypted Backend Data Protection

*For any* token stored in an encrypted database backend, the encrypted_value field SHALL be encrypted at rest and SHALL NOT be readable without the decryption key.

**Validates: Requirements 10.9**

### Property 28: Round-Trip Property (Core Correctness)

*For any* valid confidential data value, masking it to produce a token and then unmasking that token SHALL return the original value.

**Validates: Requirements 11.1, 11.2, 12.1, 17.7**

### Property 29: Session Token Idempotence

*For any* session token within its retention period, retrieving it multiple times SHALL return the same original value each time.

**Validates: Requirements 17.8**

### Property 30: Invalid Token Format Error

*For any* string that does not match the valid token format (STKN or ETKN pattern), the resolver SHALL return an "invalid format" error.

**Validates: Requirements 11.5**

### Property 31: Non-Existent Token Error

*For any* valid token format that does not exist in either vault, the resolver SHALL return a "token not found" error.

**Validates: Requirements 11.6**

### Property 32: Multiple Detections Generate Multiple Tokens

*For any* input text containing N distinct confidential values, the masking operation SHALL generate N distinct tokens.

**Validates: Requirements 12.6**

### Property 33: Retry on Storage Failure

*For any* vault storage operation that fails, the framework SHALL retry up to 3 times with exponential backoff before returning a failure status.

**Validates: Requirements 13.1, 13.2**

### Property 34: Graceful Degradation on Session Vault Failure

*For any* masking operation, if the session vault is unavailable, ephemeral-level data SHALL still be masked using the ephemeral vault.

**Validates: Requirements 13.4**

### Property 35: Fail-Fast on Ephemeral Vault Failure

*For any* masking operation involving ephemeral-level data, if the ephemeral vault is unavailable, the operation SHALL fail with a critical error.

**Validates: Requirements 13.5**

### Property 36: Health Check Information Completeness

*For any* vault tier, the health check SHALL return status (healthy/unhealthy), current token count, and timestamp of last successful operation.

**Validates: Requirements 13.8**

### Property 37: Migration Token Classification

*For any* legacy token in the migration process, the migration utility SHALL classify it by data type and route it to the appropriate vault tier (session or ephemeral).

**Validates: Requirements 14.2**

### Property 38: Migration Token ID Preservation

*For any* legacy token being migrated, if the token ID format is compatible, the migration SHALL preserve the token ID in the new vault tier.

**Validates: Requirements 14.3**

### Property 39: Legacy Token Compatibility

*For any* legacy token (old TKN format), the framework in compatibility mode SHALL successfully resolve it by searching both vault tiers.

**Validates: Requirements 14.5, 14.6**

### Property 40: RBAC Enforcement

*For any* vault operation with role-based access control enabled, operations SHALL only succeed if the caller has the required role/permission.

**Validates: Requirements 16.2**

### Property 41: Separate Encryption Keys Per Vault Tier

*For any* encrypted database backend configuration, the session vault and ephemeral vault SHALL use different encryption keys.

**Validates: Requirements 16.4**

### Property 42: Unauthorized Access Denial and Logging

*For any* vault operation attempted without proper authentication/authorization, the framework SHALL deny access and log the unauthorized attempt.

**Validates: Requirements 16.7**


## Error Handling

### Error Types and Handling Strategies

**VaultAccessError**
- Raised when: Token not found, session mismatch, token revoked, unauthorized access
- Handling: Log error with details, return error to caller with specific reason
- Retry: No retry (permanent failure)
- Example: `VaultAccessError("Token not found", details={"token": "STKN_...", "reason": "not_found"})`

**TokenExpiredError**
- Raised when: Token past retention period (session) or expiration time (ephemeral)
- Handling: Log expiration event, return error with expiration timestamp
- Retry: No retry (permanent failure)
- Example: `TokenExpiredError("Token expired", details={"token": "ETKN_...", "expired_at": "2024-01-15T10:30:00Z"})`

**TokenConsumedError**
- Raised when: Single-use ephemeral token accessed after first retrieval
- Handling: Log consumption attempt, return error indicating token was consumed
- Retry: No retry (permanent failure)
- Example: `TokenConsumedError("Token already consumed", details={"token": "ETKN_...", "consumed_at": "2024-01-15T10:25:00Z"})`

**VaultBackendError**
- Raised when: Backend storage operation fails (connection lost, timeout, etc.)
- Handling: Retry up to 3 times with exponential backoff (100ms, 200ms, 400ms), log all attempts
- Retry: Yes (transient failure)
- Example: `VaultBackendError("Redis connection timeout", details={"backend": "redis", "operation": "store"})`

**ConfigurationError**
- Raised when: Invalid configuration detected at startup or runtime
- Handling: Log validation errors, fall back to default policies, continue operation
- Retry: No retry (use defaults)
- Example: `ConfigurationError("Invalid retention period", details={"data_type": "EMAIL", "value": -1})`

**MigrationError**
- Raised when: Migration utility encounters unrecoverable error
- Handling: Log error details, continue with remaining tokens, include in migration report
- Retry: No retry for individual token, continue batch
- Example: `MigrationError("Cannot classify token", details={"token": "TKN_...", "reason": "unknown_type"})`

### Error Recovery Strategies

**Retry with Exponential Backoff**
```python
def store_with_retry(vault, value, max_retries=3):
    backoff_ms = 100
    for attempt in range(max_retries):
        try:
            return vault.store(value)
        except VaultBackendError as e:
            if attempt == max_retries - 1:
                log.error(f"Storage failed after {max_retries} attempts", error=e)
                raise
            log.warning(f"Storage attempt {attempt + 1} failed, retrying in {backoff_ms}ms")
            time.sleep(backoff_ms / 1000)
            backoff_ms *= 2
```

**Graceful Degradation**
```python
def mask_data(text, session_id):
    results = scanner.scan(text)
    masked = text
    
    for result in results:
        sensitivity = classifier.classify(result.data_type, result.family)
        
        try:
            if sensitivity == SensitivityLevel.SESSION:
                token = session_vault.store(result.value, ...)
            else:
                token = ephemeral_vault.store(result.value, ...)
            masked = masked.replace(result.value, token)
        except VaultBackendError as e:
            if sensitivity == SensitivityLevel.SESSION:
                # Session vault down, try ephemeral vault
                log.warning("Session vault unavailable, using ephemeral vault")
                token = ephemeral_vault.store(result.value, ...)
                masked = masked.replace(result.value, token)
            else:
                # Ephemeral vault down, fail fast
                log.critical("Ephemeral vault unavailable, cannot mask sensitive data")
                raise
    
    return masked
```

**Connection Reconnection**
```python
def reconnect_backend(backend, max_wait_seconds=300):
    backoff_seconds = 1
    total_wait = 0
    
    while total_wait < max_wait_seconds:
        try:
            backend.connect()
            log.info("Backend reconnected successfully")
            return True
        except ConnectionError:
            log.warning(f"Reconnection failed, retrying in {backoff_seconds}s")
            time.sleep(backoff_seconds)
            total_wait += backoff_seconds
            backoff_seconds = min(backoff_seconds * 2, 60)  # Cap at 60 seconds
    
    log.error(f"Failed to reconnect after {max_wait_seconds}s")
    return False
```

### Error Logging Format

All errors SHALL be logged with structured data:

```python
{
    "timestamp": "2024-01-15T10:30:00.123Z",
    "level": "ERROR",
    "error_type": "TokenExpiredError",
    "message": "Token expired",
    "details": {
        "token": "ETKN_SSN_A3F2B7C1",
        "session_id": "sess_abc123",
        "expired_at": "2024-01-15T10:25:00Z",
        "attempted_at": "2024-01-15T10:30:00Z"
    },
    "correlation_id": "req_xyz789",
    "component": "ephemeral_vault"
}
```

## Testing Strategy

### Dual Testing Approach

This feature requires both unit tests and property-based tests for comprehensive coverage:

**Unit Tests**: Verify specific examples, edge cases, and error conditions
- Specific token format examples
- Edge cases (empty strings, special characters, boundary values)
- Error conditions (expired tokens, invalid formats, backend failures)
- Integration points between components
- Configuration loading and validation

**Property-Based Tests**: Verify universal properties across all inputs
- Round-trip properties (mask/unmask)
- Token uniqueness and format correctness
- Retention and expiration enforcement
- Deduplication behavior
- Classification correctness across all data types

Both approaches are complementary and necessary. Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across the input space.

### Property-Based Testing Configuration

**Library Selection**: Use `hypothesis` for Python property-based testing

**Test Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each property test must reference its design document property
- Tag format: `# Feature: comprehensive-data-vault-enhancement, Property {number}: {property_text}`

**Example Property Test Structure**:

```python
from hypothesis import given, strategies as st
import pytest

# Feature: comprehensive-data-vault-enhancement, Property 28: Round-Trip Property
@given(
    data_type=st.sampled_from(ALL_DATA_TYPES),
    value=st.text(min_size=1, max_size=100)
)
@pytest.mark.property_test
def test_mask_unmask_round_trip(data_type, value):
    """
    For any valid confidential data value, masking it to produce a token
    and then unmasking that token SHALL return the original value.
    """
    session_id = "test_session"
    
    # Mask the value
    token = orchestrator.store(value, data_type, "TEST_FAMILY", "MEDIUM", session_id)
    
    # Unmask the token
    retrieved_value = orchestrator.retrieve(token, session_id)
    
    # Assert round-trip
    assert retrieved_value == value
```

### Test Coverage by Requirement

**Requirement 1: Comprehensive Data Type Detection**
- Property Test: Generate random instances of all 140+ data types, verify detection
- Unit Tests: Specific examples for each data type category
- Edge Cases: Malformed patterns, partial matches, overlapping detections

**Requirement 2: Automatic Sensitivity Classification**
- Property Test: Verify classification for all data types
- Unit Tests: Configuration override examples
- Edge Cases: Unknown data types, missing configuration

**Requirement 3: Multi-Tier Vault Architecture**
- Property Test: Token reuse in session vault, no reuse in ephemeral vault
- Unit Tests: Vault initialization with different backends
- Edge Cases: Empty vaults, concurrent access

**Requirement 4: Session Vault Token Management**
- Property Test: Deduplication, retention period enforcement
- Unit Tests: Specific retention periods, extend_on_access modes
- Edge Cases: Retention period boundaries, clock skew

**Requirement 5: Ephemeral Vault Token Management**
- Property Test: Single-use consumption, expiration enforcement
- Unit Tests: Different expiration modes, specific expiration times
- Edge Cases: Expiration boundaries, concurrent retrieval

**Requirement 6: Token Format and Identification**
- Property Test: Token format correctness, global uniqueness
- Unit Tests: Token parsing examples, prefix validation
- Edge Cases: Malformed tokens, collision detection

**Requirement 7: Vault Cleanup and Maintenance**
- Property Test: Cleanup removes all expired tokens
- Unit Tests: Cleanup intervals, concurrent cleanup and operations
- Edge Cases: Empty vaults, large token counts

**Requirement 8: Audit Trail and Monitoring**
- Property Test: Audit log completeness, no confidential data leakage
- Unit Tests: Specific audit log formats, correlation IDs
- Edge Cases: Audit logging disabled, log rotation

**Requirement 9: Configuration and Policy Management**
- Property Test: Configuration precedence, runtime updates
- Unit Tests: Domain presets, validation errors
- Edge Cases: Missing configuration files, partial configurations

**Requirement 10: Vault Backend Compatibility**
- Property Test: Independent backend selection
- Unit Tests: Each backend implementation (memory, Redis, encrypted DB)
- Edge Cases: Backend failures, connection loss

**Requirement 11: Token Resolution and Unmasking**
- Property Test: Round-trip correctness, error handling
- Unit Tests: Specific error scenarios (expired, consumed, not found)
- Edge Cases: Invalid token formats, session mismatches

**Requirement 12: Data Masking and Token Generation**
- Property Test: Multiple detections generate multiple tokens
- Unit Tests: Specific masking examples, output structure
- Edge Cases: Empty input, no detections, overlapping spans

**Requirement 13: Error Handling and Resilience**
- Property Test: Retry behavior, graceful degradation
- Unit Tests: Specific error scenarios, reconnection logic
- Edge Cases: Repeated failures, timeout boundaries

**Requirement 14: Migration and Backward Compatibility**
- Property Test: Migration classification correctness
- Unit Tests: Legacy token resolution, migration report generation
- Edge Cases: Empty source vault, mixed token formats

**Requirement 15: Performance and Scalability**
- Performance Tests: Throughput benchmarks, capacity tests
- Load Tests: Concurrent operations, large vault sizes
- Note: Not covered by property tests (performance is not a functional property)

**Requirement 16: Security and Access Control**
- Property Test: RBAC enforcement, encryption key separation
- Unit Tests: Authentication scenarios, key rotation
- Edge Cases: Unauthorized access attempts, missing credentials

**Requirement 17: Testing and Validation**
- Property Tests: Round-trip, idempotence, single-use, expiration invariants
- Unit Tests: Test utilities, test mode features
- Edge Cases: Test mode edge cases

**Requirement 18: Documentation and Developer Experience**
- Manual Review: Documentation completeness, code examples
- Note: Not covered by automated tests

### Test Data Generators

**Hypothesis Strategies for Data Types**:

```python
from hypothesis import strategies as st

# Email addresses
emails = st.emails()

# SSN (US Social Security Number)
ssns = st.from_regex(r'\d{3}-\d{2}-\d{4}', fullmatch=True)

# Credit card numbers (with valid Luhn checksum)
def credit_card_strategy():
    # Generate valid credit card numbers
    return st.integers(min_value=1000000000000000, max_value=9999999999999999).filter(
        lambda n: luhn_checksum(str(n))
    )

# API keys
api_keys = st.from_regex(r'[A-Za-z0-9]{32,64}', fullmatch=True)

# IP addresses
ip_addresses = st.ip_addresses(v=4).map(str)

# Composite strategy for all data types
all_confidential_data = st.one_of(
    emails,
    ssns,
    credit_card_strategy(),
    api_keys,
    ip_addresses,
    # ... add all 140+ types
)
```

### Integration Test Scenarios

**Scenario 1: End-to-End Masking and Unmasking**
```python
def test_e2e_mask_unmask():
    text = "My email is user@example.com and my SSN is 123-45-6789"
    session_id = "test_session"
    
    # Mask
    masked = framework.mask(text, session_id)
    assert "user@example.com" not in masked
    assert "123-45-6789" not in masked
    assert "STKN_EMAIL" in masked
    assert "ETKN_SSN" in masked
    
    # Unmask
    unmasked = framework.unmask(masked, session_id)
    assert unmasked == text
```

**Scenario 2: Multi-Tier Vault Interaction**
```python
def test_multi_tier_interaction():
    session_id = "test_session"
    
    # Store session-level data
    email_token = orchestrator.store("user@example.com", "EMAIL", "PII", "LOW", session_id)
    assert email_token.startswith("⟨STKN_")
    
    # Store ephemeral-level data
    ssn_token = orchestrator.store("123-45-6789", "SSN", "PII", "CRITICAL", session_id)
    assert ssn_token.startswith("⟨ETKN_")
    
    # Retrieve from correct vaults
    assert orchestrator.retrieve(email_token, session_id) == "user@example.com"
    assert orchestrator.retrieve(ssn_token, session_id) == "123-45-6789"
    
    # Verify deduplication in session vault only
    email_token2 = orchestrator.store("user@example.com", "EMAIL", "PII", "LOW", session_id)
    assert email_token2 == email_token
    
    ssn_token2 = orchestrator.store("123-45-6789", "SSN", "PII", "CRITICAL", session_id)
    assert ssn_token2 != ssn_token  # No deduplication in ephemeral vault
```

**Scenario 3: Configuration Override**
```python
def test_configuration_override():
    # Default: EMAIL is session-level
    config = {
        "vault": {
            "sensitivity_overrides": {
                "EMAIL": "ephemeral"  # Override to ephemeral
            }
        }
    }
    
    framework = EthosFramework(config)
    session_id = "test_session"
    
    token = framework.mask_value("user@example.com", "EMAIL", session_id)
    assert token.startswith("⟨ETKN_")  # Should use ephemeral vault due to override
```

**Scenario 4: Migration from Single-Tier to Multi-Tier**
```python
def test_migration():
    # Setup: Populate old single-tier vault
    old_vault = Vault(backend=MemoryBackend())
    old_vault.store("user@example.com", "EMAIL", "PII", "LOW", "sess1")
    old_vault.store("123-45-6789", "SSN", "PII", "CRITICAL", "sess1")
    
    # Run migration
    migration = MigrationUtility(
        source_vault=old_vault,
        session_vault=session_vault,
        ephemeral_vault=ephemeral_vault,
        classifier=classifier
    )
    report = migration.run()
    
    # Verify migration results
    assert report["total_tokens"] == 2
    assert report["migrated_to_session"] == 1  # EMAIL
    assert report["migrated_to_ephemeral"] == 1  # SSN
    assert report["failed"] == 0
```

### Performance Test Benchmarks

**Throughput Tests**:
```python
def test_session_vault_storage_throughput():
    """Session vault should support 1000+ storage ops/sec"""
    session_id = "perf_test"
    start = time.time()
    
    for i in range(1000):
        session_vault.store(f"value_{i}", "TEST_TYPE", "TEST", "LOW", session_id)
    
    elapsed = time.time() - start
    ops_per_sec = 1000 / elapsed
    assert ops_per_sec >= 1000, f"Only achieved {ops_per_sec} ops/sec"

def test_session_vault_retrieval_throughput():
    """Session vault should support 5000+ retrieval ops/sec"""
    session_id = "perf_test"
    
    # Setup: Store 1000 tokens
    tokens = []
    for i in range(1000):
        token = session_vault.store(f"value_{i}", "TEST_TYPE", "TEST", "LOW", session_id)
        tokens.append(token)
    
    # Measure retrieval throughput
    start = time.time()
    for _ in range(5):
        for token in tokens:
            session_vault.retrieve(token, session_id)
    
    elapsed = time.time() - start
    ops_per_sec = 5000 / elapsed
    assert ops_per_sec >= 5000, f"Only achieved {ops_per_sec} ops/sec"
```

**Capacity Tests**:
```python
def test_session_vault_capacity():
    """Session vault should efficiently store 1M+ active tokens"""
    session_id = "capacity_test"
    
    # Store 1 million tokens
    for i in range(1_000_000):
        session_vault.store(f"value_{i}", "TEST_TYPE", "TEST", "LOW", session_id)
        
        if i % 100_000 == 0:
            # Check memory usage periodically
            memory_mb = get_memory_usage_mb()
            assert memory_mb < 1000, f"Memory usage too high: {memory_mb}MB at {i} tokens"
```

### Test Execution Strategy

**Unit Tests**: Run on every commit
- Fast execution (< 5 minutes total)
- High coverage of specific scenarios
- Immediate feedback on regressions

**Property Tests**: Run on every commit with reduced iterations (10-20)
- Moderate execution time (< 10 minutes)
- Broad coverage of input space
- Catch edge cases early

**Property Tests (Full)**: Run nightly with full iterations (100+)
- Longer execution time (30-60 minutes)
- Comprehensive input space exploration
- Catch rare edge cases

**Integration Tests**: Run on every PR
- Moderate execution time (< 15 minutes)
- End-to-end scenario validation
- Verify component interactions

**Performance Tests**: Run weekly and before releases
- Long execution time (1-2 hours)
- Validate throughput and capacity requirements
- Detect performance regressions

**Migration Tests**: Run on every PR affecting vault structure
- Moderate execution time (< 10 minutes)
- Validate backward compatibility
- Ensure smooth upgrade path

