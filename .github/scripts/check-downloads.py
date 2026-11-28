"""Check the public download paths after publishing the repository homepage."""

import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen


class InstallerButton(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchor = None
        self.targets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.anchor = attrs.get("href")
        if tag == "img" and attrs.get("src") == "docs/download-windows.svg":
            self.targets.append(self.anchor)

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None


def check_homepage(readme, exe_url, zip_url):
    button = InstallerButton()
    button.feed(readme)
    if button.targets != [exe_url]:
        raise ValueError(f"The homepage installer button must link to {exe_url}")
    zip_links = re.findall(r"\[[^\]\n]*ZIP[^\]\n]*\]\((https?://[^)\s]+)\)", readme, re.I)
    if zip_links != [zip_url]:
        raise ValueError(f"The homepage ZIP link must point to {zip_url}")


def read_pinned_digests(directory, names):
    expected_files = {name + ".sha256" for name in names}
    if not directory.is_dir() or {path.name for path in directory.iterdir()} != expected_files:
        raise ValueError(f"Expected exactly these Git checksum records in {directory}: {sorted(expected_files)}")

    digests = {}
    for name in names:
        path = directory / (name + ".sha256")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular Git checksum record: {path}")
        record = re.fullmatch(r"([0-9a-f]{64})[ \t]+(\S+)\n?", path.read_text(encoding="ascii"))
        if not record or record[2] != name:
            raise ValueError(f"Expected a single SHA-256 and the filename {name} in {path}")
        digests[name] = record[1]
    return digests


def verify_file(assets, base_url, name, expected_digest):
    binary = assets[name]
    checksum = assets[name + ".sha256"]
    for asset in (binary, checksum):
        if asset["state"] != "uploaded" or asset["browser_download_url"] != base_url + asset["name"]:
            raise ValueError(f"Unexpected release asset: {asset['name']}")

    # Only the metadata request uses a token. Download the files as a visitor.
    with urlopen(checksum["browser_download_url"], timeout=30) as response:
        checksum_bytes = response.read(1024)
    if len(checksum_bytes) != checksum["size"] or not 0 < len(checksum_bytes) < 1024:
        raise ValueError(f"Unexpected checksum file size for {name}")
    if checksum["digest"] != "sha256:" + hashlib.sha256(checksum_bytes).hexdigest():
        raise ValueError(f"Downloaded checksum file differs from the GitHub asset: {name}.sha256")
    digest = hashlib.sha256()
    size = 0
    with urlopen(binary["browser_download_url"], timeout=30) as response:
        while block := response.read(1024 * 1024):
            digest.update(block)
            size += len(block)
    actual_digest = digest.hexdigest()
    if not size or size != binary["size"] or binary["digest"] != "sha256:" + actual_digest:
        raise ValueError(f"Downloaded file differs from the GitHub asset: {name}")
    if checksum_bytes.decode("ascii").split() != [actual_digest, name]:
        raise ValueError(f"Published checksum differs from the downloaded file: {name}")
    if actual_digest != expected_digest:
        raise ValueError(f"Downloaded file differs from the SHA-256 pinned in Git: {name}")
    print(f"{name}: {size} bytes, SHA-256 {actual_digest} matches Git")


def main():
    repo = os.environ.get("GITHUB_REPOSITORY", "Jinmy414/WSL-Ubuntu")
    request = Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={"Accept": "application/vnd.github+json"},
    )
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_unredirected_header("Authorization", "Bearer " + token)
    with urlopen(request, timeout=30) as response:
        release = json.load(response)
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError(f"Expected a published stable release, got {tag}")
    base_url = f"https://github.com/{repo}/releases/download/{tag}/"
    exe = f"WSL-Ubuntu-{tag[1:]}-Setup.exe"
    archive = f"WSL-Ubuntu-{tag[1:]}-windows.zip"
    check_homepage(Path("README.md").read_text(encoding="utf-8"), base_url + exe, base_url + archive)
    pinned = read_pinned_digests(Path("checksums") / tag, (exe, archive))
    assets = {asset["name"]: asset for asset in release["assets"]}
    if len(assets) != len(release["assets"]):
        raise ValueError(f"Duplicate asset name in release {tag}")
    for name, expected_digest in pinned.items():
        verify_file(assets, base_url, name, expected_digest)


if __name__ == "__main__":
    main()
