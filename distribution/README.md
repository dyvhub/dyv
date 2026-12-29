# Check a DYV installation

These optional tools use Python 3.9 or newer and its standard library. They do not download or publish software. The examples assume this repository is in `$HOME/dyv`.

## Verify a portable archive

Obtain the expected SHA-256 from a trusted release record. Computing a checksum from the file you just downloaded provides no independent verification. Wait for an official [release](https://github.com/dyvhub/dyv/releases) if you do not have a trusted checksum.

Set `ARCHIVE` to the absolute path of the original archive and `SHA256` to the expected 64-character digest.

```sh
cd "$HOME/dyv" && python3 distribution/verify.py "$ARCHIVE" "$SHA256"
```

The verifier checks the digest and the expected two-file layout. It prints the version, operating system and CPU from the filename, along with the computed digest. It does not inspect the executable architecture or verify a publisher signature.

To unpack the verified executable and Grit notice, use a new directory. The verifier refuses to reuse an existing directory.

```sh
cd "$HOME/dyv" && python3 distribution/verify.py "$ARCHIVE" "$SHA256" --extract "$HOME/dyv-preview"
```

## Exercise a trusted executable

This step executes the binary. The test sets up a temporary project, commits one file, pushes to a local repository, clones it and checks both repositories with DYV's `fsck`. It compares the commit IDs and file contents before removing the test workspace. The test gives DYV an empty search directory for external tools.

```sh
cd "$HOME/dyv" && python3 distribution/check_install.py "$HOME/dyv-preview/dyv"
```

Omit the path to find DYV on your current PATH. Add `--version X.Y.Z` to require a specific version. Success prints a JSON object and exits with code zero. This check covers local operations only. It does not sign in, test network transfers or confirm support for a particular hosting provider.

## Run the verifier tests

```sh
cd "$HOME/dyv" && python3 -B -m unittest discover -s distribution
```

The tests use dummy files for macOS, Linux and Windows on ARM64 and x64. Passing them checks archive handling only.
