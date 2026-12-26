"""Offline Windows measurements on the unmodified extracted portable."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time
import wave
from array import array

import probes

HERE = Path(__file__).resolve().parent
ROOT = Path("portable").resolve()
OUT = Path("results").resolve()
WORK = Path("work").resolve()
RATE, BLOCK, SECONDS, TRIALS = 48000, 64, 10, 5


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def command(args, cwd, env=None):
    task = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=100, text=True, errors="replace")
    if task.returncode or re.search(r"ERROR:|FAILURE IN SERVER|SynthDef .* not found|exception in Graph", task.stdout):
        raise RuntimeError(task.stdout[-3000:] + f" (code {task.returncode})")
    return task.stdout


def signal(channels):
    # Deterministic 1 s period of independent 16-bit samples, identical in both engines.
    data = array("h")
    seed = 42
    for _ in range(RATE * channels):
        seed = (1664525 * seed + 1013904223) & 0xffffffff
        data.append((seed >> 20) - 2048)
    (WORK/"input.pcm").write_bytes(data.tobytes())
    with wave.open(str(WORK/"input.wav"), "wb") as f:
        f.setparams((channels, 2, RATE, 0, "NONE", "NONE"))
        for _ in range(SECONDS + 1):
            f.writeframesraw(data.tobytes())


def score_script(player, definitions=3):
    # Capture the actual player's graph creation messages. Leave the packaged player untouched.
    begin, end = "build = {", "// ---- Sources fichier"
    if begin not in player or end not in player or player.index(begin) >= player.index(end):
        raise ValueError("Version de player.scd incompatible")
    text = player[:player.index(end)]
    if text.count("server.sync;") != 2 or text.count("}).add;") != definitions:
        raise ValueError("Construction du graphe SuperCollider inconnue")
    text = text.replace("server.sync;", "").replace("}).add;", '}).writeDefFile("SC_SYNTHDEF_PATH".getenv);')
    # scsynth preloads all definitions from SC_SYNTHDEF_PATH before time zero.
    text = text[:text.index('  PathName(folder +/+ "defs")')] + text[text.index(r'  plan[\order].do'):]
    return text + r"""
server.newAllocators;
{
    var messages = server.makeBundle(false, { build.value });
    var score = Score.new;
    messages.do { |msg| score.add([0.0, msg]) };
    score.add(["BENCH_SECONDS".getenv.asInteger, ['/c_set', 0, 0]]);
    // Release the nodes before scsynth tears down its NRT world on Windows.
    score.add(["BENCH_SECONDS".getenv.asInteger + 0.001, ['/g_freeAll', 1]]);
    score.add(["BENCH_SECONDS".getenv.asInteger + 0.02, ['/c_set', 0, 0]]);
    score.write("BENCH_SCORE".getenv);
    "BENCH_OK".postln;
    0.exit;
}.value;
)
"""


def prepare(inputs, outputs, mode, script_text=None):
    sc = ROOT/"supercollider"
    plan = sc/"portable"
    defs = WORK/mode/"defs"
    shutil.copytree(plan/"defs", defs, dirs_exist_ok=True)
    script = WORK/mode/"score.scd"
    if script_text is None:
        text = score_script((plan/"player.scd").read_text(encoding="utf-8"))
        script_text = probes.scenario(text, ROOT, mode)
    script.write_text(script_text, encoding="utf-8")
    config = WORK/"sclang.yaml"
    classes = (sc/"SCClassLibrary").as_posix().replace("'", "''")
    config.write_text(f"includePaths:\n    - '{classes}'\nexcludePaths: []\nexcludeDefaultPaths: true\n")
    score = WORK/mode/"score.osc"
    env = dict(os.environ, SCMIXER_PLAN=plan.as_posix(), SC_SYNTHDEF_PATH=defs.as_posix(),
               SCMIXER_INPUTS=",".join(map(str, range(1, inputs+1))),
               SCMIXER_OUTPUTS=",".join(map(str, range(1, outputs+1))),
               SCMIXER_PORT="57110", SCMIXER_UI_PORT="57181", BENCH_SCORE=score.as_posix(), BENCH_SECONDS=str(SECONDS))
    log = command([sc/"sclang.exe", "-D", "-l", config, script], sc, env)
    if "BENCH_OK" not in log:
        raise RuntimeError(log[-2000:])
    return score, env


def supercollider(report, inputs, outputs):
    modes = ["full", "off"]
    if report["build"]["commit"] == probes.SOURCE:
        modes.extend(["lanes", "outputs", "no_true_peak", "levels", "display"])
    configs = {mode: prepare(inputs, outputs, mode) for mode in modes}
    if "display" in modes:
        report["meter_test"] = verify_meters(inputs)
        print("Meter test", report["meter_test"], flush=True)
    results = measure(report, configs, inputs, outputs)
    report["scsynth"] = results.pop("full")
    report["without_meters"] = results.pop("off")
    if results:
        report["probes"] = results
        probes.export_trial(ROOT, WORK/"display", OUT, report)


def measure(report, configs, inputs, outputs):
    sc = ROOT/"supercollider"
    modes = list(configs)
    results = {mode: dict(seconds=[], hashes=[], score_sha256=sha(score))
               for mode, (score, _) in configs.items()}
    for trial in range(TRIALS+1):
        # Alternate order to distribute fluctuations of the runner across scenarios.
        for mode in (modes if trial % 2 else reversed(modes)):
            score, env = configs[mode]
            raw = WORK/"out.raw"
            raw.unlink(missing_ok=True)
            start = time.perf_counter()
            log = command([sc/"scsynth.exe", "-i", str(inputs), "-o", str(outputs), "-z", str(BLOCK),
                           "-Z", "256", "-U", sc/"plugins", "-w", "512", "-m", "262144", "-n", "4096",
                           "-N", score, "input.wav", "out.raw", str(RATE), "RAW", "float"], WORK, env)
            elapsed = time.perf_counter()-start
            if trial:
                results[mode]["seconds"].append(elapsed)
            else:
                (OUT/(mode+".log")).write_text(log)
            print("scsynth", mode, trial, elapsed, flush=True)
            samples = array("f")
            with raw.open("rb") as f:
                samples.fromfile(f, SECONDS*RATE*outputs)
            results[mode]["hashes"].append(hashlib.sha256(samples).hexdigest())
            if not all(map(math.isfinite, samples)) or max(map(abs, samples)) < 1e-7:
                raise ValueError("Rendu SuperCollider muet ou non fini")
    for result in results.values():
        times = result["seconds"]
        result.update(output_hash=result["hashes"][-1], median_percent=statistics.median(times)*100/SECONDS,
                      worst_percent=max(times)*100/SECONDS)
    report["same_audio"] = len({h for case in results.values() for h in case["hashes"]}) == 1
    return results


def verify_meters(inputs, split=None):
    sc = ROOT/"supercollider"
    script = WORK/"verify.scd"
    script.write_text(probes.verify_script(ROOT, split), encoding="utf-8")
    score = WORK/"verify.osc"
    (WORK/"defs").mkdir()
    env = dict(os.environ, SC_SYNTHDEF_PATH=(WORK/"defs").as_posix(), BENCH_SCORE=score.as_posix())
    log = command([sc/"sclang.exe", "-D", "-l", WORK/"sclang.yaml", script], sc, env)
    if "BENCH_OK" not in log:
        raise RuntimeError(log[-2000:])
    command([sc/"scsynth.exe", "-i", str(inputs), "-o", "70", "-z", "64", "-Z", "256",
             "-U", sc/"plugins", "-w", "512", "-m", "262144", "-N", score, "input.wav",
             "verify.raw", "48000", "RAW", "float"], WORK, env)
    samples = array("f")
    with (WORK/"verify.raw").open("rb") as f:
        samples.fromfile(f, 2*48000*70)
    return probes.compare(samples, pause=bool(split))


def native(report):
    src = ROOT/"sources"
    cmd = ["g++", "-std=c++17", "-O3", "-DNOMINMAX", "-D_USE_MATH_DEFINES",
           "-I", src, "-I", src/"portable", HERE/"native.cpp", "-o", WORK/"probe.exe"]
    report["compiler"] = command(["g++", "--version"], WORK).splitlines()[0]
    command(cmd, WORK)
    report["native"] = {}
    for mode in ("x64", "fma", "avx2"):
        task = subprocess.run([WORK/"probe.exe", mode, str(SECONDS), str(TRIALS)], cwd=WORK,
                              env=dict(os.environ, PATH=str(ROOT)+os.pathsep+os.environ["PATH"]),
                              capture_output=True, timeout=300, text=True)
        if task.returncode == 77:
            continue
        if task.returncode:
            raise RuntimeError(f"{mode}: {task.returncode} {task.stderr}")
        (OUT/(mode+".txt")).write_text(task.stdout)
        times = list(map(float, task.stdout.split()))
        if len(times) != TRIALS*SECONDS*RATE//BLOCK or not all(math.isfinite(x) and x >= 0 for x in times):
            raise ValueError("Mesures natives incomplètes")
        size = SECONDS*RATE//BLOCK
        medians = [statistics.median(times[i:i+size]) for i in range(0, len(times), size)]
        times.sort()
        budget = BLOCK*1e6/RATE
        report["native"][mode] = dict(trial_medians=medians, blocks=len(times), median=statistics.median(times), p99=times[math.ceil(.99*len(times))-1],
                                     maximum=max(times), late=sum(t>budget for t in times))
        print(mode, report["native"][mode], flush=True)
    (OUT/"report.json").write_text(json.dumps(report, indent=2))


def summary(report):
    lines = [f"## {report['build']['modelName']} · {report['build']['version']}",
             f"{report['cpu']} · {report['rate']} Hz · {report['inputs']} entrées · {report['outputs']} sorties",
             f"{TRIALS} essais de {SECONDS} s · {BLOCK} échantillons · budget théorique {BLOCK*1000/RATE:.3f} ms",
             "Mesures hors ligne sur machine virtuelle. Aucun pilote audio, contrôleur physique ou affichage."]
    if "scsynth" in report:
        sc = report["scsynth"]
        lines += ["### SuperCollider · moteur du modèle avec contrôleurs",
                  f"Temps de rendu en secondes · {', '.join(format(t, '.3f') for t in sc['seconds'])}",
                  f"Temps médian / durée audio **{sc['median_percent']:.2f} %** · pire essai {sc['worst_percent']:.2f} %",
                  f"Sans les sondes de niveau et de spectre (diagnostic) · {report['without_meters']['median_percent']:.2f} %",
                  "Inclut démarrage de scsynth et entrées/sorties disque. Ce ratio ne mesure ni les pics par bloc ni la charge CPU globale."]
    if "probes" in report:
        names = {"lanes": "Fins de couloirs seules", "outputs": "Sorties seules",
                 "no_true_peak": "Toutes, sans crête inter-échantillons",
                 "levels": "Niveaux seuls, sans spectres ni sonie ni crête inter-échantillons",
                 "display": "Toutes, sans crête inter-échantillons ni sonie"}
        lines += ["### Sondes SuperCollider · diagnostic hors ligne",
                  "| Variante | Médiane (s) | Gain sur le rendu complet |\n|---|---:|---:|\n" + "\n".join(
                      f"| {names[key]} | {statistics.median(value['seconds']):.3f} | "
                      f"{100*(1-value['median_percent']/sc['median_percent']):.1f} % |"
                      for key, value in report["probes"].items()),
                  "Les 31 bandes, la crête et les deux niveaux stéréo ont été comparés sur 1 500 blocs.",
                  "Empreintes audio identiques sur tous les essais." if report["same_audio"]
                  else "Attention, empreintes audio différentes. Inspecter les rendus avant toute conclusion."]
    lines += ["### DLL natives · traitement par bloc",
              "Les dépassements indiquent un retard potentiel, sans mesure de décrochage ASIO.",
              "| DLL | Médiane (µs) | P99 (µs) | Max (µs) | Blocs hors budget / total |\n"
              "|---|---:|---:|---:|---:|\n" + "\n".join(
                  f"| {mode} | {d['median']:.1f} | {d['p99']:.1f} | {d['maximum']:.1f} | {d['late']} / {d['blocks']} |"
                  for mode, d in report["native"].items()),
              f"ZIP SHA-256 `{report['zip_sha256']}`"]
    return "\n\n".join(lines)+"\n"


def main():
    OUT.mkdir(exist_ok=True)
    WORK.mkdir()
    header = (ROOT/"sources/GraphData.h").read_text(encoding="utf-8")
    inputs, outputs = [int(re.search(key+r"Count = (\d+);", header)[1]) for key in ("input", "output")]
    if not inputs or not outputs:
        raise ValueError("Ce test nécessite des entrées et sorties audio physiques dans le graphe.")
    model = json.loads((ROOT/"model.json").read_bytes())
    build = json.loads((ROOT/"build.json").read_bytes())
    if build["modelSha256"] != sha(ROOT/"model.json"):
        raise ValueError("Modèle incohérent")
    signal(inputs)
    report = dict(build=build, zip_sha256=sha(Path("portable.zip")), input_sha256=sha(WORK/"input.pcm"),
                  cpu=command(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor)[0].Name"], WORK).strip(), benchmark=os.getenv("GITHUB_SHA"),
                  inputs=inputs, outputs=outputs, rate=RATE, block=BLOCK, duration=SECONDS, trials=TRIALS,
                  controls=model["layout"].get("interface", {}).get("control", {}).get("engines", []))
    if report["controls"]:
        supercollider(report, inputs, outputs)
    (OUT/"report.json").write_text(json.dumps(report, indent=2))
    native(report)
    text = summary(report)
    (OUT/"summary.md").write_text(text, encoding="utf-8")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
