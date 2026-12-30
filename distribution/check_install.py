"""Check an installed DYV against a disposable remote without Git or a network."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def check(binary, version=None):
    executable = Path(binary).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="dyv-install-") as directory:
        root = Path(directory).resolve()
        home, empty = root / "home", root / "empty"
        home.mkdir()
        empty.mkdir()
        env = dict(HOME=str(home), USERPROFILE=str(home), PATH=str(empty),
                   TMPDIR=str(root), TEMP=str(root), TMP=str(root),
                   GIT_CEILING_DIRECTORIES=str(root), GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
                   GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
                   GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        if os.name == "nt":
            env["SystemRoot"] = os.environ["SystemRoot"]

        def run(*args, cwd=root):
            return subprocess.check_output([executable, *args], env=env, cwd=cwd, text=True, encoding="utf-8",
                                           stdin=subprocess.DEVNULL, timeout=90).strip()

        reported = run("--version")
        if not reported.startswith("dyv ") or (version and reported != "dyv " + version):
            raise RuntimeError("Unexpected DYV version")
        repo, remote, clone = root / "project", root / "remote.git", root / "copy"
        run("init", "-b", "main", repo)
        run("init", "--bare", "-b", "main", remote)
        run("remote", "add", "origin", remote, cwd=repo)
        content = b"Hello from DYV\n"
        (repo / "hello.txt").write_bytes(content)
        run("add", "hello.txt", cwd=repo)
        run("commit", "--staged", "-m", "First commit", cwd=repo)
        run("push", "origin", "main", cwd=repo)
        run("clone", remote, clone)
        if (clone / "hello.txt").read_bytes() != content:
            raise RuntimeError("Initial clone content mismatch")
        content += b"Second revision\n"
        (repo / "hello.txt").write_bytes(content)
        run("add", "hello.txt", cwd=repo)
        run("commit", "--staged", "-m", "Second commit", cwd=repo)
        run("push", "origin", "main", cwd=repo)
        run("pull", "origin", "main", cwd=clone)
        for path in (repo, clone):
            run("fsck", cwd=path)
        tip = run("resolve", "HEAD", cwd=repo)
        if not tip or tip != run("resolve", "HEAD", cwd=clone) or (clone / "hello.txt").read_bytes() != content:
            raise RuntimeError("Clone does not match the original commit")
        return {"version": reported, "local_push": True, "clone": True, "pull": True, "fsck": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="?", default=shutil.which("dyv"))
    parser.add_argument("--version")
    args = parser.parse_args()
    if not args.binary:
        parser.error("Pass the path to an installed dyv executable")
    print(json.dumps(check(args.binary, args.version)))
