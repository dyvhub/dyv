"""Verify a DYV portable archive offline, optionally unpacking into a new folder."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import tarfile
import zipfile


def verify(path, digest, destination=None):
    match = re.fullmatch(r"dyv-(\d+\.\d+\.\d+)-(macos|linux|windows)-(arm64|x64)\.(tar\.gz|zip)", path.name)
    if not match or not re.fullmatch("[a-fA-F0-9]{64}", digest):
        raise ValueError("Expected a versioned DYV archive and a trusted SHA-256 digest")
    version, system, cpu, extension = match.groups()
    if (system == "windows") != (extension == "zip"):
        raise ValueError("Unexpected archive format")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular archive file")
    content = path.read_bytes()
    actual = hashlib.sha256(content).hexdigest()
    if actual != digest.lower():
        raise ValueError("Archive checksum mismatch")
    binary = "dyv.exe" if system == "windows" else "dyv"
    names = [binary, "LICENSE-Grit"]
    if system == "windows":
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if archive.namelist() != names or any(
                stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG)
                for item in archive.infolist()
            ):
                raise ValueError("Unexpected ZIP contents")
            payload = [archive.read(name) for name in names]
    else:
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
            if archive.getnames() != names or not all(item.isfile() for item in archive):
                raise ValueError("Unexpected tar contents")
            payload = [archive.extractfile(name).read() for name in names]
    if not all(payload):
        raise ValueError("Missing executable or notice")
    if destination is not None:
        destination.mkdir(mode=0o700)
        for name, data in zip(names, payload):
            with (destination / name).open("xb") as stream:
                stream.write(data)
        (destination / binary).chmod(0o755)
    return dict(version=version, system=system, cpu=cpu, sha256=actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("sha256", help="Trusted SHA-256 for this archive")
    parser.add_argument("--extract", type=Path, help="New directory to create")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.archive, args.sha256, args.extract)))
    except (ValueError, OSError, tarfile.TarError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
