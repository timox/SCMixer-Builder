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

HERE = Path(__file__).resolve().parent
ROOT = Path("portable").resolve()
OUT = Path("results").resolve()
WORK = Path("work").resolve()
RATE, BLOCK, SECONDS, TRIALS = 48000, 64, 30, 5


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


def score_script(player):
    # Capture the actual player's graph creation messages. Leave the packaged player untouched.
    begin, end = "build = {", "// ---- Sources fichier"
    if begin not in player or end not in player or player.index(begin) >= player.index(end):
        raise ValueError("Version de player.scd incompatible")
    text = player[:player.index(end)]
    if text.count("server.sync;") != 2 or text.count("}).add;") != 3:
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
    score.write("BENCH_SCORE".getenv);
    "BENCH_OK".postln;
    0.exit;
}.value;
)
"""


def supercollider(inputs, outputs):
    sc = ROOT/"supercollider"
    plan = sc/"portable"
    defs = WORK/"defs"
    shutil.copytree(plan/"defs", defs, dirs_exist_ok=True)
    script = WORK/"score.scd"
    script.write_text(score_script((plan/"player.scd").read_text(encoding="utf-8")), encoding="utf-8")
    config = WORK/"sclang.yaml"
    classes = (sc/"SCClassLibrary").as_posix().replace("'", "''")
    config.write_text(f"includePaths:\n    - '{classes}'\nexcludePaths: []\nexcludeDefaultPaths: true\n")
    score = WORK/"score.osc"
    env = dict(os.environ, SCMIXER_PLAN=plan.as_posix(), SC_SYNTHDEF_PATH=defs.as_posix(),
               SCMIXER_INPUTS=",".join(map(str, range(1, inputs+1))),
               SCMIXER_OUTPUTS=",".join(map(str, range(1, outputs+1))),
               SCMIXER_PORT="57110", SCMIXER_UI_PORT="57181", BENCH_SCORE=score.as_posix(), BENCH_SECONDS=str(SECONDS))
    log = command([sc/"sclang.exe", "-D", "-l", config, script], sc, env)
    if "BENCH_OK" not in log:
        raise RuntimeError(log[-2000:])
    times = []
    for trial in range(TRIALS+1):
        start = time.perf_counter()
        log = command([sc/"scsynth.exe", "-i", str(inputs), "-o", str(outputs), "-z", str(BLOCK),
                       "-U", sc/"plugins", "-w", "512", "-m", "262144", "-n", "4096",
                       "-N", score, "input.wav", "out.raw", str(RATE), "RAW", "float"], WORK, env)
        elapsed = time.perf_counter()-start
        if trial:
            times.append(elapsed)
        print("scsynth", trial, elapsed, flush=True)
        if trial == 0:
            (OUT/"scsynth.log").write_text(log)
        samples = array("f")
        with (WORK/"out.raw").open("rb") as f:
            samples.fromfile(f, SECONDS*RATE*outputs)
        if not all(map(math.isfinite, samples)) or max(map(abs, samples)) < 1e-7:
            raise ValueError("Rendu SuperCollider muet ou non fini")
    return dict(seconds=times, median_percent=statistics.median(times)*100/SECONDS,
                worst_percent=max(times)*100/SECONDS, score_sha256=sha(score))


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
                              capture_output=True, timeout=180, text=True)
        if task.returncode == 77:
            continue
        if task.returncode:
            raise RuntimeError(f"{mode}: {task.returncode} {task.stderr}")
        (OUT/(mode+".txt")).write_text(task.stdout)
        times = list(map(float, task.stdout.split()))
        assert len(times) == TRIALS*SECONDS*RATE//BLOCK
        times.sort()
        budget = BLOCK*1e6/RATE
        report["native"][mode] = dict(median=statistics.median(times), p99=times[math.ceil(.99*len(times))-1],
                                     maximum=max(times), late=sum(t>budget for t in times))
        print(mode, report["native"][mode], flush=True)
    (OUT/"report.json").write_text(json.dumps(report, indent=2))


def main():
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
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
                  cpu=os.environ["PROCESSOR_IDENTIFIER"], benchmark=os.getenv("GITHUB_SHA"),
                  inputs=inputs, outputs=outputs, rate=RATE, block=BLOCK, duration=SECONDS, trials=TRIALS,
                  controls=model["layout"].get("interface", {}).get("control", {}).get("engines", []))
    if report["controls"]:
        report["scsynth"] = supercollider(inputs, outputs)
    (OUT/"report.json").write_text(json.dumps(report, indent=2))
    native(report)


if __name__ == "__main__":
    main()
