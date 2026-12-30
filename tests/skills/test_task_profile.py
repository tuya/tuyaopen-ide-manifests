"""Breaking catalogue migration stays opt-in, preserves payloads and validates."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('task_profile', REPO/'scripts/build-task-skills-profile.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


def test_profile_preserves_legacy_and_unique_resources(tmp_path):
    original = (REPO/'skills/index.json').read_bytes()
    out = tmp_path/'profile'
    index = profile.build(out)
    assert (REPO/'skills/index.json').read_bytes() == original
    ids = {i['id'] for i in index['items']}
    assert len(ids) == 21 and not ids & profile.RETIRED
    assert index['profile'] == 'tasks-v3'
    assert 'tuyaopen-workflow-embedded-dev' not in ids
    assert not any(i.get('requires') for i in index['items'])
    for sdk, count in [('tuyaopen', 17), ('tuyaos', 10), ('tuyaopen-core', 5)]:
        assert sum(sdk in i['sdks'] for i in index['items']) == count
    old = REPO/'skills/miniapp/miniapp-development-workflow'
    for name in ['scripts/fetch_doc.py','scripts/search_help.py']:
        assert (out/'skills/miniapp/tuyaopen-miniapp'/name).read_text() == (old/name).read_text().replace('miniapp-development-workflow', 'tuyaopen-miniapp')
    validator = (out/'skills/miniapp/tuyaopen-miniapp/scripts/validate.mjs').read_text()
    assert 'Unpacked dist/ size' in validator and 'target upload requirements NOT VERIFIED' in validator
    migrations = json.loads((out/'payload-migrations.json').read_text())
    mapped = {x['from'] for x in migrations}
    assert (out/'skills/embedded/tuyaopen-embedded-env-setup/references/STANDALONE_WORKFLOW.md').is_file()
    legacy = json.loads(original)
    for item in legacy['items']:
        if item['id'] in profile.RETIRED:
            assert all(f.relative_to(REPO).as_posix() in mapped for f in (REPO/item['source']['localPath']).rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.suffix != '.pyc')
    assert len(list((out/'skills').rglob('SKILL.md'))) == 21
    assert not list(out.rglob('*.pyc'))
    driver_index = (out/'skills/embedded/tuyaos-hardware-vibe-coding/peripheral-drivers/reference.md').read_text()
    assert 'matching `reference.md`' in driver_index
    assert 'matching `SKILL.md`' not in driver_index
    checklist = (out/'skills/miniapp/tuyaopen-miniapp-release/references/upload-checklist.md').read_text()
    assert all(x in checklist for x in ['packagePath', 'biz', 'sign', 'random'])
    assert 'only package value' not in checklist
    debug = (out/'skills/embedded/tuyaopen-embedded-cli-debug/references/CLI_DEBUG.md').read_text()
    assert 'clean -f && tos.py build && tos.py flash' not in debug
    result = subprocess.run([sys.executable, str(REPO/'scripts/validate-skills-index.py'), str(out/'skills/index.json')], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    with pytest.raises(ValueError, match='never overwrite'):
        profile.build(out)


def test_project_defaults_include_cloud_and_exclude_panels(tmp_path):
    items = profile.build(tmp_path/'tasks')['items']
    expected = {
        'tuyaopen': {'tuyaopen-embedded-' + name for name in (
            'env-setup', 'project', 'build', 'flash', 'cli-debug', 'hardware', 'device-auth')},
        'tuyaos': {'tuyaos-build', 'tuyaos-hardware-vibe-coding'},
        'tuyaopen-core': {'tuyaopen-core-project', 'tuyaopen-core-development'},
    }
    for target, local in expected.items():
        installed = {i['id'] for i in items if i['defaultEnabled'] and target in i['sdks']}
        assert installed == local | {'tuyaopen-cloud'}, target
    assert not any(i['defaultEnabled'] for i in items if i['surface'] == 'miniapp')


def test_refuses_repository_and_ancestors():
    for output in [REPO, REPO.parent]:
        with pytest.raises(ValueError, match='cannot replace'):
            profile.build(output)


def test_new_unmapped_retired_resource_fails(tmp_path, monkeypatch):
    import shutil
    source = tmp_path/'source'
    shutil.copytree(REPO/'skills', source/'skills', ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copytree(REPO/'task-skills', source/'task-skills')
    shutil.copytree(REPO/'docs', source/'docs')
    shutil.copy2(REPO/'registry.json', source/'registry.json')
    (source/'skills/core/tuyaopen-start/new-reference.md').write_text('Unique new knowledge')
    monkeypatch.setattr(profile, 'REPO', source)
    with pytest.raises(ValueError, match='Missing explicit retired-file disposition'):
        profile.build(tmp_path/'out')


def test_each_step_is_self_contained_and_release_is_separate(tmp_path):
    out = tmp_path / 'tasks'
    items = {i['id']: i for i in profile.build(out)['items']}
    def capabilities(sid):
        return {c['id'] for c in items[sid]['requiresCapabilities']}
    release = {'miniapp.upload', 'miniapp.review.submit', 'miniapp.release.publish',
               'miniapp.binding.candidates.list', 'miniapp.binding.bind'}
    assert capabilities('tuyaopen-miniapp-release') == release
    assert not capabilities('tuyaopen-miniapp') & release
    assert not capabilities('tuyaopen-cloud') & release
    assert 'miniapp.preview.start' in capabilities('tuyaopen-miniapp')
    assert not list(out.rglob('END_TO_END_RELEASE_FLOW.md'))
    assert (out/'skills/embedded/tuyaopen-embedded-build/scripts/build_run.py').is_file()
    assert not (out/'skills/embedded/tuyaopen-embedded-project/references/CONFIG_CLI.md').exists()
    smart = out / items['tuyaopen-miniapp-smart-ui']['source']['localPath']
    assert 'references/categories/ipc/recipes.md' in (smart/'references/categories/ipc/README.md').read_text()


def test_validator_rejects_invalid_task_structure(tmp_path):
    out = tmp_path / 'tasks'
    data = profile.build(out)
    data['items'][0]['requires'] = [data['items'][1]['id']]
    path = out/'skills/index.json'
    path.write_text(json.dumps(data))
    nested = out/data['items'][0]['source']['localPath']/'nested/SKILL.md'
    nested.parent.mkdir()
    nested.write_text('nested')
    result = subprocess.run([sys.executable, str(REPO/'scripts/validate-skills-index.py'), str(path)],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert 'nested SKILL.md' in result.stderr and 'prerequisite' in result.stderr


def test_no_guessed_serial_roles_or_unrequested_writes(tmp_path):
    out = tmp_path / 'tasks'
    profile.build(out)
    embedded = out/'skills/embedded'
    flash = embedded/'tuyaopen-embedded-flash'
    assert 'authorize' not in (flash/'SKILL.md').read_text().lower()
    assert '## `authorize`' not in (flash/'references/TYUTOOL_CLI.md').read_text()
    debug = embedded/'tuyaopen-embedded-cli-debug/scripts/cli_debug.py'
    assert 'args.port or pick_port' not in debug.read_text()
    for f in embedded.rglob('*.md'):
        text = f.read_text()
        assert 'lowest `usbInterface`' not in text, f
        assert 'try the other port' not in text.lower(), f
    os_driver = (embedded/'tuyaos-hardware-vibe-coding/SKILL.md').read_text()
    assert 'sub-skill' not in os_driver and 'still use the same API names' not in os_driver


def test_console_requires_verified_connection_parameters(tmp_path):
    out = tmp_path / 'tasks'
    profile.build(out)
    debug = out/'skills/embedded/tuyaopen-embedded-cli-debug/scripts/cli_debug.py'
    # The stub has neither Serial nor comports. Trying to infer/open a port is a failure.
    runner = """
import runpy, sys, types
for name in ['serial', 'serial.tools', 'serial.tools.list_ports']:
    sys.modules[name] = types.ModuleType(name)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""
    for args, flag in [([], '-p'), (['-p', 'dummy'], '-b')]:
        proc = subprocess.run([sys.executable, '-c', runner, str(debug), '--json', *args, 'help'],
                              text=True, capture_output=True)
        assert proc.returncode == 1 and not proc.stderr, proc.stderr
        result = json.loads(proc.stdout)
        assert result['ok'] is False and flag in result['error']
    for f in [debug, debug.parents[1]/'references/CLI_DEBUG.md']:
        text = f.read_text().lower()
        assert 'try the other acm port' not in text
        assert '&& tos.py flash' not in text
        assert 'hardcoded by tal_cli.c on all platforms' not in text


def test_firmware_shortcuts_have_task_specific_endpoints(tmp_path):
    out = tmp_path/'tasks'
    profile.build(out)
    for task, commands in {
        'build': {'build', 'clean'},
        'cli-debug': {'monitor', 'cli', 'list-ports'},
        'flash': {'flash', 'list-ports'},
        'device-auth': {'auth-status', 'authorize', 'list-ports'},
    }.items():
        body = (out/'skills/embedded'/('tuyaopen-embedded-'+task)/'SKILL.md').read_text()
        shortcuts = body.split('## Shortcuts')[1].split('\n\nQuery')[0]
        actual = {line.split('tuyaopen-cli firmware ')[1].split('`')[0].split()[0]
                  for line in shortcuts.splitlines() if 'tuyaopen-cli firmware ' in line}
        assert actual == commands, task
