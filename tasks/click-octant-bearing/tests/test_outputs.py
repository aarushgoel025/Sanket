"""Outputs verifier placeholder for Harbor template compatibility.

Primary feature and regression checks live in test_bearing_type.py.
"""

from pathlib import Path


def test_outputs() -> None:
    """Verify workspace directory is initialized in test runner context."""
    assert Path(".").exists()
