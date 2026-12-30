"""Verify a DYV portable archive offline, optionally unpacking into a new folder."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import tarfile
import zipfile


# A portable archive contains only a standalone command and the upstream notice.
LIMIT = 256 * 1024 * 1024
NOTICE = 1024 * 1024


def check_target(data, system, cpu):
    """Confirm the executable header, without running any downloaded code."""
    arm = cpu == "arm64"
    if system == "macos":
        valid = (len(data) >= 32 and data[:4] == bytes.fromhex("cffaedfe")
                 and struct.unpack_from("<I", data, 4)[0] == (0x100000C if arm else 0x1000007)
                 and struct.unpack_from("<I", data, 12)[0] == 2)
    elif system == "linux":
        valid = (len(data) >= 64 and data[:7] == bytes.fromhex("7f454c46020101")
                 and data[7] in (0, 3) and struct.unpack_from("<H", data, 16)[0] in (2, 3)
                 and struct.unpack_from("<H", data, 18)[0] == (183 if arm else 62))
    else:
        offset = struct.unpack_from("<I", data, 60)[0] if len(data) >= 64 else 0
        valid = (data.startswith(b"MZ") and 64 <= offset <= len(data) - 26
                 and data[offset:offset+4] == bytes.fromhex("50450000")
                 and struct.unpack_from("<H", data, offset+4)[0] == (0xAA64 if arm else 0x8664)
                 and struct.unpack_from("<H", data, offset+22)[0] & 0x2002 == 2
                 and struct.unpack_from("<H", data, offset+24)[0] == 0x20B)
    if not valid:
        raise ValueError("Executable does not match the named platform")


def verify(path, digest, destination=None):
    match = re.fullmatch(r"dyv-(\d+\.\d+\.\d+)-(macos|linux|windows)-(arm64|x64)\.(tar\.gz|zip)", path.name)
    if not match or not re.fullmatch("[a-fA-F0-9]{64}", digest):
        raise ValueError("Expected a versioned DYV archive and a trusted SHA-256 digest")
    version, system, cpu, extension = match.groups()
    if (system == "windows") != (extension == "zip"):
        raise ValueError("Unexpected archive format")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular archive file")
    if path.stat().st_size > LIMIT:
        raise ValueError("Archive is too large")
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
            if any(not 0 < item.file_size <= limit for item, limit in
                   zip(archive.infolist(), (LIMIT, NOTICE))):
                raise ValueError("Unexpected ZIP member size")
            payload = [archive.read(name) for name in names]
    else:
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
            payload = []
            for expected, limit, mode in zip(names, (LIMIT, NOTICE), (0o755, 0o644)):
                member = archive.next()
                if (member is None or member.name != expected or not member.isfile()
                        or member.mode != mode or not 0 < member.size <= limit):
                    raise ValueError("Unexpected tar contents")
                payload.append(archive.extractfile(member).read())
            if archive.next() is not None:
                raise ValueError("Extra tar contents")
    if not all(payload):
        raise ValueError("Missing executable or notice")
    check_target(payload[0], system, cpu)
    if payload[1] != Path(__file__).with_name("LICENSE-Grit").read_bytes():
        raise ValueError("Unexpected Grit notice")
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
