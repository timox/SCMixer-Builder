"""Promote a single verified portable.yml artifact, preserving the original ZIP."""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote
import zipfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def gh(*args):
    return subprocess.check_output(["gh", *args])


def api(repo, path, *args):
    return json.loads(gh("api", f"repos/{repo}/{path}", *args))


def validate(folder, version, run_id):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]{0,59}", folder)
            and not folder.endswith(" ") and folder.lower() != "all", "Un seul dossier est attendu.")
    require(re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}", version),
            "Version attendue au format 1.0.0.")
    require(re.fullmatch(r"[1-9][0-9]{0,19}", run_id), "Identifiant numérique attendu.")


def check_run(run, repo, commit, confirmed):
    require(run["repository"]["full_name"] == run["head_repository"]["full_name"] == repo
            and run["path"] == ".github/workflows/portable.yml"
            and run["event"] == "workflow_dispatch" and run["conclusion"] == "success"
            and run["status"] == "completed", "Compilation Builder réussie requise.")
    eligible = (run["head_branch"] == "main" and run["head_sha"] == commit
                and os.environ["GITHUB_REF"] == "refs/heads/main")
    require(not confirmed or eligible, "Recompilez le dossier sur la même révision de main.")
    return eligible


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
        required = [b["executable"], "mix-x64.dll", "mix-avx2.dll", "mix-fma.dll", "Qt6Core.dll",
                    "platforms/qwindows.dll", "GPL-3.txt", "PortAudio-LICENSE.txt", "sources/portable/build.py"]
        if m["layout"].get("interface", {}).get("control", {}).get("engines"):
            required.extend(["supercollider/" + name for name in ("sclang.exe", "scsynth.exe", "portable/plan.scd")])
        require(b["executable"].endswith(".exe") and all(z.getinfo(n).file_size for n in required),
                "Portable incomplet.")
        require(z.testzip() is None, "Archive endommagée.")
        return digest, names


def publish(repo, tag, commit, title, notes, archive, checksum):
    # Creating the ref first atomically rejects an existing tag, even after a concurrent dispatch.
    api(repo, "git/refs", "-f", "ref=refs/tags/" + tag, "-f", "sha=" + commit)
    url = gh("release", "create", tag, "--repo", repo, "--verify-tag", "--latest=false",
             "--title", title, "--notes-file", str(notes), str(archive), str(checksum)).decode().strip()
    release = api(repo, "releases/tags/" + tag)
    assets = {a["name"]: a["digest"] for a in release["assets"]}
    require(not release["draft"] and all(assets.get(f.name) == "sha256:" + hashlib.sha256(f.read_bytes()).hexdigest()
                                         for f in (archive, checksum)), "Vérifiez les fichiers de la release.")
    return url


def main(directory, write):
    repo, commit, run_id, folder, version, confirmation = (
        os.environ[k] for k in ("GITHUB_REPOSITORY", "GITHUB_SHA", "BUILD_ID", "FOLDER", "VERSION", "CONFIRMATION"))
    validate(folder, version, run_id)
    require(not write or confirmation, "Confirmation absente.")
    run = api(repo, "actions/runs/" + run_id)
    eligible = check_run(run, repo, commit, confirmation)
    sha = run["head_sha"]
    visibility = json.loads(gh("api", f"repos/{repo}"))["visibility"]
    slug = re.sub(r"[ -]+", "-", folder)
    tag = f"portable/{folder.replace(' ', '_')}/v{version}"
    refs = api(repo, "git/matching-refs/tags/" + tag)
    require(not any(r["ref"] == "refs/tags/" + tag for r in refs), "Tag déjà utilisé.")
    raw = ("-H", "Accept: application/vnd.github.raw+json")
    export = json.loads(gh("api", f"repos/{repo}/contents/models/{quote(folder)}/model.json?ref={sha}", *raw)
                        .decode("utf-8-sig"))
    workflow = gh("api", f"repos/{repo}/contents/.github/workflows/portable.yml?ref={sha}", *raw)
    source, = re.findall(r"^ +SCMIXER_SHA: ([0-9a-f]{40})$", workflow.decode(), re.M)
    data = api(repo, f"actions/runs/{run_id}/artifacts?per_page=2")
    require(data["total_count"] == 1 and not data["artifacts"][0]["expired"],
            "Choisissez une compilation individuelle dont le ZIP est disponible.")
    artifact = data["artifacts"][0]
    archive = directory / f"SCMixer-{slug}-v{version}-Windows-x64.zip"
    with archive.open("wb") as out:
        subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact['id']}/zip"], stdout=out, check=True)
    digest, names = inspect_archive(archive, artifact, run, repo, folder, export, source)
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(f"{digest}  {archive.name}\n")
    title = f"{folder} · {version} · Windows x64"
    notes = directory / "notes.md"
    link = f"https://github.com/{repo}/releases/download/{quote(tag, safe='')}/{archive.name}"
    notes.write_text(f"## {title}\n\nTéléchargez [{archive.name}]({link}) et extrayez le ZIP complet. "
                     "Gardez les DLL et le dossier supercollider éventuel à côté de l’EXE.\n\n"
                     f"[Compilation](https://github.com/{repo}/actions/runs/{run_id}) · "
                     f"[Builder](https://github.com/{repo}/commit/{sha}) `{sha}` · "
                     f"[SCMixer](https://github.com/timox/SCMixer/commit/{source}) `{source}`\n\n"
                     f"SHA-256 `{digest}`\n")
    expected = f"{repo} {visibility} {tag} {digest}"
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"## {title}\n\n[Inspecter le ZIP de la compilation](https://github.com/{repo}/actions/runs/{run_id})"
              f" · `{archive.name}`\n\nBuilder `{sha}` · SCMixer `{source}`\n\nSHA-256 `{digest}`\n", f"\nDépôt **{repo}** ({visibility}) · tag `{tag}` · {len(names)} fichiers\n",
              file=summary)
        if eligible:
            print("Après inspection du ZIP et des droits de diffusion, recopiez dans **confirmation**\n\n"
                  f"    {expected}\n", file=summary)
        else:
            print("Simulation uniquement. Cette compilation ne correspond pas à main.\n", file=summary)
        print("<details><summary>Contenu du ZIP</summary>\n", file=summary)
        for name in names:
            print("    " + html.escape(ascii(name)), file=summary)
        print("\n</details>", file=summary)
        require(not confirmation or confirmation == expected, "Confirmation incorrecte. Relancez une simulation.")
        if write:
            print("\n" + publish(repo, tag, sha, title, notes, archive, checksum), file=summary)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp), sys.argv[1:] == ["--publish"])
