"""Offline regression tests for the homepage and public release checksums."""

from contextlib import chdir
import hashlib
import importlib.util
from io import BytesIO
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("check_downloads", Path(__file__).with_name("check-downloads.py"))
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

EXE = "WSL-Ubuntu-9.8.7-Setup.exe"
ZIP = "WSL-Ubuntu-9.8.7-windows.zip"
BASE_URL = "https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v9.8.7/"
BUTTON = '<img src="docs/download-windows.svg" width="195" height="36" align="middle" alt="下载 Windows 安装器">'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class HomepageDownloadTests(unittest.TestCase):
    exe_url = BASE_URL + EXE
    zip_url = BASE_URL + ZIP
    installer = f"[{BUTTON}]({exe_url})"
    archive = f"[下载 Windows ZIP]({zip_url})"

    def check(self, *sections):
        checker.check_homepage("\n\n".join(sections), self.exe_url, self.zip_url)

    def test_installer_button_and_zip_link_in_table(self):
        table = f"| 安装方式 | 下载 |\n| --- | --- |\n| 手动安装 | {self.archive} |"
        self.check(f"**{self.installer}** · [ZIP 安装指南](docs/installation.md)", table)

    def test_missing_or_misdirected_entry(self):
        cases = {
            "missing installer": (self.archive,),
            "missing ZIP": (self.installer,),
            "installer points to ZIP": (self.installer.replace(self.exe_url, self.zip_url), self.archive),
            "ZIP points to installer": (self.installer, self.archive.replace(self.zip_url, self.exe_url)),
        }
        for case, sections in cases.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.check(*sections)

    def test_installer_button_requires_the_original_image_and_accessible_label(self):
        html_button = f'<a href="{self.exe_url}"><img src="docs/download-windows.svg" alt="下载 Windows 安装器"></a>'
        cases = (
            (f"[下载 Windows 安装器]({self.exe_url})", self.archive),
            (self.installer.replace("download-windows.svg", "unrelated.svg"), self.archive),
            (self.installer.replace('alt="下载 Windows 安装器"', 'alt=""'), self.archive),
            (self.installer.replace("<img ", "<img hidden "), self.archive),
            (html_button, self.archive),
            (f'<a href="{self.exe_url}">下载 Windows 安装器</a>', self.archive),
            (f'[![下载 Windows 安装器](docs/download-windows.svg)]({self.exe_url})', self.archive),
            ("!" + self.installer, self.archive),
            (self.installer, "!" + self.archive),
            (self.installer, f"<{self.zip_url}>"),
            (f"<span hidden>{self.installer}</span>", self.archive),
        )
        for sections in cases:
            with self.subTest(sections=sections), self.assertRaises(ValueError):
                self.check(*sections)

    def test_comment_and_code_examples_are_not_download_links(self):
        for link, other in ((self.installer, self.archive), (self.archive, self.installer)):
            for template in ("<!--\n{}\n-->", "`{}`", "```markdown\n{}\n```", "    {}"):
                with self.subTest(link=link, template=template):
                    hidden = template.format(link)
                    with self.assertRaises(ValueError):
                        self.check(hidden, other)
                    self.check(hidden, link, other)

    def test_duplicate_target_or_download_label_is_ambiguous(self):
        extra_links = (
            self.installer,
            self.archive,
            f"[备用下载]({self.exe_url})",
            f"[备用下载]({self.zip_url})",
            "[下载 Windows 安装器](https://example.org/other.exe)",
            "[下载备用 ZIP](https://example.org/other.zip)",
            f'<a href="{self.exe_url}"><img src="button.png"></a>',
            self.zip_url,
            f"[旧安装器]({self.exe_url.replace('9.8.7', '9.8.6')})",
        )
        for extra in extra_links:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.check(self.installer, self.archive, extra)


class PinnedDigestsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.pins = {EXE: digest(b"installer"), ZIP: digest(b"archive")}
        for name, value in self.pins.items():
            self.write_pin(name, f"{value}  {name}\n")

    def write_pin(self, name, contents):
        (self.directory / (name + ".sha256")).write_bytes(contents.encode("ascii"))

    def parse(self):
        return checker.read_pinned_digests(self.directory, (EXE, ZIP))

    def test_exact_records_allow_lf_and_crlf(self):
        self.write_pin(ZIP, f"{self.pins[ZIP]}  {ZIP}\r\n")
        self.assertEqual(self.parse(), self.pins)

    def test_missing_pin(self):
        (self.directory / (ZIP + ".sha256")).unlink()
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.parse()

    def test_extra_pin_file(self):
        self.write_pin("unexpected.exe", f"{self.pins[EXE]}  {EXE}\n")
        with self.assertRaises(ValueError):
            self.parse()

    def test_each_pin_must_name_its_own_asset_exactly_once(self):
        record = f"{self.pins[ZIP]}  {ZIP}\n"
        cases = {
            "empty": "",
            "invalid digest": f"oops  {ZIP}\n",
            "wrong asset": f"{self.pins[ZIP]}  {EXE}\n",
            "copy of other pin": f"{self.pins[EXE]}  {EXE}\n",
            "repeated record": record + record,
        }
        for case, contents in cases.items():
            with self.subTest(case=case):
                self.write_pin(ZIP, contents)
                with self.assertRaises(ValueError):
                    self.parse()


def asset_metadata(files):
    return {
        name: {
            "name": name, "state": "uploaded", "size": len(data),
            "browser_download_url": BASE_URL + name, "digest": "sha256:" + digest(data),
        }
        for name, data in files.items()
    }


class ReleaseTagTests(unittest.TestCase):
    tag = "v9.8.7"
    names = (EXE, ZIP)

    def git(self, directory, *args, data=None):
        result = subprocess.run(
            ["git", "-C", str(directory), "-c", "user.name=Release test", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "tag.gpgSign=false", "-c", "core.autocrlf=false", *args],
            input=data, capture_output=True,
        )
        if result.returncode:
            self.fail(f"Git fixture command {args[0]} failed: {result.stderr.decode('utf-8', errors='replace')}")
        return result.stdout.decode("utf-8").strip()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.checkout = Path(temp.name) / "checkout"
        self.remote = Path(temp.name) / "public"
        self.records = Path("checksums") / self.tag
        (self.checkout / self.records).mkdir(parents=True)
        self.files = {EXE: b"installer", ZIP: b"archive"}
        self.write_checkout_pins(self.files)
        readme = f"[{BUTTON}]({BASE_URL + EXE}) · [下载 ZIP]({BASE_URL + ZIP})"
        (self.checkout / "README.md").write_text(readme, encoding="utf-8")
        self.git(self.checkout, "init", "-q", "-b", "main")
        self.git(self.checkout, "add", ".")
        self.git(self.checkout, "commit", "-qm", "Original release records")
        self.git(self.checkout, "clone", "-q", "--no-local", str(self.checkout), str(self.remote))

    def verify_tag(self):
        with chdir(self.checkout):
            return checker.release_digests(str(self.remote), self.tag, self.names)

    def write_checkout_pins(self, payloads):
        for name, data in payloads.items():
            path = self.checkout / self.records / (name + ".sha256")
            path.write_bytes(f"{digest(data)}  {name}\n".encode("ascii"))

    def publish_invalid_records(self):
        self.git(self.remote, "commit", "-qm", "Tag fixture")
        self.git(self.remote, "tag", "-f", self.tag)
        # Match the Git trees but keep the working files valid, so only the tag itself can fail.
        self.git(self.checkout, "fetch", "--no-tags", str(self.remote), "refs/heads/main")
        self.git(self.checkout, "-c", "core.symlinks=false", "switch", "--discard-changes", "--detach", "FETCH_HEAD")
        directory = self.checkout / self.records
        if directory.is_file():  # core.symlinks=false materializes a tagged directory symlink as text.
            directory.unlink()
        directory.mkdir(exist_ok=True)
        self.write_checkout_pins(self.files)

    def test_lightweight_and_annotated_tags(self):
        expected = {name: digest(data) for name, data in self.files.items()}
        for options in ((), ("-a", "-m", "Annotated release")):
            with self.subTest(options=options):
                self.git(self.remote, "tag", "-f", *options, self.tag)
                self.assertEqual(self.verify_tag(), expected)

    def test_local_tag_cannot_stand_in_for_missing_public_tag(self):
        self.git(self.checkout, "tag", self.tag)
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            self.verify_tag()

    def test_tag_requires_both_records(self):
        self.git(self.remote, "rm", str(self.records / (ZIP + ".sha256")))
        self.publish_invalid_records()
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            self.verify_tag()

    def test_malformed_or_misnamed_tag_records(self):
        path = self.records / (EXE + ".sha256")
        for record in (f"not-a-digest  {EXE}", f"{digest(self.files[EXE])}  {ZIP}"):
            with self.subTest(record=record):
                (self.remote / path).write_text(record + "\n", encoding="ascii")
                self.git(self.remote, "add", str(path))
                self.publish_invalid_records()
                with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                    self.verify_tag()

    def stage_symlink(self, path, target):
        # Set the Git entry mode directly so this works without Windows symlink privileges.
        blob = self.git(self.remote, "hash-object", "-w", "--stdin", data=target.encode("ascii"))
        self.git(self.remote, "update-index", "--add", "--cacheinfo", f"120000,{blob},{path.as_posix()}")

    def test_tag_record_must_be_a_regular_blob(self):
        # The blob itself parses as a valid checksum; its tree mode still makes it a link.
        path = self.records / (ZIP + ".sha256")
        self.stage_symlink(path, f"{digest(self.files[ZIP])}  {ZIP}")
        self.publish_invalid_records()
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            self.verify_tag()

    def test_version_directory_must_be_a_tree(self):
        self.git(self.remote, "mv", str(self.records), "alternate")
        self.stage_symlink(self.records, "../alternate")
        self.publish_invalid_records()
        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
            self.verify_tag()

    def test_uncommitted_checkout_pin_differs_from_tag(self):
        self.git(self.remote, "tag", self.tag)
        path = self.checkout / self.records / (EXE + ".sha256")
        path.write_bytes(f"{digest(b'uncommitted installer')}  {EXE}\n".encode("ascii"))
        with self.assertRaises(ValueError):
            self.verify_tag()

    def test_main_and_release_assets_cannot_replace_the_tag(self):
        self.git(self.remote, "tag", self.tag)
        # Redirect only the remote location; main still fetches the tag and verifies the release.
        release_digests = checker.release_digests

        def local_tag(remote, tag, names):
            self.assertEqual(remote.removesuffix(".git"), "https://github.com/Jinmy414/WSL-Ubuntu")
            self.assertEqual(tag, self.tag)
            self.assertCountEqual(names, self.names)
            return release_digests(str(self.remote), tag, names)

        def verify_main(payloads):
            files = dict(payloads)
            for name, data in payloads.items():
                files[name + ".sha256"] = f"{digest(data)}  {name}\n".encode("ascii")
            release = {"tag_name": self.tag, "draft": False, "prerelease": False,
                       "assets": list(asset_metadata(files).values())}
            downloads = {BASE_URL + name: data for name, data in files.items()}
            env = {**os.environ, "GITHUB_REPOSITORY": "Jinmy414/WSL-Ubuntu"}
            with chdir(self.checkout), patch.object(checker.os, "environ", env), \
                    patch.object(checker, "latest_release", return_value=release), \
                    patch.object(checker, "release_digests", side_effect=local_tag), \
                    patch.object(checker, "urlopen", side_effect=lambda url, **_: BytesIO(downloads[url])):
                checker.main()

        verify_main(self.files)
        changed = {EXE: b"replacement installer", ZIP: b"replacement archive"}
        self.write_checkout_pins(changed)
        self.git(self.checkout, "commit", "-qam", "Change main but leave public tag intact")
        with self.assertRaises(ValueError):
            self.verify_tag()
        with self.assertRaises(ValueError):
            verify_main(changed)


class DownloadVerificationTests(unittest.TestCase):
    def verify(self, name, payload, pin, *, sidecar=None, metadata_overrides=None):
        checksum_name = name + ".sha256"
        if sidecar is None:
            sidecar = f"{digest(payload)}  {name}\n".encode("ascii")
        files = {name: payload, checksum_name: sidecar}
        assets = asset_metadata(files)
        for filename, value in (metadata_overrides or {}).items():
            assets[filename]["digest"] = "sha256:" + value

        downloads = {BASE_URL + filename: data for filename, data in files.items()}

        def open_local(url, *, timeout):
            return BytesIO(downloads[url])

        with patch.object(checker, "urlopen", side_effect=open_local):
            checker.verify_file(assets, BASE_URL, name, pin)

    def test_both_artifact_types_match_their_pins(self):
        for name, payload in ((EXE, b"installer"), (ZIP, b"zip archive")):
            with self.subTest(name=name):
                self.verify(name, payload, digest(payload))

    def test_consistent_replacement_cannot_override_repository_pin(self):
        replacement = b"replacement"
        for name in (EXE, ZIP):
            with self.subTest(name=name):
                self.verify(name, replacement, digest(replacement))
                with self.assertRaisesRegex(ValueError, "pinned in Git"):
                    self.verify(name, replacement, digest(b"original"))

    def test_bad_release_metadata_for_either_download(self):
        for filename in (EXE, EXE + ".sha256"):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                self.verify(EXE, b"installer", digest(b"installer"), metadata_overrides={filename: digest(b"other")})

    def test_published_sidecar_must_bind_digest_to_download_name(self):
        for text in (f"{digest(b'wrong')}  {EXE}\n", f"{digest(b'installer')}  {ZIP}\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.verify(EXE, b"installer", digest(b"installer"), sidecar=text.encode("ascii"))


if __name__ == "__main__":
    unittest.main()
