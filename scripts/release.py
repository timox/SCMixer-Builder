"""Prepare an unpublished release from the current Windows job only."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

import models


def require(condition, message):
    if not condition:
        raise ValueError(message)


def gh(*args):
    return subprocess.check_output(["gh", *args])


def api(repo, path, *args):
    return json.loads(gh("api", f"repos/{repo}/{path}", *args))


def inspect_archive(archive, artifact, run, repo, folder, export, source):
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(artifact["digest"] == "sha256:" + digest, "Empreinte du ZIP incorrecte.")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(n.casefold() for n in names))
                and all(not n.startswith("/") and ".." not in n.split("/") and "\\" not in n
                        and ":" not in n for n in names), "Chemins ambigus dans le ZIP.")
        p, b, m = (json.loads(z.read(n + ".json")) for n in ("provenance", "build", "model"))
        require(p["builder"] == repo and p["builderCommit"] == run["head_sha"]
                and p["source"] == "timox/SCMixer" and p["sourceCommit"] == b["commit"] == source
                and p["run"] == b["run"] == str(run["id"]) and b["attempt"] == run["run_attempt"]
                and p["modelFolder"] == folder == b["modelName"] == m["name"],
                "Provenance incorrecte ou envoi direct.")
        require(b["modelSha256"] == hashlib.sha256(z.read("model.json")).hexdigest()
                and export["format"] == "scmixer.mixer.v3"
                and export["model"] == m["model"] == b["model"]
                and export["graph"] == m["graph"] and export.get("layout", {}) == m["layout"],
                "Le modèle compilé ne correspond pas au dossier.")
        # The pinned generator records the engine and selected CPU in its manifest.
        # Controller declarations are not audio engines.
        options_bytes = z.read("compile-options.json")
        require(b["compileOptionsSha256"] == hashlib.sha256(options_bytes).hexdigest(),
                "Empreinte des options de compilation incorrecte.")
        options = json.loads(options_bytes)
        audio = ["mix-fma.dll"] if options.get("selectedProfile") else ["mix-x64.dll", "mix-avx2.dll", "mix-fma.dll"]
        required = [b["executable"], *audio, "Qt6Core.dll",
                    "platforms/qwindows.dll", "GPL-3.txt", "PortAudio-LICENSE.txt", "sources/portable/build.py"]
        if options["engine"] == "SuperCollider":
            required.extend(["supercollider/" + name for name in ("sclang.exe", "scsynth.exe", "portable/plan.scd")])
        require(b["executable"].endswith(".exe") and all(z.getinfo(n).file_size for n in required),
                "Portable incomplet.")
        require(z.testzip() is None, "Archive endommagée.")
        return digest, len(names), b["version"]



def draft(repo, tag, commit, title, notes, archive, checksum, *additional):
    refs = api(repo, "git/matching-refs/tags/" + tag)
    require(not any(r["ref"] == "refs/tags/" + tag for r in refs), "Tag déjà utilisé.")
    existing = gh("api", "--paginate", f"repos/{repo}/releases?per_page=100", "--jq", ".[].tag_name")
    require(tag not in existing.decode().splitlines(), "Brouillon ou release déjà présent.")
    # GitHub keeps the tag unpublished until the maintainer publishes the draft.
    files = (archive, checksum, *additional)
    gh("release", "create", tag, "--repo", repo, "--draft", "--target", commit,
       "--title", title, "--notes-file", str(notes), *map(str, files))
    releases = api(repo, "releases?per_page=100")
    item, = [r for r in releases if r["tag_name"] == tag and r["draft"]]
    assets = {a["name"]: a["digest"] for a in item["assets"]}
    for file in files:
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(assets.get(file.name) == "sha256:" + digest, "Vérifiez les fichiers du brouillon.")
    return item["html_url"]


def main(directory, write):
    repo, sha, run_id, folder = (os.environ[k] for k in (
        "GITHUB_REPOSITORY", "GITHUB_SHA", "GITHUB_RUN_ID", "FOLDER"))
    require(not write or os.environ["GITHUB_REF"] == "refs/heads/main", "Brouillons réservés à main.")
    export = json.loads(models.adapt(folder)["inputs"]["model"])
    workflow = Path(".github/workflows/portable.yml").read_text()
    source, = re.findall(r"^ +SCMIXER_SHA: ([0-9a-f]{40})$", workflow, re.M)
    # Retrying just this job leaves the original Windows artifact and its attempt intact.
    jobs = api(repo, f"actions/runs/{run_id}/jobs?filter=all&per_page=100")
    attempts = [job["run_attempt"] for job in jobs["jobs"]
                if job["name"] == f"Windows x64 · {folder}" and job["conclusion"] == "success"]
    require(attempts, "Aucune compilation Windows réussie pour ce dossier.")
    run = dict(id=run_id, head_sha=sha, run_attempt=max(attempts))
    data = api(repo, f"actions/runs/{run_id}/artifacts?per_page=2")
    require(data["total_count"] == 1 and not data["artifacts"][0]["expired"], "Un ZIP unique est attendu.")
    artifact = data["artifacts"][0]
    archive = directory / "portable.zip"
    with archive.open("wb") as out:
        subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact['id']}/zip"], stdout=out, check=True)
    digest, count, version = inspect_archive(archive, artifact, run, repo, folder, export, source)
    require(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+-build[.][0-9]+(?:-r[0-9]+)?", version), "Version du ZIP invalide.")
    slug = re.sub(r"[ -]+", "-", folder)
    tag = f"portable/{folder.replace(' ', '_')}/v{version}"
    archive = archive.rename(directory / f"SCMixer-{slug}-v{version}-Windows-x64.zip")
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {archive.name}\n")
    title = f"{folder} · {version} · Windows x64"
    notes = directory / "notes.md"
    notes.write_text(f"## {title}\n\nTéléchargez `{archive.name}` et extrayez le ZIP complet. "
                     "Gardez les DLL et le dossier supercollider éventuel à côté de l’EXE.\n\n"
                     f"[Compilation](https://github.com/{repo}/actions/runs/{run_id}) · "
                     f"[Builder](https://github.com/{repo}/commit/{sha}) `{sha}` · "
                     f"[SCMixer](https://github.com/timox/SCMixer/commit/{source}) `{source}`\n\n"
                     f"SHA-256 `{digest}`\n")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(notes.read_text(), f"\n{count} fichiers · `{tag}`\n", file=summary)
        if write:
            url = draft(repo, tag, sha, title, notes, archive, checksum)
            print(f"[Ouvrir le brouillon]({url}) et vérifier le ZIP avant publication.", file=summary)
        else:
            print("Simulation hors de main. Aucun brouillon créé.", file=summary)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp), sys.argv[1:] == ["--draft"])
