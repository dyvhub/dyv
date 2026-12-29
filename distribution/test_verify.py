"""Inert package fixtures. No network or DYV installation required."""
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

from verify import verify


class Archives(unittest.TestCase):
    def test_link_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dest = root / "result"
            unix = root / "dyv-0.6.0-linux-x64.tar.gz"
            with tarfile.open(unix, "w:gz") as out:
                entry = tarfile.TarInfo("dyv")
                entry.type = tarfile.SYMTYPE
                entry.linkname = "LICENSE-Grit"
                out.addfile(entry)
                notice = tarfile.TarInfo("LICENSE-Grit")
                notice.size = 1
                out.addfile(notice, io.BytesIO(b"x"))
            win = root / "dyv-0.6.0-windows-x64.zip"
            with zipfile.ZipFile(win, "w") as out:
                entry = zipfile.ZipInfo("dyv.exe")
                entry.create_system = 3
                entry.external_attr = 0o120777 << 16
                out.writestr(entry, b"LICENSE-Grit")
                out.writestr("LICENSE-Grit", b"x")
            for path in (unix, win):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertRaises(ValueError, verify, path, digest, dest)
                self.assertFalse(dest.exists())

    def test_formats(self):
        for system in ("macos", "linux", "windows"):
            for cpu in ("arm64", "x64"):
                with self.subTest(system=system, cpu=cpu), tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    dest = root / "install"
                    win = system == "windows"
                    exe = "dyv.exe" if win else "dyv"
                    suffix = "zip" if win else "tar.gz"
                    path = root / f"dyv-0.6.0-{system}-{cpu}.{suffix}"
                    for extra in [True, False]:
                        names = [exe, "LICENSE-Grit"] + (["../unexpected"] if extra else [])
                        if win:
                            with zipfile.ZipFile(path, "w") as out:
                                for name in names:
                                    out.writestr(name, b"fixture")
                        else:
                            with tarfile.open(path, "w:gz") as out:
                                for name in names:
                                    entry = tarfile.TarInfo(name)
                                    entry.size = 7
                                    out.addfile(entry, io.BytesIO(b"fixture"))
                        digest = hashlib.sha256(path.read_bytes()).hexdigest()
                        if extra:
                            self.assertRaises(ValueError, verify, path, digest, dest)
                            self.assertFalse(dest.exists())
                    self.assertRaises(ValueError, verify, path, "0"*64, dest)
                    self.assertFalse(dest.exists())
                    self.assertEqual(verify(path, digest, dest)["cpu"], cpu)
                    self.assertEqual((dest / exe).read_bytes(), b"fixture")
                    self.assertEqual((dest / "LICENSE-Grit").read_bytes(), b"fixture")
                    self.assertRaises(FileExistsError, verify, path, digest, dest)
                    self.assertFalse((root / "unexpected").exists())


if __name__ == "__main__":
    unittest.main()
