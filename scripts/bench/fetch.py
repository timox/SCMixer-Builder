"""Fetch an immutable input by tag from this repository's published releases."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

tag = os.environ["TAG"]
repo = os.environ["GITHUB_REPOSITORY"]
if not re.fullmatch(r"portable/[A-Za-z0-9_-]+/v[0-9A-Za-z.-]+", tag):
    raise SystemExit("Tag portable attendu.")
release = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/releases/tags/{tag}"]))
if release["draft"] or release["tag_name"] != tag:
    raise SystemExit("Release publiée requise.")
asset, = [a for a in release["assets"] if a["name"].endswith("-Windows-x64.zip")]
archive = Path("portable.zip")
with archive.open("wb") as stream:
    subprocess.run(["gh", "api", f"repos/{repo}/releases/assets/{asset['id']}",
                    "-H", "Accept: application/octet-stream"], stdout=stream, check=True)
with archive.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
if asset["digest"] != "sha256:" + digest:
    raise SystemExit("Empreinte ZIP incorrecte.")
print(tag, digest)
with zipfile.ZipFile(archive) as z:
    if any(n.startswith("/") or ".." in n.split("/") or ":" in n or "\\" in n for n in z.namelist()):
        raise SystemExit("Chemin ZIP incorrect.")
    z.extractall("portable")
