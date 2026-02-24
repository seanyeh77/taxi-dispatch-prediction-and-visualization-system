"""Tests for main module."""

import pytest
from src.main import main


def test_main_runs_without_error():
    """Test that main function runs without raising an error."""
    try:
        main()
        assert True
    except Exception as e:
        pytest.fail(f"main() raised an exception: {e}")


def test_main_callable():
    """Test that main is callable."""
    assert callable(main)
