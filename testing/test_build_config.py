"""Run the preflight checks as tests, and prove the safety check really bites."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import preflight


@pytest.mark.parametrize("name", preflight.CHECKS)
def test_preflight(name):
    preflight.CHECKS[name]()


@pytest.mark.parametrize("kickstart", ["", "graphical\\nclearpart --all", "graphical\\nautopart", "text"])
def test_unsafe_installer_config_is_rejected(monkeypatch, kickstart):
    config = f'[customizations.installer.kickstart]\ncontents = "{kickstart}"\n'
    monkeypatch.setattr(preflight, "read", lambda path: config)
    with pytest.raises(AssertionError):
        preflight.check_installer_is_interactive()


def test_hidden_build_failure_is_rejected(monkeypatch):
    original = preflight.read("os/base-image/Containerfile")
    monkeypatch.setattr(preflight, "read", lambda path: original + "\nRUN dnf install -y x || true\n")
    with pytest.raises(AssertionError):
        preflight.check_containerfile()
