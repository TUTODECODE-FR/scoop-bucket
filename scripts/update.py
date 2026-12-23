#!/usr/bin/env python3
"""Met à jour les manifestes depuis les releases GitHub des applications TUTODECODE.

Pour chaque application, la somme du zip Windows vient de SHA256SUMS.txt de la
release. Si l'application signe ce fichier avec Sigstore (sigstore=True), la
somme n'est acceptée qu'avec une signature valide émise par release.yml du
dépôt pour l'étiquette exacte. Une version plus ancienne que celle du manifeste
est refusée. Un manifeste absent est créé depuis son modèle à la première
release signée. Une application en échec ne bloque pas les autres, mais le
script se termine en erreur.
"""
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

BUCKET = Path(__file__).resolve().parent.parent / "bucket"
ISSUER = "https://token.actions.githubusercontent.com"

APPS = [
    {
        "name": "t2decode",
        "repo": "TUTODECODE-FR/T2DECODE",
        "asset": "T2DECODE-Windows.zip",
        "tag": r"v\d+\.\d+\.\d+",
        "sigstore": True,
        "prerelease": False,
    },
    {
        "name": "tdc-studio",
        "repo": "TUTODECODE-FR/tdc-sdk",
        "asset": "TDC-Studio-Windows.zip",
        "tag": r"v\d+\.\d+\.\d+(\.\d+)?",
        "sigstore": True,
        "prerelease": False,
        "modele": {
            "version": "0",
            "description": "Écrire des cours, des labs et des QCM au format TUTODECODE Script (.tdc).",
            "homepage": "https://tutodecode.org/projets/tdc-studio/",
            "license": "GPL-3.0-only",
            "architecture": {"64bit": {"url": "", "hash": ""}},
            "shortcuts": [["tdc_sdk.exe", "TDC Studio"]],
            "checkver": {"github": "https://github.com/TUTODECODE-FR/tdc-sdk"},
        },
    },
    {
        # Pas encore de signature Sigstore : somme lue sur GitHub (HTTPS),
        # exécutable signé Authenticode par l'association.
        "name": "t2c-phantom",
        "repo": "TUTODECODE-FR/T2C-Phantom",
        "asset": "T2C-Phantom-Windows-amd64.zip",
        "tag": r"v\d+\.\d+\.\d+",
        "sigstore": False,
        "prerelease": True,
    },
]


class SansSignature(Exception):
    """Release sans SHA256SUMS.txt.sigstore.json."""


def get(url, limit=1 << 20):
    req = urllib.request.Request(url, headers={"User-Agent": "scoop-bucket-update"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError(f"réponse trop volumineuse : {url}")
    return data


def last_tag(app):
    rels = json.loads(get(f"https://api.github.com/repos/{app['repo']}/releases?per_page=30"))
    for rel in rels:
        if rel["draft"] or (rel["prerelease"] and not app["prerelease"]):
            continue
        if re.fullmatch(app["tag"], rel["tag_name"]):
            return rel["tag_name"]
    raise RuntimeError("aucune release publiée")


def asset_hash(app, tag):
    base = f"https://github.com/{app['repo']}/releases/download/{tag}"
    with tempfile.TemporaryDirectory() as d:
        sums = Path(d, "SHA256SUMS.txt")
        sums.write_bytes(get(f"{base}/SHA256SUMS.txt"))
        if app["sigstore"]:
            bundle = Path(d, "SHA256SUMS.txt.sigstore.json")
            try:
                bundle.write_bytes(get(f"{base}/SHA256SUMS.txt.sigstore.json"))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    raise SansSignature(tag) from e
                raise
            subprocess.run(["cosign", "verify-blob", "--bundle", str(bundle),
                            "--certificate-oidc-issuer", ISSUER,
                            "--certificate-identity",
                            f"https://github.com/{app['repo']}/.github/workflows/release.yml@refs/tags/{tag}",
                            str(sums)],
                           check=True)
        lines = sums.read_text(encoding="utf-8").splitlines()
    hashes = [ln.split()[0] for ln in lines
              if len(ln.split()) == 2 and ln.split()[1].lstrip("*") == app["asset"]]
    if len(hashes) != 1 or not re.fullmatch(r"[0-9a-f]{64}", hashes[0]):
        raise RuntimeError(f"{app['asset']} absent ou ambigu dans SHA256SUMS.txt")
    return base, hashes[0]


def update(app):
    path = BUCKET / f"{app['name']}.json"
    tag = last_tag(app)
    version = tag[1:]
    if path.exists():
        manifest = json.loads(path.read_text(encoding="utf-8"))
    else:
        manifest = json.loads(json.dumps(app["modele"]))
    current = tuple(int(x) for x in manifest["version"].split("."))
    new = tuple(int(x) for x in version.split("."))
    if new == current:
        print(f"{app['name']} : déjà à jour ({version})")
        return
    if new < current:
        raise RuntimeError(f"version {version} plus ancienne que {manifest['version']}")
    try:
        base, sha = asset_hash(app, tag)
    except SansSignature:
        if path.exists():
            raise RuntimeError(f"{tag} : SHA256SUMS.txt n'est pas signé") from None
        print(f"{app['name']} : {tag} non signée, manifeste créé à la prochaine release signée")
        return
    manifest["version"] = version
    arch = manifest["architecture"]["64bit"]
    arch["url"] = f"{base}/{app['asset']}"
    arch["hash"] = sha
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"{app['name']} {version} ({sha})")


def main():
    echecs = []
    for app in APPS:
        try:
            update(app)
        except Exception as e:  # noqa: BLE001 : signalé, puis échec global
            print(f"::error::{app['name']} : {e}")
            echecs.append(app["name"])
    if echecs:
        sys.exit(f"échec : {', '.join(echecs)}")


main()
