from pathlib import Path

import pytest

from data360.demo.seed import seed


@pytest.mark.unit
def test_seed_writes_marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA360_DATA_ROOT", str(tmp_path))
    from data360.config.settings import get_settings

    get_settings.cache_clear()
    marker = seed()
    assert marker.exists()
    text = marker.read_text()
    assert "seed=42" in text
    get_settings.cache_clear()
