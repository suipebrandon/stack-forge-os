"""Quick checks to run before committing. Needs Python 3.11+ and PyYAML.

Usage: python3 preflight.py
It cannot prove the ISO works: only a real build and boot test can.
"""
import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent
FEDORA = "45"
# Kickstart commands that would let the installer touch disks without asking.
DISK_COMMANDS = {"clearpart", "autopart", "zerombr", "ignoredisk", "part", "partition", "reqpart"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def code_lines(text):
    """Lines with comments and blank lines removed."""
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def check_workflow():
    import yaml
    jobs = yaml.safe_load(read(".github/workflows/stackforge-iso.yml"))["jobs"]
    steps = jobs["build-iso"]["steps"]
    assert any("os/base-image/build.sh" in s.get("run", "") for s in steps), "CI must run build.sh"
    uploads = [s for s in steps if "upload-artifact" in s.get("uses", "")]
    assert uploads, "ISO upload step missing"
    assert uploads[0]["with"].get("if-no-files-found") == "error", "a missing ISO must fail CI"


def check_installer_is_interactive():
    config = tomllib.loads(read("os/base-image/config.toml"))
    kickstart = config["customizations"]["installer"]["kickstart"]["contents"]
    commands = {line.split()[0] for line in code_lines(kickstart)}
    assert commands, "empty kickstart: the ISO would erase the first disk unattended"
    assert not commands & DISK_COMMANDS, f"unsafe disk commands: {sorted(commands & DISK_COMMANDS)}"
    assert "graphical" in commands, "installer must be graphical"


def check_containerfile():
    code = "\n".join(code_lines(read("os/base-image/Containerfile")))
    assert re.search(rf"^FROM quay\.io/fedora/fedora-bootc:{FEDORA}$", code, re.M), \
        f"base must be fedora-bootc:{FEDORA}"
    assert "|| true" not in code, "'|| true' hides build failures"
    for item in ("plasma-desktop", "plasmalogin.service", "flathub.flatpakrepo", "bootc container lint"):
        assert item in code, f"{item} missing"


def check_build_script():
    code = "\n".join(code_lines(read("os/base-image/build.sh")))
    assert "set -euo pipefail" in code, "build.sh must stop on errors"
    assert "--config /config.toml" in code, "build.sh must use the safe installer config"
    assert "bootiso/install.iso" in code, "build.sh must check that the ISO exists"


CHECKS = {
    "GitHub workflow": check_workflow,
    "installer asks before touching disks": check_installer_is_interactive,
    "Containerfile": check_containerfile,
    "build.sh": check_build_script,
}


def main():
    ok = True
    for name, check in CHECKS.items():
        try:
            check()
            print(f"PASS {name}")
        except Exception as error:
            ok = False
            print(f"FAIL {name}: {error!r}")
    print("RESULT:", "all checks pass" if ok else "fix the failures above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
