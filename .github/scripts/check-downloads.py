"""Check the public download paths after publishing the repository homepage."""

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from markdown_it import MarkdownIt


class HomepageLinks(HTMLParser):
    """Collect clickable labels, keeping raw HTML anchors distinct from Markdown links."""

    void_tags = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.hidden_tags = []

    def start_link(self, href, *, native):
        self.href = href
        self.native = native
        self.label = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        hidden = "hidden" in attrs or tag in {"script", "style", "template"} or (tag == "details" and "open" not in attrs)
        if tag not in self.void_tags and (hidden or tag in self.hidden_tags):
            self.hidden_tags.append(tag)
        if tag == "a":
            self.start_link(attrs.get("href"), native=False)

    def handle_data(self, data):
        if self.href is not None and not self.hidden_tags:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append(("".join(self.label).strip(), self.href, self.native))
            self.href = None
        if self.hidden_tags and self.hidden_tags[-1] == tag:
            self.hidden_tags.pop()

    def require_download(self, url, label_matches, suffix):
        matches = []
        for label, href, native in self.links:
            filename = urlsplit(href).path.rsplit("/", 1)[-1].lower()
            product_file = filename.startswith("wsl-ubuntu-") and filename.endswith(suffix)
            has_label = label_matches(label, href)
            if has_label or product_file or href == url:
                matches.append((href, native and has_label))
        if matches != [(url, True)]:
            raise ValueError(f"Expected one visible Markdown download link to {url}")


def check_homepage(readme, exe_url, zip_url):
    page = HomepageLinks()
    for block in MarkdownIt("gfm-like", {"html": True}).parse(readme):
        if block.type == "html_block":
            page.feed(block.content)
        for token in block.children or ():
            if token.type == "html_inline":
                page.feed(token.content)
            elif token.type == "link_open":
                page.start_link(token.attrGet("href"), native=token.info != "auto")
            elif token.type == "link_close":
                page.handle_endtag("a")
            elif token.type in {"text", "code_inline"}:
                page.handle_data(token.content)
            elif token.type in {"softbreak", "hardbreak"}:
                page.handle_data(" ")
            # An image token's children describe its alt text, not a visible label.
    page.close()

    def is_zip_download(label, href):
        return "ZIP" in label.upper() and ("下载" in label or href.startswith(("http://", "https://")))

    page.require_download(exe_url, lambda label, _: label == "下载 Windows 安装器", "-setup.exe")
    page.require_download(zip_url, is_zip_download, "-windows.zip")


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


def latest_release(repo):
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
    return release


def main(*, homepage_only=False):
    repo = "Jinmy414/WSL-Ubuntu"
    if homepage_only:
        # PRs can prepare a documented version before its public assets exist.
        changelog = Path("CHANGELOG.md").read_text(encoding="utf-8")
        heading = re.search(r"^## (\d+\.\d+\.\d+)[ \t]*$", changelog, re.MULTILINE)
        if not heading:
            raise ValueError("Missing release version heading in CHANGELOG.md")
        tag = "v" + heading[1]
    else:
        repo = os.environ.get("GITHUB_REPOSITORY", repo)
        release = latest_release(repo)
        tag = release["tag_name"]
    base_url = f"https://github.com/{repo}/releases/download/{tag}/"
    exe = f"WSL-Ubuntu-{tag[1:]}-Setup.exe"
    archive = f"WSL-Ubuntu-{tag[1:]}-windows.zip"
    check_homepage(Path("README.md").read_text(encoding="utf-8"), base_url + exe, base_url + archive)
    if homepage_only:
        return
    pinned = read_pinned_digests(Path("checksums") / tag, (exe, archive))
    assets = {asset["name"]: asset for asset in release["assets"]}
    if len(assets) != len(release["assets"]):
        raise ValueError(f"Duplicate asset name in release {tag}")
    for name, expected_digest in pinned.items():
        verify_file(assets, base_url, name, expected_digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--homepage-only", action="store_true", help="Check the homepage against the changelog offline")
    main(homepage_only=parser.parse_args().homepage_only)
