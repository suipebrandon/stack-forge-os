"""App metadata schema tests (TESTPLAN T-011)."""
import json
import pathlib
import sys

import pytest
from jsonschema import Draft7Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "runtime-manager"))
from resolver import COMPAT_LABEL, RUNTIME_BACKEND

SCHEMA = json.loads((ROOT / "stack-store/app-schema.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((ROOT / "stack-store/example-app.json").read_text(encoding="utf-8"))
VALID_PAIRS = {
    ("linux-app", "flatpak"),
    ("windows-app", "wine"),
    ("windows-app", "proton"),
    ("windows-game", "proton"),
    ("android-app", "waydroid"),
    ("web-app", "browser"),
}
TYPES = SCHEMA["properties"]["type"]["enum"]
RUNTIMES = SCHEMA["properties"]["runtime"]["enum"]


def is_valid(**changes):
    return Draft7Validator(SCHEMA).is_valid({**EXAMPLE, **changes})


def test_schema_and_example_are_valid():
    Draft7Validator.check_schema(SCHEMA)
    assert is_valid()


@pytest.mark.parametrize("app_id", [
    "org.gnome.Calculator", "com.visualstudio.code", "org.libreoffice.LibreOffice",
    "org.gimp.GIMP", "io.github.some_dev.My-App",
])
def test_real_app_ids_are_accepted(app_id):
    assert is_valid(id=app_id)


@pytest.mark.parametrize("app_id", [
    "", "calculator", "org..app", ".org.app", "org.app.", "org.my app", "../etc.passwd", "org.app\n",
])
def test_bad_app_ids_are_rejected(app_id):
    assert not is_valid(id=app_id)


@pytest.mark.parametrize("app_type", TYPES)
@pytest.mark.parametrize("runtime", RUNTIMES)
def test_only_matching_type_and_runtime_pairs_are_accepted(app_type, runtime):
    assert is_valid(type=app_type, runtime=runtime) == ((app_type, runtime) in VALID_PAIRS)


@pytest.mark.parametrize("field", SCHEMA["required"])
def test_required_fields(field):
    app = {key: value for key, value in EXAMPLE.items() if key != field}
    assert not Draft7Validator(SCHEMA).is_valid(app)


def test_bad_values_are_rejected():
    assert not is_valid(architecture=["riscv"])
    assert not is_valid(architecture=[])
    assert not is_valid(runtime="docker")
    assert not is_valid(needsArmTranslation="yes")


def test_schema_and_resolver_agree():
    assert set(RUNTIMES) == set(RUNTIME_BACKEND)
    assert set(SCHEMA["properties"]["compatibility"]["enum"]) == set(COMPAT_LABEL)
