import pytest

from fake_minutes import install_past


@pytest.fixture(autouse=True)
def no_past_seasons(monkeypatch):
    """By default no past season is saved, so no test reads the real data/past.
    A test that needs past seasons calls install_past() itself."""
    return install_past(monkeypatch, {})
