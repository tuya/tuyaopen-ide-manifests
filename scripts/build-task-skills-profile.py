#!/usr/bin/env python3
"""Build an isolated task catalogue; never replace the legacy default source."""
import argparse
import json
from pathlib import Path
import re
import shutil

REPO = Path(__file__).resolve().parent.parent
RETIRED = {'tuyaopen-start', 'tuyaopen-embedded', 'tuyaopen-skill-maker', 'iot-product-workflow', 'miniapp-development-workflow', 'tuyaopen-workflow-embedded-dev'}
SDK = {'tuyaopen-embedded-' + x for x in (
    'env-setup', 'project', 'build', 'flash', 'cli-debug', 'hardware', 'device-auth')}
CORE = {'tuyaopen-core-project', 'tuyaopen-core-development'}
RELEASE = 'tuyaopen-miniapp-release'
REMOTE_ACTIONS = {'miniapp.upload', 'miniapp.review.submit', 'miniapp.release.publish',
                  'miniapp.binding.candidates.list', 'miniapp.binding.bind'}
TUYAOS = {'tuyaos-build', 'tuyaos-hardware-vibe-coding'}
DEFAULTS = SDK | CORE | TUYAOS | {'tuyaopen-cloud'}
# A CLI group describes coverage. It does not select an operation.
PORTS = ('Enumerate ports without choosing a target', 'firmware list-ports')
SHORTCUTS = {
    'tuyaopen-embedded-project': [
        ('Inspect the current project', 'project info'),
        ('Inspect CLI settings', 'config list'),
        ('List demos', 'demos list'),
        ('Check local catalogue versions', 'manifests status'),
    ],
    'tuyaopen-embedded-env-setup': [
        ('Inspect installed platforms', 'sdk platform'),
        ('Check local catalogue versions', 'manifests status'),
        ('Diagnose the environment', 'diag doctor'),
    ],
    'tuyaopen-embedded-hardware': [
        ('Check confirmed peripherals', 'hardware list-used'),
        ('List board definitions', 'boards list'),
    ],
    'tuyaopen-embedded-build': [
        ('Compile firmware', 'firmware build'),
        ('Remove build artifacts when requested', 'firmware clean'),
    ],
    'tuyaopen-embedded-flash': [
        PORTS,
        ('Write the verified image after confirmation', 'firmware flash --port <flash-port>'),
    ],
    'tuyaopen-embedded-cli-debug': [
        PORTS,
        ('Read logs without resetting', 'firmware monitor --port <log-port> --baud <log-baud> --duration <seconds>'),
        ('Inspect console commands', 'firmware cli --port <console-port> --baud <console-baud> --command help'),
    ],
    'tuyaopen-embedded-device-auth': [
        PORTS,
        ('Inspect local licenses privately', 'license list'),
        ('Check the device', 'firmware auth-status --port <auth-port>'),
        ('Write credentials only after confirmation', 'firmware authorize --port <auth-port>'),
    ],
}


def body(text):
    if text.startswith('---\n'):
        return text.split('\n---', 1)[1].lstrip('\n')
    return text



def task_metadata(original, roles, release=False):
    item = json.loads(json.dumps(original))
    sid = RELEASE if release else item['id']
    item['sdks'] = item.get('sdks', ['tuyaopen'])
    item['defaultEnabled'] = sid in DEFAULTS
    item['summary'] = item['whenToUse'] = roles[sid]
    item.pop('requires', None)
    item.pop('related', None)
    item['aliases'] = [x for x in item.get('aliases', []) if x not in RETIRED]
    major, minor, _ = map(int, item['version'].split('.'))
    item['version'] = f'{major}.{minor+2}.0'
    if sid in {'tuyaopen-cloud', 'tuyaopen-miniapp', RELEASE}:
        item['requiresCapabilities'] = [
            c for c in item['requiresCapabilities'] if (c['id'] in REMOTE_ACTIONS) == release
        ]
    if sid == 'tuyaopen-embedded-flash':
        item.update(tags=['flash', 'firmware', 'serial', 'tyutool', 'reset'],
                    triggers=['烧录', '读回固件', 'flash'],
                    name={'en':'Firmware flashing and readback', 'zh-CN':'固件烧录与读回'})
    if sid == 'tuyaopen-embedded-build':
        item.update(tags=['build', 'Kconfig', 'tos.py'], triggers=['编译', '构建配置', 'Kconfig', 'build'])
    if sid in TUYAOS:
        item['name'] = ({'en':'TuyaOS build', 'zh-CN':'TuyaOS 编译与清理'} if sid == 'tuyaos-build'
                        else {'en':'TuyaOS peripherals', 'zh-CN':'TuyaOS 外设接入'})
    if sid == 'tuyaopen-miniapp':
        item.update(name={'en':'Panel development', 'zh-CN':'面板开发'},
                    tags=['miniapp', 'build', 'template', 'schema', 'preview'],
                    triggers=['面板开发', '小程序构建', '预览'])
    if release:
        item.update(id=sid, version='1.0.0', order=99, installPayload='miniapp/'+sid,
                    source={'localPath':'skills/miniapp/'+sid},
                    name={'en':'Panel release and binding', 'zh-CN':'面板发布与绑定'},
                    tags=['miniapp', 'upload', 'review', 'release', 'binding'],
                    triggers=['上传面板', '提审', '发布面板', '绑定面板'])
    if sid in {'tuyaopen-miniapp', RELEASE}:
        item['cli']['reason'] = 'Use the authenticated IDE Broker for the declared actions.'
    if release:
        item.pop('releaseNotes', None)
    else:
        item.setdefault('releaseNotes', []).append({
            'version': item['version'], 'changes': {
                'en': ['The agent can now select this task directly. ' + roles[sid]['en']],
                'zh-CN': ['支持按任务独立调用。' + roles[sid]['zh-CN']],
            },
        })
    return item


def explicit_console_port(text):
    """Keep the legacy transport implementation, never auto-select a write target."""
    text = text[:text.index('def pick_port(')] + text[text.index('# Prompt patterns'):]
    start = text.index('    port = args.port or pick_port')
    end = text.index('    if args.verbose:', start)
    text = text[:start] + """    port, baud = args.port, args.baud
    if not port or not baud or baud < 0:
        flag = '-p' if not port else '-b'
        _output({'ok': False, 'error': f'Specify the confirmed console port (-p) and baud (-b). Missing or invalid {flag}.'}, args.as_json)
        return 1

""" + text[end:]
    text = text[:text.index('# TuyaOpen tal_cli hardcodes')] + text[text.index('# T5AI: WCH'):]
    start = text.index("    parser.add_argument('-b',")
    end = text.index("    parser.add_argument('--timeout'", start)
    text = text[:start] + """    parser.add_argument('-b', '--baud', type=int,
                        help='Verified console baud (required except for list-ports)')
""" + text[end:]
    # Both help and send used to suggest a config change or a different ACM port
    # on silence. Silence establishes neither the cause nor a safe target.
    text, count = re.subn(r"                    'hint': \(.*?\n                    \)",
                          "                    'hint': 'Check the board, console, baud, boot, port ownership and registered commands.'",
                          text, flags=re.S)
    if count != 2:
        raise ValueError('Review console diagnostics before packaging')
    text = text[:text.index('The TuyaOpen firmware exposes')] + """Use list-ports for discovery. Supply -p and the verified device CLI baud for commands.
Inspect the actual firmware registration for command availability. No implicit flash.
""" + text[text.index('"""\n\nfrom __future__'):]
    return text.replace('auto-detected if omitted', 'required except for list-ports')


def rewrite_references(target, sid):
    smart_paths = {}
    if sid == 'tuyaopen-miniapp-smart-ui':
        smart_paths = json.loads((REPO/'task-skills/smart-ui-paths.json').read_text())
        for destination in smart_paths.values():
            if not (target/destination).is_file():
                raise ValueError('Missing Smart UI document: '+destination)
    for f in target.rglob('*'):
        if not f.is_file() or f.suffix not in {'.md', '.py', '.mjs', '.js', '.json'}:
            continue
        text = f.read_text()
        if sid == 'tuyaopen-miniapp':
            text = text.replace('miniapp-development-workflow', sid)
        if f.name == 'cli_debug.py' and sid == 'tuyaopen-embedded-cli-debug':
            text = explicit_console_port(text)
        if f.name == 'build_run.py':
            text = text.replace('`tuyaopen-start` § 1', 'the CLI discovery order')
        if f.suffix == '.md':
            if sid == 'tuyaopen-miniapp':
                text = re.sub(r'^- (?:上传前 →|品类专属（|UI 组件细节 →|Ray API 细节 →).*?\n', '', text, flags=re.M)
            if f.name == 'manage-dp.md':
                text = text.split('## Next:')[0] + (
                    '## Next: verify the requested schema\n\nAfter a confirmed DP change, use `cloud.dp.sync`. '
                    'Report the product and verified revision. Only generate code or a panel when explicitly requested.\n')
            if f.name == 'PROVISIONING.md':
                begin = text.index('### Which Serial Port')
                end = text.index('### CLI Auth Commands')
                text = text[:begin] + 'Use the confirmed console role, baud and device identity from this firmware and board. Stop if uncertain. Never flash as a prerequisite.\n\n' + text[end:]
                text = text[:text.index('### Authorization Fails?')] + text[text.index('## Network Provisioning'):]
            if f.name == 'AUTHORIZATION_DETAILS.md':
                text = text[:text.index('### Serial port discovery')] + text[text.index('## IDE Ledger'):]
                text = re.sub(r'^> (?:\*\*This section is the catalogue|Panel developers get).*?\n\n', '', text, flags=re.M|re.S)
            if sid.startswith('tuyaos-'):
                text = re.sub(r'^.*(?:`iot-product-workflow`|`tuyaopen-build`).*\n', '', text, flags=re.M)
            text = text.replace('（`tuyaopen-skill-maker` § 7）', '')
            text = text.replace('.agents/skills/'+sid+'/', './')
            text = re.sub(r'back to skill\s+`tuyaopen-workflow-embedded-dev`, Step 5 onward\.',
                          'check the confirmed configuration and build only if requested.', text)
            text = text.replace('`tuyaopen-workflow-embedded-dev` Step 5', '当前工程已确认的构建步骤')
            text = text.replace(' (see skill `tuyaopen-workflow-embedded-dev`)', '')
            text = text.replace(' — see skill `tuyaopen-workflow-embedded-dev`', '')
            if sid.startswith('tuyaos-'):
                text = re.sub(r'If the demo app is not in the current tree,.*?schematic\*\*\.',
                              'When demos are absent, verify each API in the active SDK headers. Stop if the API, pin or instance cannot be confirmed.', text, flags=re.S)
                text = text.replace('sub-skill', 'reference').replace('Sub-skill', 'Reference')
                if f.name == 'SKILL.md':
                    text = text.split('## Related skills')[0].rstrip() + '\n'
                text = text.replace('`tuyaopen-flash`','the IDE TuyaOS Flash/Monitor surface')
                text = text.replace('/SKILL.md','/reference.md')
                if 'peripheral-drivers' in f.parts:
                    text = text.replace('`SKILL.md`', '`reference.md`')
                text = text.replace('`tuyaos-build` skill commands', 'the active app build script')
                text = text.replace('`tuyaos-build`', 'the active TuyaOS app build script')
            for old, new in smart_paths.items():
                text = text.replace(old, new)
        f.write_text(text)


def split_chart_examples(content, target):
    start = content.index('### 模式 1')
    end = content.index('### 核心类型速查', start)
    links = []
    for part in re.split(r'(?=^### 模式 [0-9]+)', content[start:end], flags=re.M):
        if not part.strip():
            continue
        title = part.splitlines()[0].removeprefix('### ')
        name = 'chart-'+str(len(links)+1)+'.md'
        (target/name).write_text(part)
        links.append(f'- [{title}]({name})')
    return content[:start]+'按需查看所选模式的示例。\n\n'+'\n'.join(links)+'\n\n'+content[end:]


def build(output):
    output = Path(output).resolve()
    if output == REPO or REPO.is_relative_to(output):
        raise ValueError('Output cannot replace the repository or an ancestor')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output must be absent or empty; never overwrite an existing catalogue')
    source = json.loads((REPO/'skills/index.json').read_text())
    roles = json.loads((REPO/'task-skills/roles.json').read_text())
    items = []
    output.mkdir(parents=True, exist_ok=True)
    migration = []
    originals = {x['id']: x for x in source['items']}
    for sid in [s for s in originals if s not in RETIRED] + [RELEASE]:
        original = originals['tuyaopen-miniapp' if sid == RELEASE else sid]
        item = task_metadata(original, roles, sid == RELEASE)
        target = output/item['source']['localPath']
        if sid == RELEASE:
            target.mkdir(parents=True, exist_ok=True)
        else:
            shutil.copytree(REPO/item['source']['localPath'], target,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        if sid == 'tuyaopen-cloud':
            item['commands'] = originals['iot-product-workflow']['commands']
        if sid == 'tuyaopen-miniapp':
            old = REPO/'skills/miniapp/miniapp-development-workflow'
            for f in sorted(old.rglob('*')):
                if not f.is_file() or f.name in {'SKILL.md', 'END_TO_END_RELEASE_FLOW.md'} or '__pycache__' in f.parts or f.suffix == '.pyc':
                    continue
                dest = (output/'skills/miniapp'/RELEASE if f.name == 'upload-checklist.md' else target)/f.relative_to(old)
                if dest.exists() and dest.read_bytes() != f.read_bytes():
                    raise ValueError('Conflicting MiniApp resources: '+str(f))
                dest.parent.mkdir(parents=True, exist_ok=True)
                # The release overlay supplies the schema-checked replacement.
                if f.name != 'upload-checklist.md':
                    shutil.copy2(f, dest)
                migration.append({'from':f.relative_to(REPO).as_posix(), 'to':dest.relative_to(output).as_posix()})
        if sid == 'tuyaopen-embedded-project':
            for name in ['CONFIG_CLI.md', 'TOS_COMMANDS.md']:
                (target/'references'/name).unlink()
        if sid == 'tuyaopen-embedded-build':
            for name in ['CONFIG_CLI.md','TOS_COMMANDS.md']:
                shutil.copy2(REPO/'skills/embedded/tuyaopen-embedded-project/references'/name, target/'references'/name)
        old_workflow = 'skills/embedded/tuyaopen-workflow-embedded-dev/'
        moves = {
            'tuyaopen-embedded-env-setup': ['skills/core/tuyaopen-start/scripts/resolve_cli.py',
                                             'skills/core/tuyaopen-start/references/STANDALONE_WORKFLOW.md'],
            'tuyaopen-embedded-build': [old_workflow+'scripts/build_run.py'],
            'tuyaopen-embedded-cli-debug': [old_workflow+'references/'+n for n in ['CLOUD_DP.md', 'ERROR_CODES.md']],
        }
        for src in moves.get(sid, []):
            dest = target/Path(*Path(src).parts[3:])
            dest.parent.mkdir(exist_ok=True)
            shutil.copy2(REPO/src,dest)
            migration.append({'from':src, 'to':dest.relative_to(output).as_posix()})
        if sid == 'tuyaos-hardware-vibe-coding':
            for f in target.glob('peripheral-drivers/**/SKILL.md'):
                f.rename(f.with_name('reference.md'))
        resource_overlays = REPO/'task-skills/resources'/sid
        if resource_overlays.exists():
            shutil.copytree(resource_overlays, target, dirs_exist_ok=True)
        rewrite_references(target, sid)
        overlay = REPO/'task-skills'/f'{sid}.md'
        content = overlay.read_text() if overlay.exists() else body((target/'SKILL.md').read_text())
        if not overlay.exists():
            # Remove the obsolete main-file CLI/router preamble; keep unique API/PRD knowledge.
            content = re.sub(r'## No `tuyaopen-cli` CLI coverage.*?(?=\n## |\Z)','',content,flags=re.S)
        if sid == 'tuyaopen-miniapp-charts-library':
            content = split_chart_examples(content, target)
        groups = item.get('cli',{}).get('groups','none')
        if groups == 'none':
            shortcut = '## No `tuyaopen-cli` CLI coverage\n\nUse the task\'s declared tools or local resources; this payload has no direct project CLI command.\n\n'
        else:
            shortcut = '## Shortcuts\n\n| Intent | Command |\n|---|---|\n'
            shortcut += ''.join(f'| {intent} | `tuyaopen-cli {command}` |\n' for intent, command in SHORTCUTS[sid])
            shortcut += '\nQuery the installed command schema before execution. Choose only the requested action. Replace placeholders with verified values and respect confirmations. Stop on missing or conflicting evidence.\n\n'
        description = (item.get('whenToUse',{}).get('en','')+' '+item.get('whenToUse',{}).get('zh-CN','')).replace("'","''").replace('\n',' ')
        compat = "compatibility: Compatible IDE Agent Host or project tooling; inspect the active SDK and resolved payload.\n" if "tuyaopen" in item.get("sdks", ["tuyaopen"]) else "compatibility:\n- TuyaOS IDE Agent Host; inspect the active SDK and resolved payload.\n"
        if sid in CORE:
            compat = 'compatibility: Core projects using their own host SDK and build tools.\n'
        header = f"---\nname: {sid}\ndescription: '{description}'\nlicense: Apache-2.0\n{compat}metadata:\n  version: {item['version']}\n  owner: {item.get('owner','embedded-team')}\n  deprecated: false\n---\n\n"
        if content.startswith('# '):
            title,_,rest = content.partition('\n')
            content = title+'\n\n'+shortcut+rest.lstrip()
        else: content=shortcut+content
        (target/'SKILL.md').write_text(header+content)
        items.append(item)
    if {x['id'] for x in items} != set(roles):
        raise ValueError('Task definitions must match generated skill IDs')
    items.sort(key=lambda item: item['order'])
    source['items']=items
    source['profile']='tasks-v3'
    # Pin the profile revision so repeat builds produce identical catalogue metadata.
    source['publishedAt'] = '2026-12-31T07:45:00Z'
    source['consumerRequirements']=['effective-skill-resolution','safe-retirement','host-skill-discovery']
    (output/'skills/index.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
    registry=json.loads((REPO/'registry.json').read_text())
    major, minor, _ = map(int, registry['manifests']['skills']['version'].split('.'))
    registry['manifests']['skills']['version'] = f'{major}.{minor+2}.2'
    for name in ('boards-and-chips', 'demos', 'platforms', 'miniapp-templates'):
        if (REPO/name).is_dir():
            shutil.copytree(REPO/name, output/name)
    (output/'registry.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n')
    shutil.copy2(REPO/'task-skills/BOOTSTRAP.md',output/'skills/README.md')
    (output/'docs').mkdir(exist_ok=True)
    shutil.copy2(REPO/'docs/skill-authoring.md', output/'docs/skill-authoring.md')
    dispositions = json.loads((REPO/'task-skills/retired-files.json').read_text())
    for move in migration:
        if not (output/move['to']).is_file():
            raise ValueError('Missing migration destination: '+move['from'])
    migrated = {x['from'] for x in migration}
    seen = set()
    for sid in sorted(RETIRED):
        entry = next(x for x in json.loads((REPO/'skills/index.json').read_text())['items'] if x['id']==sid)
        for f in sorted((REPO/entry['source']['localPath']).rglob('*')):
            if not f.is_file() or '__pycache__' in f.parts or f.suffix == '.pyc':
                continue
            relative = f.relative_to(REPO).as_posix()
            seen.add(relative)
            if relative in migrated:
                continue
            decision = dispositions.get(relative)
            if not decision or not decision.get('reason') or not decision.get('targets'):
                raise ValueError('Missing explicit retired-file disposition: '+relative)
            if any(not (output/target).is_file() for target in decision['targets']):
                raise ValueError('Missing migration destination: '+relative)
            migration.append({'from':relative, **decision})
    if set(dispositions) - seen:
        raise ValueError('Stale retired-file dispositions: '+str(set(dispositions)-seen))
    (output/'payload-migrations.json').write_text(json.dumps(migration,ensure_ascii=False,indent=2)+'\n')
    return source


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    result=build(a.output)
    print(json.dumps({'output':str(Path(a.output).resolve()),'items':len(result['items']),
                      'defaults':[x['id'] for x in result['items'] if x['defaultEnabled']]},ensure_ascii=False))
