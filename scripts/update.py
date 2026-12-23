#!/usr/bin/env python3
"""Met à jour bucket/t2decode.json depuis la dernière release signée de T2DECODE.

La somme du zip Windows n'est acceptée que si SHA256SUMS.txt porte une
signature Sigstore valide émise par release.yml de TUTODECODE-FR/T2DECODE
pour l'étiquette exacte de la release, et si la version n'est pas plus ancienne
que celle du manifeste. Sinon le script échoue et le manifeste ne change pas.
"""
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO = "TUTODECODE-FR/T2DECODE"
ASSET = "T2DECODE-Windows.zip"
MANIFEST = Path(__file__).resolve().parent.parent / "bucket" / "t2decode.json"
ISSUER = "https://token.actions.githubusercontent.com"


def get(url, limit=1 << 20):
    req = urllib.request.Request(url, headers={"User-Agent": "scoop-bucket-update"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        sys.exit(f"réponse trop volumineuse : {url}")
    return data


def main():
    rel = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/latest"))
    tag = rel["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        sys.exit(f"étiquette inattendue : {tag}")
    version = tag[1:]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    current = tuple(int(x) for x in manifest["version"].split("."))
    new = tuple(int(x) for x in version.split("."))
    if new == current:
        print(f"déjà à jour ({version})")
        return
    if new < current:
        sys.exit(f"version {version} plus ancienne que {manifest['version']}")

    base = f"https://github.com/{REPO}/releases/download/{tag}"
    with tempfile.TemporaryDirectory() as d:
        sums, bundle = Path(d, "SHA256SUMS.txt"), Path(d, "SHA256SUMS.txt.sigstore.json")
        sums.write_bytes(get(f"{base}/SHA256SUMS.txt"))
        bundle.write_bytes(get(f"{base}/SHA256SUMS.txt.sigstore.json"))
        subprocess.run(["cosign", "verify-blob", "--bundle", str(bundle),
                        "--certificate-oidc-issuer", ISSUER,
                        "--certificate-identity",
                        f"https://github.com/{REPO}/.github/workflows/release.yml@refs/tags/{tag}",
                        str(sums)],
                       check=True)
        lines = sums.read_text(encoding="utf-8").splitlines()

    hashes = [ln.split()[0] for ln in lines
              if len(ln.split()) == 2 and ln.split()[1].lstrip("*") == ASSET]
    if len(hashes) != 1 or not re.fullmatch(r"[0-9a-f]{64}", hashes[0]):
        sys.exit(f"{ASSET} absent ou ambigu dans SHA256SUMS.txt")

    manifest["version"] = version
    arch = manifest["architecture"]["64bit"]
    arch["url"] = f"{base}/{ASSET}"
    arch["hash"] = hashes[0]
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=4) + "\n",
                        encoding="utf-8")
    print(f"t2decode {version} ({hashes[0]})")


main()
