"""Branch-only qualification on the actual model, with the shared Faust plan and Headless."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def compile_profiles(graph, model, out, tools, fc):
    from portable_defs import prepare_dsps, prepare_faust, compile_dsps
    from bench_faust import CANDIDATES
    candidate = {"LowEnd Extended": CANDIDATES["mcd0"],
                 "LowEnd Boost": ["-vec", "-vs", "32", "-lv", "1"]}[model.parent.name]
    defs = graph["defs"]
    plan = prepare_faust(out / "work", prepare_dsps(defs, out / "work", tools["sclang"], fc))
    reference = out / "reference"
    reference.mkdir()
    # Same shared Headless loop; make a process failure terminal in this proof.
    headless = Path(sys.path[0]) / "Headless.cpp"
    source = headless.read_text(encoding="utf-8")
    call = "            executor.process(in, out, graph::outputCount, 64);"
    if source.count(call) != 1:
        raise ValueError("Shared Headless process call changed")
    bench = out / "measurement"
    bench.mkdir()
    (bench / "ProfileHeadless.cpp").write_text(source.replace(
        call, "            if (!executor.process(in, out, graph::outputCount, 64)) return 14;"),
        encoding="utf-8")
    report = {"scope": "offline-headless-graph-no-probe-analysis-or-host-cost",
              "modelSha256": digest(model),
              "headlessSourceSha256": digest(headless),
              "headlessBenchSha256": digest(bench / "ProfileHeadless.cpp"),
              "faustVersion": subprocess.check_output([tools["faust"], "--version"],
                  text=True, stderr=subprocess.STDOUT).strip(),
              "sources": {e["name"]: digest(e["dsp"]) for e in plan},
              "profiles": {}}
    expected = [e["controls"] for e in plan]
    for name, options, target in (
            ("reference", CANDIDATES["reference"], reference),
            ("candidate", candidate, out)):
        record = {"faust": []}
        actual = compile_dsps(defs, plan, target, tools["faust"], tools["lib"],
                              vectorize=False, record=record, faust_options=options)
        if actual != expected:
            raise ValueError("Profile changes the control contract")
        report["profiles"][name] = {
            "options": options, "invocations": record["faust"],
            "headers": {p.name: digest(p) for p in [target / "Dsps.h", *sorted(target.glob("d*.hpp"))]}}
    save(out / "profile-report.json", report)
    return expected


def prepare_measurement(tables, out):
    from bench import prepare_input
    from bench_faust import motion_plan, WARMUP, SECONDS
    bench = out / "measurement"
    prepare_input(SECONDS, tables["inputCount"], bench / "input.wav")
    motion_plan(tables, bench / "changes.txt")
    events = [line.split() for line in (bench / "changes.txt").read_text().splitlines()]
    # Extend the shared motion calendar to the other declared continuous
    # controls of this model; each moves within its own domain and returns.
    for control in tables["controls"]:
        op, index = control["op"], control["value"]
        key, saved = tables["values"][index]
        if control.get("type") == "boolean" or any(
                int(e[1]) == op and e[2] == key for e in events):
            continue
        lo, hi = control.get("min"), control.get("max")
        if not lo <= saved <= hi or not lo < hi:
            raise ValueError("Invalid benchmark control domain")
        changed = lo + .5 * (hi - lo)
        if changed == saved:
            changed = lo + .25 * (hi - lo)
        events.extend([[str(WARMUP + 750), str(op), key, format(changed, ".9g")],
                       [str(WARMUP + 2250), str(op), key, format(saved, ".9g")]])
    if len({tuple(e[:3]) for e in events}) != len(events):
        raise ValueError("Duplicate motion event")
    (bench / "changes.txt").write_text("".join(
        " ".join(e) + "\n" for e in sorted(events, key=lambda e: (int(e[0]), int(e[1]), e[2]))))
    report = json.loads((out / "profile-report.json").read_text())
    report.update(graphSha256=digest(out / "GraphData.h"), inputs=tables["inputCount"],
                  outputs=tables["outputs"], inputSha256=digest(bench / "input.wav"),
                  motionSha256=digest(bench / "changes.txt"))
    save(out / "profile-report.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("mixer", "generated", "build"):
        parser.add_argument("--" + arg, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--cpu", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.mixer / "experiments/qt-faust/portable"))
    from bench_faust import WARMUP, BLOCKS, RATE, BLOCK, summary
    import numpy as np
    out = args.generated
    bench = out / "measurement"
    file = out / "profile-report.json"
    report = json.loads(file.read_text())
    report.update(host=platform.platform(), cpu=args.cpu, rate=RATE, block=BLOCK,
                  warmup=WARMUP, blocks=BLOCKS,
                  compilerCacheSha256=digest(args.build / "CMakeCache.txt"), results={})
    exes = {n: args.build / "Release" / ("Profile_" + n + ".exe") for n in ("reference", "candidate")}
    for n, exe in exes.items():
        trace = args.build / ("profile-" + n + ".log")
        content = trace.read_text(encoding="utf-8-sig").replace("\\", "/").lower()
        expected = "/generated/" + ("reference/" if n == "reference" else "")
        wrong = "/generated/" + ("" if n == "reference" else "reference/")
        includes = [line for line in content.splitlines() if ("including file:" in line)]
        for header in ("dsps.h", "d0.hpp"):
            if not any(expected + header in line for line in includes) or any(
                    wrong + header in line for line in includes):
                raise ValueError(f"{n}: missing or ambiguous MSVC include trace for {header}")
        report["profiles"][n]["includeTraceSha256"] = digest(trace)
        report["profiles"][n]["executableSha256"] = digest(exe)
    if report["profiles"]["reference"]["executableSha256"] == report["profiles"]["candidate"]["executableSha256"]:
        raise ValueError("Reference and candidate executables must be distinct")
    for scenario in ("full", "motion"):
        rows = {n: [] for n in exes}
        report["results"][scenario] = rows
        for trial in range(5):
            order = list(exes) if trial % 2 == 0 else list(reversed(exes))
            for n in order:
                subprocess.run([exes[n], scenario, "--measure"], cwd=bench, check=True, timeout=120)
                raw = bench / "portable.raw"
                signal = np.fromfile(raw, dtype="<f4")
                if (len(signal) != (WARMUP + BLOCKS) * BLOCK * report["outputs"]
                        or not np.isfinite(signal).all() or not np.any(signal)):
                    raise ValueError("Incomplete, nonfinite or silent output")
                times = [int(x) for x in (bench / "block-times-ns.txt").read_text().splitlines()]
                if len(times) != WARMUP + BLOCKS or min(times) < 0:
                    raise ValueError("Invalid timings")
                measured = times[WARMUP:]
                stats = summary(measured)
                rows[n].append(dict(trial=trial, outputSha256=digest(raw), blockTimesNs=measured, **stats))
                print(scenario, n, trial, stats, flush=True)
            save(file, report)
        expected = rows["reference"][0]["outputSha256"]
        if any(r["outputSha256"] != expected for rs in rows.values() for r in rs):
            raise ValueError("Profile differs numerically on this runner")
        print(scenario, {n: {k: statistics.median(r[k] for r in rs)
              for k in ("meanNs", "p50Ns", "p99Ns", "maxNs")} for n, rs in rows.items()}, flush=True)
    report["status"] = "measured-on-this-runner-only"
    save(file, report)


if __name__ == "__main__":
    main()
