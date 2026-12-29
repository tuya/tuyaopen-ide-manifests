"""Exercise the v1 membership rule against the shipped catalogue and task profile."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("validator", ROOT / "scripts/validate-skills-index.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
ITEMS = json.loads((ROOT / "skills/index.json").read_text())["items"]
CORE = {"tuyaopen-core-project", "tuyaopen-core-development"}
SHARED = {"tuyaopen-cloud", "iot-product-workflow", "tuyaopen-miniapp", "miniapp-development-workflow"}


@pytest.fixture(autouse=True)
def clear_errors():
    validator.errors.clear()
    yield
    validator.errors.clear()


def test_core_project_guide_names_all_optional_actions():
    item = next(i for i in ITEMS if i["id"] == "tuyaopen-core-project")
    guide = (ROOT / item["source"]["localPath"] / "SKILL.md").read_text()
    actions = next(line for line in guide.splitlines() if "actions.json" in line)
    for key in ("build", "run", "flash", "monitor"):
        assert key in actions


def test_core_payloads_and_targets():
    active = {item["id"]: item for item in ITEMS if "tuyaopen-core" in item["sdks"]}
    assert set(active) == CORE | SHARED
    for sid in CORE:
        item = active[sid]
        assert item["sdks"] == ["tuyaopen-core"]
        assert item["group"] == item["surface"] == "embedded"
        assert item["installPayload"] == f"embedded/{sid}"
        assert item["source"]["localPath"] == f"skills/embedded/{sid}"
        assert item["cli"]["groups"] == "none"
    for sid in SHARED:
        assert set(active[sid]["sdks"]) == {"tuyaopen", "tuyaos", "tuyaopen-core"}


@pytest.mark.parametrize("sdk,defaults", [
    ("tuyaopen", {"tuyaopen-start", "tuyaopen-workflow-embedded-dev"}),
    ("tuyaos", {"tuyaos-build", "tuyaos-hardware-vibe-coding"}),
    ("tuyaopen-core", CORE),
])
def test_catalogue_and_install_defaults(sdk, defaults):
    visible = {i["id"]: i for i in ITEMS if sdk in i["sdks"]}
    assert {sid for sid, item in visible.items() if item["defaultEnabled"]} == (
        defaults | (SHARED - {"tuyaopen-miniapp"}))
    if sdk != "tuyaopen-core":
        assert CORE.isdisjoint(visible)
        assert SHARED <= visible.keys()


@pytest.mark.parametrize("bad", [None, [], ["core"], ["tuyaopen-core"] * 2, [{}], "tuyaopen-core"])
def test_invalid_sdks(bad):
    validator.check_item(dict(ITEMS[0], sdks=bad), 0, set())
    assert any("sdks" in e for e in validator.errors)


@pytest.mark.parametrize("source,target,valid", [
    (["tuyaopen-core"], ["tuyaopen", "tuyaopen-core"], True),
    (["tuyaopen-core"], ["tuyaos"], False),
    (["tuyaopen", "tuyaopen-core"], ["tuyaopen"], False),
])
def test_requires_available_to_every_consumer(source, target, valid):
    items = [{"id": "a", "sdks": source, "requires": ["b"]}, {"id": "b", "sdks": target}]
    validator.check_requires(items, {"a", "b"})
    assert (not validator.errors) == valid


def test_core_does_not_depend_on_sdk_cli():
    item = {"id": "example", "sdks": ["tuyaopen-core"], "cli": {"groups": ["sdk"]}}
    validator.check_cli_declaration([item])
    assert any("cli.groups" in e for e in validator.errors)


def test_core_follows_standard_frontmatter_without_pre_manifest_defaults():
    for item in ITEMS:
        if item["id"] not in CORE:
            continue
        assert validator.uses_standard_frontmatter(item)
        path = ROOT / item["source"]["localPath"] / "SKILL.md"
        frontmatter = path.read_text().split("---", 2)[1]
        assert "default_enabled" not in frontmatter
