"""Measure the actual Qt tab masks against both fixed analyzer configurations."""
import json
import os
from pathlib import Path
import re
import probes
import run as bench


def schedule(player, masks):
    script = bench.score_script(player, definitions=5)
    commands = []
    for i, mask in enumerate(masks):
        when = i * bench.SECONDS / len(masks)
        commands.append(f"""
    if(spectra.size != {len(mask)}) {{ "ERROR: probe count".postln; 1.exit }};
    server.makeBundle(false, {{ setSpectra.({mask}) }}).do {{ |msg| score.add([{when}, msg]) }};
""")
    key = "messages.do { |msg| score.add([0.0, msg]) };"
    return script.replace(key, key + "".join(commands))


def main():
    root = bench.ROOT = Path("Mix").resolve()
    bench.OUT = root/"benchmark"
    bench.OUT.mkdir()
    bench.WORK = Path("tab-work").resolve()
    bench.WORK.mkdir()
    player = (root/"supercollider/portable/player.scd").read_text(encoding="utf-8")
    build = json.loads((root/"build.json").read_bytes())
    header = (root/"sources/GraphData.h").read_text(encoding="utf-8")
    inputs, outputs = [int(re.search(key+r"Count = (\d+);", header)[1]) for key in ("input", "output")]
    bench.command([root/build["executable"], "--test", "--test-tabs"], root)
    tabs = json.loads((root/"tabs.json").read_bytes())
    print(tabs, flush=True)
    masks = []
    for tab in tabs:
        mask = tab["mask"]
        if mask not in masks:
            masks.append(mask)
        tab["case"] = f"tab{masks.index(mask)}"
    if not any(map(any, masks)) or all(map(any, masks)):
        raise ValueError("Il faut un onglet avec spectre et un sans spectre.")
    original = bench.score_script(Path("original.scd").read_text(encoding="utf-8"))
    scripts = {"original": original, "display": probes.scenario(original, root, "display"),
               "all": schedule(player, [[1]*len(masks[0])])}
    for i, mask in enumerate(masks):
        scripts[f"tab{i}"] = schedule(player, [mask])
    active = next(mask for mask in masks if any(mask))
    scripts["resume"] = schedule(player, [active, [0]*len(active), active])
    bench.signal(inputs)
    report = dict(build=build, tabs=tabs, rate=bench.RATE, block=bench.BLOCK, trials=bench.TRIALS,
                  duration=bench.SECONDS, input_sha256=bench.sha(bench.WORK/"input.pcm"),
                  builder=os.environ["GITHUB_SHA"], inputs=inputs, outputs=outputs,
                  cpu=bench.command(["powershell", "-NoProfile", "-Command",
                                     "(Get-CimInstance Win32_Processor)[0].Name"], bench.WORK).strip())
    configs = {key: bench.prepare(inputs, outputs, key, script) for key, script in scripts.items()}
    split = player[player.index("  {\n    var width = 2, rate"):player.index('  PathName(folder +/+ "defs")')]
    report["meter_test"] = bench.verify_meters(inputs, split)
    print(report["meter_test"], flush=True)
    results = report["results"] = bench.measure(report, configs, inputs, outputs)
    if not report["same_audio"]:
        raise ValueError("Sorties audio différentes")
    (bench.OUT/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["## Essai des onglets · SuperCollider hors ligne", "",
             "Sorties audio identiques. Médiane du temps de rendu / durée audio.", ""]
    for key, result in results.items():
        labels = ", ".join(t["tab"] for t in tabs if t["case"] == key)
        lines.append(f"- {labels or key} · {result['median_percent']:.2f} %")
    text = "\n".join(lines)+"\n"
    (bench.OUT/"summary.md").write_text(text, encoding="utf-8")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(text)
    provenance = root/"provenance.json"
    provenance.write_text(json.dumps(dict(json.loads(provenance.read_bytes()), adaptiveSpectra=True), indent=2))


if __name__ == "__main__":
    main()
