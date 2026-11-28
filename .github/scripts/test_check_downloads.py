"""Offline regression tests for the homepage and public release checksums."""

import hashlib
import importlib.util
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("check_downloads", Path(__file__).with_name("check-downloads.py"))
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

EXE = "WSL-Ubuntu-9.8.7-Setup.exe"
ZIP = "WSL-Ubuntu-9.8.7-windows.zip"
BASE_URL = "https://github.com/Jinmy414/WSL-Ubuntu/releases/download/v9.8.7/"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class HomepageDownloadTests(unittest.TestCase):
    exe_url = BASE_URL + EXE
    zip_url = BASE_URL + ZIP
    installer = f"[下载 Windows 安装器]({exe_url})"
    archive = f"[下载 Windows ZIP]({zip_url})"

    def check(self, *sections):
        checker.check_homepage("\n\n".join(sections), self.exe_url, self.zip_url)

    def test_visible_text_links_in_prose_and_table(self):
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

    def test_image_buttons_cannot_replace_the_text_link(self):
        html_button = f'<a href="{self.exe_url}"><img src="docs/download-windows.svg" alt="下载 Windows 安装器"></a>'
        cases = (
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


class DownloadVerificationTests(unittest.TestCase):
    def verify(self, name, payload, pin, *, sidecar=None, metadata_overrides=None):
        checksum_name = name + ".sha256"
        if sidecar is None:
            sidecar = f"{digest(payload)}  {name}\n".encode("ascii")
        files = {name: payload, checksum_name: sidecar}
        assets = {
            filename: {
                "name": filename, "state": "uploaded", "size": len(data),
                "browser_download_url": BASE_URL + filename, "digest": "sha256:" + digest(data),
            }
            for filename, data in files.items()
        }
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
