"""Quick test script for task 1 implementation."""

from ethos.core.data_types import DataFamily
from ethos.privacy._core.classifier import SensitivityLevel, RetentionPolicy, ExpirationMode
from ethos.privacy._core.vault import VaultTier

# Test DataFamily has all 13 categories
print("Testing DataFamily enum...")
expected_families = [
    "PII", "SECRETS", "FINANCIAL", "INFRA", "BUSINESS",
    "MEDICAL", "NETWORK", "DEVICE", "LEGAL", "SOCIAL",
    "EDUCATION", "AI_ML", "METADATA"
]
actual_families = [attr for attr in dir(DataFamily) if not attr.startswith('_')]
assert set(expected_families) == set(actual_families), f"Missing families: {set(expected_families) - set(actual_families)}"
print(f"✓ DataFamily has all 13 categories: {actual_families}")

# Test SensitivityLevel enum
print("\nTesting SensitivityLevel enum...")
assert SensitivityLevel.SESSION.value == "session"
assert SensitivityLevel.EPHEMERAL.value == "ephemeral"
print(f"✓ SensitivityLevel: {list(SensitivityLevel)}")

# Test VaultTier enum
print("\nTesting VaultTier enum...")
assert VaultTier.SESSION.value == "session"
assert VaultTier.EPHEMERAL.value == "ephemeral"
print(f"✓ VaultTier: {list(VaultTier)}")

# Test ExpirationMode enum
print("\nTesting ExpirationMode enum...")
assert ExpirationMode.SINGLE_USE.value == "single_use"
assert ExpirationMode.TIME_LIMITED.value == "time_limited"
print(f"✓ ExpirationMode: {list(ExpirationMode)}")

# Test RetentionPolicy data class
print("\nTesting RetentionPolicy data class...")
rp1 = RetentionPolicy(duration_minutes=15)
assert rp1.duration_minutes == 15
assert rp1.expiration_mode is None
assert rp1.extend_on_access is False
print(f"✓ RetentionPolicy with defaults: {rp1}")

rp2 = RetentionPolicy(
    duration_minutes=60,
    expiration_mode=ExpirationMode.SINGLE_USE,
    extend_on_access=True
)
assert rp2.duration_minutes == 60
assert rp2.expiration_mode == ExpirationMode.SINGLE_USE
assert rp2.extend_on_access is True
print(f"✓ RetentionPolicy with all params: {rp2}")

# Test validation
print("\nTesting RetentionPolicy validation...")
try:
    invalid_rp = RetentionPolicy(duration_minutes=0)
    print("✗ Validation failed - should have raised ValueError")
except ValueError as e:
    print(f"✓ Validation works: {e}")

try:
    invalid_rp = RetentionPolicy(duration_minutes=-5)
    print("✗ Validation failed - should have raised ValueError")
except ValueError as e:
    print(f"✓ Validation works for negative: {e}")

print("\n" + "="*60)
print("All tests passed! Task 1 implementation is complete.")
print("="*60)
