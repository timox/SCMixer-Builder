"""Publish the existing Faust benchmark's ranking and selected compiler options.

Only the original benchmark calculates or ranks timings. This module projects
the measured report and its selected manifest into the model directory.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_identity(path):
    # Git checks the same JSON out as CRLF on Windows and LF on Linux.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def project(model, benchmark, output, target, run):
    report = read(benchmark / "report.json")
    identity = model_identity(model)
    if report["modelSourceSha256"] != sha(model):
        raise ValueError("Le rapport ne correspond pas au model.json fourni")
    if report["status"] not in ("measured", "blocked", "numeric-difference"):
        raise ValueError("Le banc ne s'est pas terminé")
    ranking = report.get("ranking", [])
    result = {k: v for k, v in report.items()
              if k not in ("candidates", "qualification", "scope")}
    result["run"] = run
    # Raw per-block timings are retained in the Actions artifact.
    result["candidates"] = {
        name: {**{k: v for k, v in item.items() if k != "cases"},
               "cases": {scenario: [{k: v for k, v in case.items() if k != "blockTimesNs"}
                                    for case in cases]
                         for scenario, cases in item["cases"].items()}}
        for name, item in report["candidates"].items()
    }
    options = None
    if report["status"] == "measured" and ranking:
        winner = ranking[0]["candidate"]
        candidate = report["candidates"][winner]
        manifest_path = benchmark / winner / "compile-options.json"
        if sha(manifest_path) != candidate["compileOptionsSha256"]:
            raise ValueError("Le manifeste ne correspond pas au candidat mesuré")
        manifest = read(manifest_path)
        argv = manifest["native"][0]["argv"]
        options = {
            "candidate": winner,
            "faustOptions": candidate["faustOptions"],
            "faustInvocations": manifest.get("faust", []),
            "cxxFlags": argv[1:argv.index("-I")],
            "toolchain": manifest["toolchain"],
            "sourceCommit": report["sourceCommit"],
            "benchmarkSources": report["benchmarkSources"],
            "modelSha256": report["modelSha256"],
            "measuredModelSourceSha256": report["modelSourceSha256"],
            "manifestSha256": candidate["compileOptionsSha256"],
            "generated": manifest["generated"],
            "measurement": ranking[0],
            "run": run,
        }
    output.mkdir(parents=True, exist_ok=True)
    for filename, key, value in (
        ("benchmark-report.json", "targets", result),
        ("compile-options.json", "targets", options),
    ):
        path = output / filename
        if path.exists():
            existing = read(path)
            targets = existing[key] if existing["modelSourceSha256"] == identity else {}
        else:
            targets = {}
        targets[target] = value
        write(path, {"modelSourceSha256": identity, key: targets})


def collect(root, artifacts, folders):
    """Materialise the two files from the completed jobs in the tested tree."""
    missing = []
    for folder in folders:
        model = root / folder / "model.json"
        pair = artifacts / f"faust-options-{folder}-windows-x64" / "benchmark-profile" / folder
        filenames = ("benchmark-report.json", "compile-options.json")
        if not all((pair / name).is_file() for name in filenames):
            missing.append(folder)
            continue
        identity = model_identity(model)
        for filename in filenames:
            source = pair / filename
            data = read(source)
            if data["modelSourceSha256"] != identity:
                raise ValueError(f"{folder}: résultat d'un autre modèle")
            # A different model invalidates previous target results; the same
            # model preserves targets not measured in this run.
            destination = model.parent / filename
            if destination.exists():
                old = read(destination)
                if old["modelSourceSha256"] == identity:
                    data["targets"] = {**old["targets"], **data["targets"]}
            write(destination, data)
    if missing:
        raise ValueError("Résultats absents : " + ", ".join(missing))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("project")
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--benchmark", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--run", required=True)
    p = sub.add_parser("collect")
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--artifacts", type=Path, required=True)
    p.add_argument("--jobs", required=True)
    args = parser.parse_args()
    if args.command == "project":
        project(args.model, args.benchmark, args.output, args.target, args.run)
    else:
        collect(args.root, args.artifacts, [j["folder"] for j in json.loads(args.jobs)])


if __name__ == "__main__":
    main()
