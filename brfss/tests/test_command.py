from pathlib import Path

import pytest
from django.core.management import CommandError, call_command


def test_prepare_brfss_requires_existing_source(tmp_path: Path) -> None:
    with pytest.raises(CommandError, match="introuvable"):
        call_command("prepare_brfss", str(tmp_path / "absent.XPT"))
