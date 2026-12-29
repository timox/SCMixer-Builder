"""Verify the current Windows job's VST3 ZIP before creating a private draft."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from release import api, draft, require

ROOT = Path(__file__).resolve().parents[1]
WARM = "mix3-warm-channel"


def identity(folder, version, warm):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,59}", folder)
            and not folder.endswith(" ") and ((folder.lower() == WARM) == warm),
            "Dossier VST3 invalide ou réservé.")
    require(re.fullmatch(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}", version),
            "Version attendue sous la forme 1.0.0.")
    # Keep spaces distinct from literal underscores in release tags.
    slug = folder.replace("_", "__").replace(" ", "_s")
    return f"vst3/{slug}/v{version}", f"SCMixer-{slug}-VST3-v{version}-Windows-x64.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(archive, digest, folder, warm, commit, run):
    require("sha256:" + sha(archive.read_bytes()) == digest, "Empreinte du ZIP incorrecte.")
    plugin = "Timox Mix3 Warm Channel" if warm else folder
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(n.casefold() for n in names))
                and all(not n.startswith("/") and ".." not in n.split("/") and "\\" not in n
                        and ":" not in n for n in names), "Chemins ambigus.")
        require(z.testzip() is None, "Archive endommagée.")
        p = json.loads(z.read("provenance.json"))
        binary = z.read(f"{plugin}.vst3/Contents/x86_64-win/{plugin}.vst3")
        require(binary.startswith(b"MZ") and sha(binary) == p["binarySha256"].lower(),
                "Binaire VST3 invalide.")
        if warm:
            require(p["builderCommit"] == commit and str(p["builderRun"]) == run
                    and p["tests"] == "ctest Release: faust_render, vst3_host"
                    and z.getinfo("sources/WarmChannel.dsp").file_size, "Provenance JUCE incorrecte.")
            tests = "Essais DSP Faust et hôte JUCE réussis. Effet expérimental."
        else:
            studio = f"{plugin}.vst3/Contents/x86_64-win/Studio/"
            files = ("StudioWindow.exe", "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll", "platforms/qwindows.dll")
            require(all(studio + name in names and z.getinfo(studio + name).file_size for name in files),
                    "Éditeur Qt incomplet.")
            editor = z.read(studio + "StudioWindow.exe")
            require(editor.startswith(b"MZ") and sha(editor) == p.get("editorSha256", "").lower(),
                    "Empreinte de l’éditeur incorrecte.")
            data = z.read("model.json")
            model = json.loads(data)
            require(p["builder"] == commit and p["modelSha256"].lower() == sha(data)
                    and model["modelName"] == folder and model["deliveryTarget"] == "vst3"
                    and model == json.loads((ROOT / "vst" / folder / "model.json").read_bytes()),
                    "Définition ou révision différente de celle du dépôt.")
            report = z.read("validator.txt").decode()
            result = re.search(r"Result: ([1-9][0-9]*) tests passed, 0 tests failed", report)
            require(p["validator"] == "passed" and result and "100% tests passed" in report,
                    "Validation Steinberg ou rendu audio manquant.")
            tests = (f"Rendu audio et {result[1]} tests du Validator Steinberg réussis. "
                     "Les fréquences d’échantillonnage fractionnaires sont refusées.")
    return plugin, tests


def verified_installer(archive, plugin, version):
    with zipfile.ZipFile(archive) as z:
        setup = json.loads(z.read("setup.json"))
        binary = z.read("Setup-VST3.exe")
    require(setup["plugin"] == plugin and setup["version"] == version
            and binary.startswith(b"MZ") and sha(binary) == setup["sha256"].lower(),
            "Installeur différent de celui testé sur Windows.")
    installer = archive.with_suffix(".Setup.exe")
    installer.write_bytes(binary)
    return installer, setup["sha256"].lower()


def main(directory):
    env = os.environ
    require(env["GITHUB_EVENT_NAME"] == "workflow_dispatch" and env["GITHUB_REF"] == "refs/heads/main",
            "Brouillons manuels sur main uniquement.")
    repo, commit, run = env["GITHUB_REPOSITORY"], env["GITHUB_SHA"], env["GITHUB_RUN_ID"]
    folder, version = env["FOLDER"], env["RELEASE_VERSION"]
    warm = env["PLUGIN_KIND"] == "juce"
    tag, filename = identity(folder, version, warm)
    expected = folder + ("-Windows-x64" if warm else "-VST3-Windows-x64")
    data = api(repo, f"actions/runs/{run}/artifacts?per_page=2")
    require(data["total_count"] == 1, "Un seul artefact est attendu.")
    item, = data["artifacts"]
    require(item["name"] == expected and not item["expired"], "Artefact incorrect ou expiré.")
    archive = directory / filename
    with archive.open("wb") as stream:
        subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{item['id']}/zip"],
                       stdout=stream, check=True)
    plugin, tests = verify(archive, item["digest"], folder, warm, commit, run)
    digest = item["digest"].removeprefix("sha256:")
    installer, setup_digest = verified_installer(archive, plugin, version)
    checksum = directory / "SHA256SUMS.txt"
    checksum.write_text(f"{digest}  {filename}\n{setup_digest}  {installer.name}\n")
    title = f"{plugin} · VST3 v{version} · Windows x64"
    notes = directory / "notes.md"
    notes.write_text(
        f"{tests} Essai dans le DAW à effectuer avant publication.\n\n"
        f"Fermez le DAW et exécutez `{installer.name}` en tant qu’administrateur. "
        "L’installeur non signé inclut le redistribuable Microsoft Visual C++ x64. "
        "La désinstallation se fait dans les applications installées de Windows.\n\n"
        f"Le ZIP fournit les sources et le bundle `{plugin}.vst3`. "
        "Pour une installation manuelle, extrayez le bundle complet dans "
        "`C:\\Program Files\\Common Files\\VST3\\` puis relancez l’analyse des plugins.\n\n"
        f"[Compilation](https://github.com/{repo}/actions/runs/{run}) · "
        f"[Sources](https://github.com/{repo}/commit/{commit})\n\nSHA-256 installeur `{setup_digest}`\n")
    url = draft(repo, tag, commit, title, notes, archive, checksum, installer)
    with open(env["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"[Brouillon vérifié · {title}]({url})", file=summary)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
