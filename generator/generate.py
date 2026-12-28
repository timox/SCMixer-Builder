"""Compile one checked SCMixer host model using the shared Faust toolchain."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def folder(name):
    if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{0,59}', name) or name.endswith(' ')
            or re.fullmatch(r'con|prn|aux|nul|com[1-9]|lpt[1-9]', name, re.I)):
        raise ValueError("Nom de modèle invalide")
    path = ROOT / 'vst' / name / 'model.json'
    if path.resolve() != path:
        raise ValueError("Lien symbolique interdit")
    return path


def uid(key):
    digest = hashlib.sha256(('timox/SCMixer/vst/' + key).encode()).hexdigest()
    return ','.join('0x' + digest[i:i+8] for i in range(0, 32, 8))


def host_parameters(graph, layout, tables):
    """Keep legacy DSP keys. Each editable insert gets its own executor switch."""
    keys = [tables['keys'][c['value']] for c in tables['controls']]
    identities = keys.copy()
    stages = []
    constants = set(layout.get('interface', {}).get('constants', []))
    slots = {tables['keys'][row['bypass']]: row['bypass']
             for row in tables['ops'] if row['bypass'] >= 0}
    for lane in graph['lanes']:
        for index, op in enumerate(lane['ops']):
            if not op.get('inserted') or op['family'] + '.active' in constants:
                continue
            key = f"{lane['id']}:{index}:@bypass"
            if key not in slots or key in keys or not op.get('id'):
                raise ValueError(f'Contournement sans liaison unique : {key}')
            stages.append((slots[key], index + 1))
            keys.append(key)
            # The slot belongs to this build, but automation follows the stable step.
            identities.append(f"step:{op['id']}:@bypass")
    ids = []
    for identity in identities:
        tag = int(hashlib.sha256(identity.encode()).hexdigest()[:8], 16) & 0x7fffffff
        if not tag or tag in ids:
            raise ValueError(f'Collision ParamID {identity}')
        ids.append(tag)
    return keys, ids, stages


def main():
    parser = argparse.ArgumentParser()
    for arg in ('scmixer', 'tools', 'fc', 'out'):
        parser.add_argument('--' + arg, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument('name')
    args = parser.parse_args()
    model = folder(args.name)
    subprocess.run(['node', HERE / 'check.mjs', model, args.name], cwd=args.scmixer, check=True)
    data = json.loads(model.read_bytes())
    graph = data['graph']
    tools = json.loads(args.tools.read_bytes())
    portable = args.scmixer / 'experiments/qt-faust/portable'
    sys.path.insert(0, str(portable))
    from portable_defs import generate_dsps
    from graph_data import write_graph_data
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    controls = generate_dsps(graph['defs'], out / 'work', out, tools['sclang'], tools['faust'],
                             tools['lib'], args.fc, vectorize=False)
    from profile_data import probe_points
    points = probe_points(graph, data['layout'])
    tables = write_graph_data(graph, controls, out, points)
    (out / 'MeterConfig.h').write_text(
        f'namespace studio {{ inline constexpr int meterPoints = {len(points)}; }}\n')
    studio = {k: data[k] for k in ('graph', 'layout', 'modelName')}
    studio['keys'], ids, stages = host_parameters(graph, data['layout'], tables)
    studio['eq'] = json.loads((args.scmixer / 'engine/src/contract/portable-eq.json').read_bytes())
    (out / 'studio.json').write_text(json.dumps(studio, allow_nan=False), encoding='utf8')
    rows = ','.join(f'{{{slot},{number}}}' for slot, number in stages)
    (out / 'Model.h').write_text(
        f'#define MODEL_NAME "{args.name}"\n'
        f'static DECLARE_UID(ProcessorUid,{uid(args.name + "/processor")});\n'
        f'static DECLARE_UID(ControllerUid,{uid(args.name + "/controller")});\n'
        'struct StageSwitch { int value, number; };\n'
        f'inline constexpr std::array<StageSwitch, {len(stages)}> stages = {{{{{rows}}}}};\n'
        'inline constexpr unsigned tags[] = {' + ','.join(map(str, ids or [0])) + '};\n')
    (out / 'config.cmake').write_text(
        f'set(MODEL "{args.name}")\nset(PORTABLE "{portable.as_posix()}")\n'
        f'set(FAUST_INCLUDE "{Path(tools["include"]).as_posix()}")\n', encoding='utf8')


if __name__ == '__main__':
    main()
