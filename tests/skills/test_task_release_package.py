import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / 'scripts/prepare-task-skills-release.py'
SUPPORT = json.loads((REPO / 'release-metadata.json').read_text(encoding='utf-8'))['ideSupport']


def test_task_release_isolated_from_default_and_version_gated(tmp_path):
    target = tmp_path / 'release'
    before = (REPO / 'skills/index.json').read_bytes()
    subprocess.run([sys.executable, str(SCRIPT), '--output', str(target), '--version', '1.2.3',
                    '--min-ide-version', SUPPORT['minVersion'], '--max-ide-version', SUPPORT['maxVersionExclusive']], check=True)
    meta = json.loads((target / 'release.json').read_text())
    archive = (target / 'manifests.tar.gz').read_bytes()
    assert meta['ideSupport'] == SUPPORT
    assert meta['package']['sha256'] == hashlib.sha256(archive).hexdigest()
    assert meta['package']['size'] == len(archive)
    with tarfile.open(target / 'manifests.tar.gz') as tar:
        index = json.load(tar.extractfile('skills/index.json'))
        registry = json.load(tar.extractfile('registry.json'))
        assert index['profile'] == 'tasks-v3'
        assert len(index['items']) == 21
        assert 'tuyaopen-start' not in {item['id'] for item in index['items']}
        assert meta['domains']['skills']['version'] == registry['manifests']['skills']['version']
        assert 'boards-and-chips/index.json' in tar.getnames()
        assert 'demos/index.json' in tar.getnames()
    assert (REPO / 'skills/index.json').read_bytes() == before


def test_requires_explicit_compatibility_range_and_new_destination(tmp_path):
    target = tmp_path / 'existing'
    target.mkdir()
    sentinel = target / 'sentinel'
    sentinel.write_text('keep')
    result = subprocess.run([sys.executable, str(SCRIPT), '--output', str(target), '--version', '1.2.3',
                             '--min-ide-version', SUPPORT['minVersion'], '--max-ide-version', SUPPORT['maxVersionExclusive']])
    assert result.returncode != 0
    assert sentinel.read_text() == 'keep'
    result = subprocess.run([sys.executable, str(SCRIPT), '--output', str(tmp_path / 'invalid'), '--version', '1.2.3',
                             '--min-ide-version', SUPPORT['minVersion'], '--max-ide-version', '1.0.0'])
    assert result.returncode != 0


@pytest.mark.parametrize('minimum', ['1.0.1', '1.3.2', '1.3.3', '1.3.99'])
def test_rejects_minimum_that_admits_the_legacy_ide(tmp_path, minimum):
    target = tmp_path / 'release'
    result = subprocess.run([sys.executable, str(SCRIPT), '--output', str(target), '--version', '1.2.3',
                             '--min-ide-version', minimum, '--max-ide-version', '9.9.9'],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert 'release-metadata.json' in result.stderr
    assert not target.exists()
