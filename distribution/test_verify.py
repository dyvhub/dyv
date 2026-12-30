"""Inert package fixtures. No network or DYV installation required."""
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

from verify import verify, check_target


def fixture(system, cpu):
    arm = cpu == "arm64"
    if system == "macos":
        return (bytes.fromhex("cffaedfe") + (0x100000C if arm else 0x1000007).to_bytes(4, "little")
                + bytes(4) + bytes([2]) + bytes(19))
    if system == "linux":
        return bytes.fromhex("7f454c46020101") + bytes(9) + bytes([3, 0, 183 if arm else 62]) + bytes(45)
    return (b"MZ" + bytes(58) + bytes.fromhex("4000000050450000") +
            bytes.fromhex("64aa" if arm else "6486") + bytes(16) + bytes.fromhex("02000b02"))


class Archives(unittest.TestCase):
    def test_target_rejection(self):
        for system in ("macos", "linux", "windows"):
            for cpu in ("x64", "arm64"):
                exe = fixture(system, cpu)
                self.assertRaises(ValueError, check_target, exe, system, "x64" if cpu == "arm64" else "arm64")
                self.assertRaises(ValueError, check_target, exe[:12], system, cpu)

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
                    binary = fixture(system, cpu)
                    notice = Path(__file__).with_name("LICENSE-Grit").read_bytes()
                    suffix = "zip" if win else "tar.gz"
                    path = root / f"dyv-0.6.0-{system}-{cpu}.{suffix}"
                    for fault in ("extra", "notice", "wrong-cpu", "mode", None):
                        if win and fault == "mode":
                            continue
                        names = [exe, "LICENSE-Grit"] + (["../unexpected"] if fault == "extra" else [])
                        def member(name):
                            if name == exe:
                                if fault == "wrong-cpu":
                                    return fixture(system, "x64" if cpu == "arm64" else "arm64")
                                return binary
                            return b"wrong" if fault == "notice" else notice
                        if win:
                            with zipfile.ZipFile(path, "w") as out:
                                for name in names:
                                    out.writestr(name, member(name))
                        else:
                            with tarfile.open(path, "w:gz") as out:
                                for name in names:
                                    entry = tarfile.TarInfo(name)
                                    entry.size = len(member(name))
                                    entry.mode = 0o755 if name == exe and fault != "mode" else 0o644
                                    out.addfile(entry, io.BytesIO(member(name)))
                        digest = hashlib.sha256(path.read_bytes()).hexdigest()
                        if fault:
                            self.assertRaises(ValueError, verify, path, digest, dest)
                            self.assertFalse(dest.exists())
                    self.assertRaises(ValueError, verify, path, "0"*64, dest)
                    self.assertFalse(dest.exists())
                    self.assertEqual(verify(path, digest, dest)["cpu"], cpu)
                    self.assertEqual((dest / exe).read_bytes(), binary)
                    self.assertEqual((dest / "LICENSE-Grit").read_bytes(), notice)
                    self.assertRaises(FileExistsError, verify, path, digest, dest)
                    self.assertFalse((root / "unexpected").exists())


if __name__ == "__main__":
    unittest.main()
