import assert from 'node:assert/strict';
import test from 'node:test';

globalThis.localStorage = { getItem: () => null, setItem: () => {} };
const { renderSkillForm } = await import('../frontend/js/skill-editor.js');

test('editing a skill preserves Core scope and shared targets', () => {
  for (const sdks of [undefined, ['tuyaopen-core'], ['tuyaopen', 'tuyaos', 'tuyaopen-core']]) {
    const html = renderSkillForm({ sdks });
    const selected = [...html.matchAll(/class="skill-sdk-cb" value="([^"]+)" checked/g)];
    assert.deepEqual(selected.map(match => match[1]), sdks ?? ['tuyaopen']);
  }
});
