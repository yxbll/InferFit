"""Local checks for parallel guides and packaged Windows entry points."""
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import GUIDES, LANGUAGES, NAME, ROOT, public_files


class Layout(unittest.TestCase):
    def test_pairs(self):
        expected = {f"{stem}.md" for stem in ("README", *GUIDES)}
        manifest = set(public_files())
        for lang in LANGUAGES:
            pages = {p.name for p in (ROOT / "docs" / lang).glob("*.md")}
            self.assertEqual(expected, pages)
            for page in expected:
                self.assertIn(f"docs/{lang}/{page}", manifest)

    def test_navigation_and_commands(self):
        for stem in ("README", *GUIDES):
            blocks = []
            for lang, other in (("en", "zh-CN"), ("zh-CN", "en")):
                base = ROOT / "docs" / lang
                text = (base / f"{stem}.md").read_text(encoding="utf-8")
                self.assertIn(f"](../{other}/{stem}.md)", text)
                if stem != "README":
                    self.assertIn(f"]({stem}.md)", (base / "README.md").read_text(encoding="utf-8"))
                self.assertEqual(text.count("```") % 2, 0)
                blocks.append(re.findall(r"```[^\n]*\n(.*?)```", text, re.DOTALL))
            self.assertEqual(*blocks, stem)

    def test_relative_links(self):
        names = public_files()
        for name in names:
            if name.endswith(".md"):
                path = ROOT / name
                for href in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                    if "://" not in href:
                        dest = (path.parent / href.split("#")[0]).resolve()
                        self.assertTrue(dest.is_relative_to(ROOT) and dest.exists(), (name, href))

    def test_windows_launchers(self):
        modes = {"CPU":"cpu", "Run":"auto", "Memory":"memory", "Tune":"tune", "Experts":"experts"}
        for name, cmd in (("Studio","studio"),("InferFit","desktop"),("Local","local")):
            rel=f"windows/launchers/{name}.cmd"
            self.assertIn(rel,public_files())
            self.assertIn(cmd,(ROOT/rel).read_text(encoding="ascii"))
        for name, mode in modes.items():
            rel = f"windows/launchers/{name}.cmd"
            self.assertIn(rel, public_files())
            self.assertIn(f"remote {mode} --profile", (ROOT / rel).read_text(encoding="ascii"))

    def test_runtime_layout(self):
        import subprocess
        import sys
        import shutil
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            for rel in public_files():
                (work / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, work / rel)
            subprocess.run([sys.executable, "-X", "utf8", "build.py"], cwd=work,
                           check=True, stdout=subprocess.PIPE)
            with ZipFile(work / "dist" / f"{NAME}.zip") as z:
                self.assertEqual(len(z.namelist()), len(set(z.namelist())))
                self.assertEqual(z.read("README.txt"), z.read("README.zh-CN.txt"))
                for lang in LANGUAGES:
                    self.assertIn(f"docs/{lang}/README.md", z.namelist())
                    self.assertIn(f"README.{lang}.txt", z.namelist())
                for mode in ("CPU", "Experts", "Run", "Tune", "Memory", "Local", "InferFit","Studio"):
                    self.assertIn(f"{mode}.cmd", z.namelist())
                self.assertFalse(any(n.startswith(("private/", "archive/")) for n in z.namelist()))
                self.assertFalse(any(".local." in n for n in z.namelist()))

    def test_screenshot_pairs(self):
        import struct
        manifest = set(public_files())
        for lang, readme in (("en", "README.md"), ("zh-CN", "README.zh-CN.md")):
            body = (ROOT / readme).read_text(encoding="utf-8")
            for page in ("monitor", "history", "custom", "provider"):
                filename = f"docs/images/{page}-{lang}.png"
                self.assertIn(filename, manifest)
                self.assertIn(f"]({filename})", body)
                data = (ROOT / filename).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                offset = 8
                while offset < len(data):
                    size, tag = struct.unpack_from(">I4s", data, offset)
                    self.assertNotIn(tag, (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"), filename)
                    offset += 12 + size
                    if tag == b"IEND":
                        break
                self.assertEqual(offset, len(data), filename)
                self.assertEqual(data[-8:-4], b"IEND")

    def test_manifest_rejects_local_files(self):
        from unittest.mock import patch
        with TemporaryDirectory() as tmp, patch("build.ROOT", Path(tmp).resolve()):
            root = Path(tmp)
            for name in ("docs/private/test.md", "config/profile.local.json", "config/profile.json",
                         "tests/run.jsonl", "docs/.env", "tools/session.zip", "windows/id.key"):
                with self.subTest(name=name):
                    file = root / name
                    file.parent.mkdir(exist_ok=True, parents=True)
                    file.touch()
                    (root / "public-files.txt").write_text(name + "\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        public_files()
