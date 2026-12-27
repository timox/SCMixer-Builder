"""Resolve a manual Builder request and adapt stored exports for SCMixer."""
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / "models"


def select(inputs, root=ROOT):
    name = inputs.get("model_name", "")
    if inputs.get("benchmark_faust_options") in (True, "true") and (
            not name or inputs.get("model") or any(inputs.get(flag) in (True, "true")
            for flag in ("draft", "adaptive", "verify_audio"))):
        raise ValueError("Benchmark Faust : indiquez un dossier ou all, sans JSON direct, brouillon, "
                         "essai des onglets ni vérification audio du standalone.")
    if inputs.get("adaptive") in (True, "true") and (
            inputs.get("draft") in (True, "true") or inputs.get("model") or not name or name.lower() == "all"):
        raise ValueError("Essai des onglets : indiquez un seul dossier, sans brouillon ni JSON SCMixer.")
    if inputs.get("draft") in (True, "true"):
        if inputs.get("model") or name.lower() == "all":
            raise ValueError("Un brouillon nécessite un seul dossier de models/. Décochez la case pour un essai.")
        if not name:
            jobs = select({"model_name": "all"}, root)
            if len(jobs) != 1:
                raise ValueError("Précisez le modèle à publier parmi " + ", ".join(j["folder"] for j in jobs))
            return jobs
    if inputs.get("model"):
        return [{"mode": "direct"}]
    if not name:
        return [{"mode": "default"}]
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Dossier models/ absent ou invalide.")
    folders = [p for p in root.iterdir() if p.is_dir() or p.is_symlink()]
    if name != "all":
        folders = [p for p in folders if p.name == name]
    if not folders:
        raise ValueError("Aucun dossier correspondant dans models/. Vérifiez le nom et les majuscules.")
    if len(folders) > 256:
        raise ValueError("GitHub Actions accepte au maximum 256 modèles par lot.")
    jobs = []
    seen = set()
    for folder in sorted(folders):
        key = folder.name
        if (folder.is_symlink() or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 -]{0,59}", key)
                or key.endswith(" ") or key.lower() == "all"
                or re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", key, re.I)):
            raise ValueError("Nom de dossier invalide ou réservé. Consultez models/README.md.")
        slug = re.sub(r"[ -]+", "-", key.lower())
        if slug in seen:
            raise ValueError("Deux dossiers produisent le même nom de ZIP.")
        seen.add(slug)
        file = folder / "model.json"
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"Fichier absent ou invalide dans models/{key}/model.json")
        jobs.append({"mode": "folder", "folder": key})
    return jobs


def adapt(folder, root=ROOT):
    # Recheck on the Windows runner before reading the selected file.
    if not folder or folder == "all":
        raise ValueError("Un seul dossier est attendu.")
    select({"model_name": folder}, root)
    raw = (root / folder / "model.json").read_text(encoding="utf-8-sig")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("format") != "scmixer.mixer.v3" or not data.get("model"):
        raise ValueError("Utilisez Exporter le JSON dans SCMixer après avoir enregistré la maquette.")
    return {"inputs": {"model_name": folder, "model": raw}}


if __name__ == "__main__":
    try:
        if sys.argv[1] == "select":
            event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                print("jobs=" + json.dumps(select(event["inputs"])), file=out)
        elif sys.argv[1] == "adapt":
            event = adapt(os.environ["MODEL_FOLDER"])
            Path(sys.argv[2]).write_text(json.dumps(event), encoding="utf-8")
    except ValueError as error:
        raise SystemExit(f"::error::{error}") from None
