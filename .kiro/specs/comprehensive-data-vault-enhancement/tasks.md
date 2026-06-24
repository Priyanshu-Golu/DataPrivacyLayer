# Implementation Plan: Comprehensive Data Vault Enhancement

## Overview

This implementation plan converts the comprehensive data vault enhancement design into actionable coding tasks. The feature expands the Ethos privacy framework to detect 140+ confidential data types across 13 categories and implements a multi-tier vault system with Session Vault (longer retention) and Ephemeral Vault (short-lived tokens). Implementation will be in Python.

The approach follows an incremental strategy: establish core infrastructure first, then expand detection capabilities, implement vault tiers independently, integrate them through the orchestrator, and finally add cross-cutting concerns like cleanup, migration, and monitoring.

## Tasks

- [-] 1. Set up enhanced data type definitions and classification infrastructure
  - Create new data type category enums for the 9 new categories (Medical, Business, Network, Device, Legal, Social, Education, AI/ML, Metadata)
  - Define SensitivityLevel enum (SESSION, EPHEMERAL) in `ethos/privacy/_core/classifier/sensitivity_level.py`
  - Define VaultTier enum (SESSION, EPHEMERAL) in `ethos/privacy/_core/vault/vault_tier.py`
  - Create RetentionPolicy and ExpirationMode data classes
  - _Requirements: 2.1-2.9, 3.1-3.2_

- [ ] 1.1 Write property test for sensitivity classification
  - **Property 3: Ephemeral Sensitivity Classification**
  - **Property 4: Session Sensitivity Classification**
  - **Validates: Requirements 2.1-2.7**

- [ ] 2. Implement Sensitivity Classifier
  - [ ] 2.1 Create SensitivityClassifier class in `ethos/privacy/_core/classifier/sensitivity_classifier.py`
    - Implement `__init__` with configuration loading
    - Implement `classify(data_type, family)` method with default classification rules
    - Implement `get_retention_policy(data_type, sensitivity)` method
    - Support configuration overrides via config parameter
    - _Requirements: 2.1-2.9, 9.1-9.2_

  - [ ] 2.2 Write property tests for classifier
    - **Property 5: Configuration Override Precedence**
    - **Property 6: Default to Ephemeral for Unknown Types**
    - **Validates: Requirements 2.8, 2.9**

  - [ ] 2.3 Write unit tests for SensitivityClassifier
    - Test default classifications for all data type categories
    - Test configuration override behavior
    - Test unknown data type fallback to ephemeral
    - _Requirements: 2.1-2.9_

- [ ] 3. Enhance Token Engine for multi-tier support
  - [ ] 3.1 Update token generation in `ethos/privacy/_core/vault/token_engine.py`
    - Modify `generate_token` to accept VaultTier parameter
    - Generate STKN prefix for SESSION tier tokens
    - Generate ETKN prefix for EPHEMERAL tier tokens
    - Implement `parse_token` to extract vault tier, type, and hex
    - Implement `get_vault_tier` to determine tier from token prefix
    - _Requirements: 6.1-6.7_

  - [ ] 3.2 Write property tests for token format
    - **Property 14: Session Token Format Correctness**
    - **Property 15: Ephemeral Token Format Correctness**
    - **Property 16: Global Token Uniqueness**
    - **Property 17: Token Parsing Completeness**
    - **Validates: Requirements 6.1-6.7**

  - [ ] 3.3 Write unit tests for enhanced token engine
    - Test STKN token generation and parsing
    - Test ETKN token generation and parsing
    - Test invalid token format handling
    - Test token uniqueness across tiers
    - _Requirements: 6.1-6.7_

- [ ] 4. Implement Session Vault
  - [ ] 4.1 Create SessionVault class in `ethos/privacy/_core/vault/session_vault.py`
    - Implement `__init__` with backend, retention policies, and extend_on_access configuration
    - Implement `store` method with value deduplication via value_hash
    - Implement token reuse logic for existing values within retention period
    - Implement `retrieve` method with retention period checking
    - Update last_access_at timestamp on retrieval
    - Implement extend_on_access logic if enabled
    - Implement `cleanup_expired` method to remove expired tokens
    - Add proper error handling (VaultAccessError, TokenExpiredError)
    - _Requirements: 3.1, 3.3, 3.5, 4.1-4.9, 11.1, 11.3_

  - [ ] 4.2 Write property tests for Session Vault
    - **Property 7: Session Vault Token Reuse (Deduplication)**
    - **Property 11: Session Vault Retention Period Enforcement**
    - **Property 29: Session Token Idempotence**
    - **Validates: Requirements 3.5, 4.2, 4.5, 17.8**

  - [ ] 4.3 Write unit tests for Session Vault
    - Test token storage and retrieval
    - Test deduplication for same values
    - Test retention period expiration
    - Test extend_on_access behavior
    - Test per-type retention policy overrides
    - Test error conditions (expired, not found, session mismatch)
    - _Requirements: 3.1, 3.3, 3.5, 4.1-4.9_

- [ ] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Implement Ephemeral Vault
  - [ ] 6.1 Create EphemeralVault class in `ethos/privacy/_core/vault/ephemeral_vault.py`
    - Implement `__init__` with backend, expiration policies, and mode policies
    - Implement `store` method that always generates new unique tokens (no deduplication)
    - Implement `retrieve` method with expiration checking
    - Implement single-use mode: delete token after first retrieval
    - Implement time-limited mode: allow multiple retrievals until expiration
    - Implement `cleanup_expired` method to remove expired tokens
    - Add proper error handling (VaultAccessError, TokenExpiredError, TokenConsumedError)
    - _Requirements: 3.2, 3.4, 3.6, 5.1-5.10, 11.2, 11.4_

  - [ ] 6.2 Write property tests for Ephemeral Vault
    - **Property 8: Ephemeral Vault Single-Use Consumption**
    - **Property 12: Ephemeral Vault Expiration Enforcement**
    - **Property 13: Ephemeral Vault No Deduplication**
    - **Validates: Requirements 3.6, 5.4, 5.5, 5.8, 5.9, 5.10**

  - [ ] 6.3 Write unit tests for Ephemeral Vault
    - Test token storage and retrieval
    - Test no deduplication (same value generates different tokens)
    - Test single-use mode consumption
    - Test time-limited mode multiple retrievals
    - Test expiration enforcement
    - Test per-type expiration policy overrides
    - Test error conditions (expired, consumed, not found)
    - _Requirements: 3.2, 3.4, 3.6, 5.1-5.10_

- [ ] 7. Implement Vault Orchestrator
  - [ ] 7.1 Create VaultOrchestrator class in `ethos/privacy/_core/vault/vault_orchestrator.py`
    - Implement `__init__` with both vault instances, classifier, audit log, and alert engine
    - Implement `store` method that classifies data and routes to appropriate vault
    - Implement `retrieve` method that parses token prefix and routes to appropriate vault
    - Implement `revoke` method to revoke tokens across both vaults
    - Implement `purge` method to delete tokens across both vaults
    - Implement `get_health_status` method for both vault tiers
    - _Requirements: 3.7-3.9, 13.8_

  - [ ] 7.2 Write property tests for Vault Orchestrator
    - **Property 9: Vault Routing by Sensitivity**
    - **Property 10: Token Prefix Determines Vault Tier**
    - **Property 28: Round-Trip Property (Core Correctness)**
    - **Validates: Requirements 3.7, 3.8, 11.1, 11.2, 12.1, 17.7**

  - [ ] 7.3 Write unit tests for Vault Orchestrator
    - Test routing to session vault for session-level data
    - Test routing to ephemeral vault for ephemeral-level data
    - Test retrieval routing based on token prefix
    - Test revoke and purge across both vaults
    - Test health status reporting
    - _Requirements: 3.7-3.9, 13.8_

- [ ] 8. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Expand pattern definitions for 140+ data types
  - [ ] 9.1 Create new pattern files for new categories
    - Create `ethos/privacy/_core/scanner/patterns/medical.py` with 10 medical data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/business.py` with 12 business data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/network.py` with 11 network data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/device.py` with 7 device data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/legal.py` with 6 legal data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/social.py` with 8 social data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/education.py` with 4 education data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/ai_ml.py` with 6 AI/ML data type patterns
    - Create `ethos/privacy/_core/scanner/patterns/metadata.py` with 5 metadata patterns
    - _Requirements: 1.5-1.13_

  - [ ] 9.2 Enhance existing pattern files
    - Expand `ethos/privacy/_core/scanner/patterns/secrets.py` from 8 to 21 types
    - Expand `ethos/privacy/_core/scanner/patterns/pii.py` from 12 to 15 types
    - Expand `ethos/privacy/_core/scanner/patterns/financial.py` from 10 to 14 types
    - Rename `ethos/privacy/_core/scanner/patterns/infra.py` to `auth.py` and expand to 15 types
    - _Requirements: 1.1-1.4_

  - [ ] 9.3 Write property test for comprehensive detection
    - **Property 1: Comprehensive Data Type Detection**
    - **Validates: Requirements 1.1-1.13**

  - [ ] 9.4 Write unit tests for pattern detection
    - Test detection for each of the 140+ data types with valid examples
    - Test pattern validation (Luhn for credit cards, etc.)
    - Test confidence scores
    - _Requirements: 1.1-1.13_

- [ ] 10. Update Universal Scanner for multi-engine detection
  - [ ] 10.1 Enhance scanner deduplication logic
    - Update Universal Scanner to handle overlapping detections from multiple engines
    - Implement highest confidence selection when multiple engines detect same span
    - _Requirements: 1.14_

  - [ ] 10.2 Write property test for highest confidence selection
    - **Property 2: Highest Confidence Detection Wins**
    - **Validates: Requirements 1.14**

  - [ ] 10.3 Write unit tests for scanner deduplication
    - Test overlapping detection handling
    - Test confidence-based selection
    - _Requirements: 1.14_

- [ ] 11. Implement Cleanup Manager
  - [ ] 11.1 Create CleanupManager class in `ethos/privacy/_core/vault/cleanup_manager.py`
    - Implement `__init__` with both vault instances and configurable intervals
    - Implement `start` method to launch background cleanup threads
    - Implement `stop` method to gracefully stop cleanup threads
    - Implement `run_cleanup_now` method for manual cleanup trigger
    - Implement background cleanup logic for both vaults with separate intervals
    - _Requirements: 7.1-7.9_

  - [ ] 11.2 Write property tests for cleanup
    - **Property 18: Cleanup Removes Expired Tokens**
    - **Property 19: Cleanup Reports Deletion Count**
    - **Validates: Requirements 7.5, 7.6, 7.7**

  - [ ] 11.3 Write unit tests for Cleanup Manager
    - Test background cleanup execution
    - Test cleanup intervals
    - Test manual cleanup trigger
    - Test concurrent cleanup and vault operations
    - Test cleanup with Redis TTL backend
    - _Requirements: 7.1-7.9_

- [ ] 12. Implement Audit Logging enhancements
  - [ ] 12.1 Enhance AuditLog in `ethos/privacy/_core/audit/audit_log.py`
    - Add logging for token creation with vault tier information
    - Add logging for token retrieval with vault tier information
    - Add logging for token deletion with reason (expired, consumed, manual)
    - Add logging for token retrieval failures
    - Implement correlation ID support for related operations
    - Ensure audit logs never contain original confidential values
    - _Requirements: 8.1-8.7_

  - [ ] 12.2 Write property tests for audit logging
    - **Property 20: Audit Log Completeness**
    - **Property 21: Audit Log Correlation IDs**
    - **Property 22: Audit Logs Exclude Confidential Values**
    - **Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.6, 8.7**

  - [ ] 12.3 Write unit tests for audit logging
    - Test audit log entries for all operation types
    - Test correlation ID propagation
    - Test that confidential values are excluded
    - Test audit log destinations (file, database, external service)
    - _Requirements: 8.1-8.7_

- [ ] 13. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 14. Implement Configuration Management
  - [ ] 14.1 Create configuration schema and loader in `ethos/privacy/config/vault_config.py`
    - Define configuration schema for retention policies, expiration policies, sensitivity overrides
    - Implement configuration file loading and validation
    - Implement configuration precedence: explicit overrides > domain presets > defaults
    - Implement runtime configuration update support
    - Add validation error handling with fallback to defaults
    - _Requirements: 9.1-9.9_

  - [ ] 14.2 Create domain preset configurations
    - Create `ethos/privacy/config/presets/banking.yaml` with banking-specific policies
    - Create `ethos/privacy/config/presets/medical.yaml` with healthcare-specific policies
    - Create `ethos/privacy/config/presets/legal.yaml` with legal-specific policies
    - _Requirements: 9.3_

  - [ ] 14.3 Write property tests for configuration
    - **Property 23: Configuration Precedence Order**
    - **Property 24: Invalid Configuration Fallback**
    - **Property 25: Runtime Configuration Applies to New Tokens Only**
    - **Validates: Requirements 9.4, 9.6, 9.8, 9.9**

  - [ ] 14.4 Write unit tests for configuration management
    - Test configuration file loading
    - Test precedence order (explicit > preset > default)
    - Test validation error handling
    - Test runtime configuration updates
    - Test domain preset loading
    - _Requirements: 9.1-9.9_

- [ ] 15. Implement Backend Compatibility enhancements
  - [ ] 15.1 Ensure backend interface supports both vault tiers
    - Verify BaseVaultBackend interface works for both Session and Ephemeral vaults
    - Update Redis backend to use TTL features for automatic expiration
    - Update encrypted database backend with separate encryption keys per vault tier
    - Test independent backend selection (e.g., Session uses Redis, Ephemeral uses DB)
    - _Requirements: 10.1-10.10_

  - [ ] 15.2 Write property tests for backend compatibility
    - **Property 26: Independent Backend Selection**
    - **Property 27: Encrypted Backend Data Protection**
    - **Validates: Requirements 10.7, 10.9**

  - [ ] 15.3 Write unit tests for backend implementations
    - Test memory backend with both vault tiers
    - Test Redis backend with TTL features
    - Test encrypted database backend with separate keys
    - Test mixed backend configurations
    - _Requirements: 10.1-10.10_

- [ ] 16. Implement Error Handling and Resilience
  - [ ] 16.1 Add retry logic and graceful degradation
    - Implement retry with exponential backoff for vault storage operations
    - Implement graceful degradation: use ephemeral vault if session vault fails
    - Implement fail-fast for ephemeral vault failures
    - Implement backend reconnection logic with exponential backoff
    - Add structured error logging for all error types
    - _Requirements: 13.1-13.7_

  - [ ] 16.2 Write property tests for error handling
    - **Property 33: Retry on Storage Failure**
    - **Property 34: Graceful Degradation on Session Vault Failure**
    - **Property 35: Fail-Fast on Ephemeral Vault Failure**
    - **Property 36: Health Check Information Completeness**
    - **Validates: Requirements 13.1, 13.2, 13.4, 13.5, 13.8**

  - [ ] 16.3 Write unit tests for error handling
    - Test retry logic with transient failures
    - Test graceful degradation scenarios
    - Test fail-fast scenarios
    - Test reconnection logic
    - Test health check endpoints
    - _Requirements: 13.1-13.8_

- [ ] 17. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 18. Implement Migration Utility
  - [ ] 18.1 Create migration utility in `ethos/privacy/migration/vault_migrator.py`
    - Implement migration from single-tier to multi-tier vault
    - Classify existing tokens by data type and route to appropriate vault tier
    - Preserve token IDs where possible
    - Generate migration report with counts per vault tier
    - Handle migration errors gracefully and continue with remaining tokens
    - _Requirements: 14.1-14.4_

  - [ ] 18.2 Implement legacy token compatibility mode
    - Add compatibility mode to VaultOrchestrator
    - Implement legacy token (TKN format) resolution by searching both vaults
    - Optionally regenerate legacy tokens in new format
    - Log all legacy token resolutions for monitoring
    - _Requirements: 14.5-14.8_

  - [ ] 18.3 Write property tests for migration
    - **Property 37: Migration Token Classification**
    - **Property 38: Migration Token ID Preservation**
    - **Property 39: Legacy Token Compatibility**
    - **Validates: Requirements 14.2, 14.3, 14.5, 14.6**

  - [ ] 18.4 Write unit tests for migration
    - Test migration from single-tier vault
    - Test token classification during migration
    - Test token ID preservation
    - Test migration report generation
    - Test legacy token resolution
    - Test compatibility mode
    - _Requirements: 14.1-14.8_

- [ ] 19. Implement Security and Access Control enhancements
  - [ ] 19.1 Add authentication and RBAC support
    - Implement authentication for vault operations
    - Implement role-based access control (RBAC)
    - Support separate credentials for Session and Ephemeral vaults
    - Implement unauthorized access logging and denial
    - _Requirements: 16.1-16.3, 16.6-16.7_

  - [ ] 19.2 Implement encryption key management
    - Use separate encryption keys for Session and Ephemeral vaults in encrypted backend
    - Implement key rotation support without service interruption
    - Integrate with external secret management systems for credential storage
    - _Requirements: 16.4-16.5, 16.8_

  - [ ] 19.3 Write property tests for security
    - **Property 40: RBAC Enforcement**
    - **Property 41: Separate Encryption Keys Per Vault Tier**
    - **Property 42: Unauthorized Access Denial and Logging**
    - **Validates: Requirements 16.2, 16.4, 16.7**

  - [ ] 19.4 Write unit tests for security features
    - Test authentication mechanisms
    - Test RBAC enforcement
    - Test separate encryption keys
    - Test key rotation
    - Test unauthorized access scenarios
    - _Requirements: 16.1-16.8_

- [ ] 20. Implement Testing Utilities
  - [ ] 20.1 Create test mode utilities in `ethos/privacy/testing/`
    - Implement test mode with in-memory backends
    - Create utilities to inspect vault contents in test mode
    - Create utilities to simulate token expiration
    - Create utilities to simulate backend failures
    - Create utilities to validate token format correctness
    - Create utilities to verify data type detection accuracy
    - _Requirements: 17.1-17.6_

  - [ ] 20.2 Write unit tests for testing utilities
    - Test test mode initialization
    - Test vault inspection utilities
    - Test expiration simulation
    - Test failure simulation
    - _Requirements: 17.1-17.6_

- [ ] 21. Integration and wiring
  - [ ] 21.1 Wire all components together in main Ethos framework
    - Update main Ethos class to initialize VaultOrchestrator with both vault tiers
    - Update scanner integration to use VaultOrchestrator for token storage
    - Update token resolver to use VaultOrchestrator for token retrieval
    - Initialize CleanupManager and start background cleanup
    - Wire configuration loading into all components
    - _Requirements: All requirements_

  - [ ] 21.2 Write integration tests
    - Test end-to-end masking and unmasking flow
    - Test multi-tier vault interaction
    - Test cleanup during active operations
    - Test configuration changes during runtime
    - Test migration and legacy token resolution
    - _Requirements: All requirements_

  - [ ] 21.3 Write property test for multiple detections
    - **Property 32: Multiple Detections Generate Multiple Tokens**
    - **Validates: Requirements 12.6**

  - [ ] 21.4 Write property test for invalid token handling
    - **Property 30: Invalid Token Format Error**
    - **Property 31: Non-Existent Token Error**
    - **Validates: Requirements 11.5, 11.6**

- [ ] 22. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at reasonable breaks
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples, edge cases, and error conditions
- Implementation language: Python
- All property tests must run at least 100 iterations due to randomization
- Property tests use the `hypothesis` library for property-based testing
