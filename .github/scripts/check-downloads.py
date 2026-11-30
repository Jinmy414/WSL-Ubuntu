"""Check the public download paths after publishing the repository homepage."""

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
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
        self.installer_button = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        hidden = "hidden" in attrs or tag in {"script", "style", "template"} or (tag == "details" and "open" not in attrs)
        if tag not in self.void_tags and (hidden or tag in self.hidden_tags):
            self.hidden_tags.append(tag)
        if tag == "a":
            self.start_link(attrs.get("href"), native=False)
        elif (tag == "img" and self.href and not hidden and not self.hidden_tags
              and attrs.get("src") == "docs/download-windows.svg"
              and attrs.get("alt") == "下载 Windows 安装器"):
            self.installer_button = True
            self.handle_data(attrs["alt"])

    def handle_data(self, data):
        if self.href is not None and not self.hidden_tags:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append(("".join(self.label).strip(), self.href, self.native, self.installer_button))
            self.href = None
        if self.hidden_tags and self.hidden_tags[-1] == tag:
            self.hidden_tags.pop()

    def require_download(self, url, label_matches, suffix, *, require_button=False):
        matches = []
        for label, href, native, button in self.links:
            filename = urlsplit(href).path.rsplit("/", 1)[-1].lower()
            product_file = filename.startswith("wsl-ubuntu-") and filename.endswith(suffix)
            has_label = label_matches(label, href)
            if has_label or product_file or href == url:
                matches.append((href, native and has_label and (button or not require_button)))
        if matches != [(url, True)]:
            kind = "installer button" if require_button else "download link"
            raise ValueError(f"Expected one visible Markdown {kind} to {url}")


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

    page.require_download(exe_url, lambda label, _: label == "下载 Windows 安装器", "-setup.exe", require_button=True)
    page.require_download(zip_url, is_zip_download, "-windows.zip")


def parse_checksum(contents, name, source):
    record = re.fullmatch(rb"([0-9a-f]{64})[ \t]+(\S+)(?:\r?\n)?", contents)
    if not record or record[2] != name.encode("ascii"):
        raise ValueError(f"Expected a single SHA-256 and the filename {name} in {source}")
    return record[1].decode("ascii")


def read_pinned_digests(directory, names):
    expected_files = {name + ".sha256" for name in names}
    if directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError(f"Expected a regular checksum directory: {directory}")
    if not directory.is_dir() or {path.name for path in directory.iterdir()} != expected_files:
        raise ValueError(f"Expected exactly these Git checksum records in {directory}: {sorted(expected_files)}")

    digests = {}
    for name in names:
        path = directory / (name + ".sha256")
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular Git checksum record: {path}")
        digests[name] = parse_checksum(path.read_bytes(), name, path)
    return digests


def release_digests(remote, tag, names):
    directory = f"checksums/{tag}"
    with tempfile.TemporaryDirectory() as scratch:
        # Fetch only the published ref. Do not use this checkout's tags, credentials or Git config.
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("GIT_") and key not in {"GITHUB_TOKEN", "GH_TOKEN", "SSH_ASKPASS"}}
        env.update(HOME=scratch, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")

        def git(repository, *args):
            return subprocess.check_output(["git", "-C", repository, *args], env=env, timeout=60)

        git(scratch, "init", "--bare", "--quiet", "--template=")
        git(scratch, "fetch", "--quiet", "--depth=1", "--no-tags", "--no-recurse-submodules", remote, f"refs/tags/{tag}")

        def checksum_tree(repository, ref):
            entry = git(repository, "ls-tree", f"{ref}^{{commit}}", "--", directory)
            if not entry.startswith(b"040000 tree "):
                raise ValueError(f"Missing regular Git directory {directory} in {ref}")
            return entry.split()[2].decode("ascii")

        tree = checksum_tree(scratch, "FETCH_HEAD")
        if tree != checksum_tree(".", "HEAD"):
            raise ValueError(f"The committed {directory} tree differs from release tag {tag}")

        tagged = {}
        remaining = {(name + ".sha256").encode("ascii"): name for name in names}
        for entry in git(scratch, "ls-tree", "-z", tree).split(b"\0")[:-1]:
            header, filename = entry.split(b"\t", 1)
            mode, kind, oid = header.split()
            name = remaining.pop(filename, None)
            if name is None or mode not in {b"100644", b"100755"} or kind != b"blob":
                raise ValueError(f"Unexpected checksum entry in release tag {tag}: {filename!r}")
            contents = git(scratch, "cat-file", "blob", oid.decode("ascii"))
            tagged[name] = parse_checksum(contents, name, f"{tag}:{directory}/{name}.sha256")
        if remaining:
            raise ValueError(f"Missing checksum records in release tag {tag}: {sorted(remaining.values())}")
    if tagged != read_pinned_digests(Path(directory), names):
        raise ValueError(f"The checked-out checksum records differ from release tag {tag}")
    print(f"Verified {tag} checksum tree {tree} against HEAD and the checkout")
    return tagged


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
    pinned = release_digests(f"https://github.com/{repo}.git", tag, (exe, archive))
    assets = {asset["name"]: asset for asset in release["assets"]}
    if len(assets) != len(release["assets"]):
        raise ValueError(f"Duplicate asset name in release {tag}")
    for name, expected_digest in pinned.items():
        verify_file(assets, base_url, name, expected_digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--homepage-only", action="store_true", help="Check the homepage against the changelog offline")
    main(homepage_only=parser.parse_args().homepage_only)
