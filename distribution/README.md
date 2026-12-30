# Install and check a DYV preview

These optional tools use Python 3.9 or newer and its standard library. They do not download or publish software. The examples assume this repository is in `$HOME/dyv`.

## Choose a package

There are no public downloads yet. These instructions are for reviewers with an authorized package and a separately supplied checksum. For a portable installation, choose the archive that matches your operating system and processor.

| Platform | Apple Silicon or ARM64 | Intel or AMD x64 |
| --- | --- | --- |
| macOS | `macos-arm64.tar.gz` | `macos-x64.tar.gz` |
| Linux | `linux-arm64.tar.gz` | `linux-x64.tar.gz` |
| Windows | `windows-arm64.zip` | `windows-x64.zip` |

The table shows filename endings. Keep the full name, including the version, such as `dyv-0.6.0-linux-x64.tar.gz`. The portable verifier accepts ZIP and tar.gz archives only. Package manager installation instructions will follow when the official packages are available.

## Verify a portable archive

Obtain the expected SHA-256 from a trusted release record. Computing a checksum from the file you just downloaded provides no independent verification. Wait for an official [release](https://github.com/dyvhub/dyv/releases) if you do not have a trusted checksum.

Set `ARCHIVE` to the absolute path of the original archive and `SHA256` to the expected 64-character digest.

```sh
cd "$HOME/dyv" && python3 distribution/verify.py "$ARCHIVE" "$SHA256"
```

The verifier checks the digest, archive layout, exact Grit notice and executable header (format and CPU). Keep the verifier and its bundled notice together. The reported version comes from the filename. A checksum alone cannot authenticate a publisher. Stop if a check fails or the OS blocks the package.

To unpack the verified executable and Grit notice, use a new directory. The verifier refuses to reuse an existing directory.

```sh
cd "$HOME/dyv" && python3 distribution/verify.py "$ARCHIVE" "$SHA256" --extract "$HOME/dyv-preview"
```

## Exercise a trusted executable

This step executes the binary. The test sets up a temporary project, pushes an initial commit to a local repository, clones it, pushes a second revision, pulls it into the clone and checks both repositories with DYV's `fsck`. It compares the commit IDs and file contents before removing the test workspace. The test gives DYV an empty search directory for external tools.

```sh
cd "$HOME/dyv" && python3 distribution/check_install.py "$HOME/dyv-preview/dyv"
```

On Windows, use PowerShell with Python 3.9 or later. These examples assume the repository is in your profile directory. Set the two environment variables `ARCHIVE` and `SHA256` as described above. Continue only if you trust the publisher. The executable check runs only when verification succeeds.

```powershell
cd "$HOME\dyv" -ErrorAction Stop
py -3 distribution\verify.py "$env:ARCHIVE" "$env:SHA256" --extract "$HOME\dyv-preview"
if ($LASTEXITCODE -eq 0) {
    py -3 distribution\check_install.py "$HOME\dyv-preview\dyv.exe" --version 0.6.0
}
```

For a system installation, use the full path to the executable installed by your package manager. Omit the path to find DYV on your current PATH. Add `--version X.Y.Z` to require a specific version. Success prints a JSON object and exits with code zero. This check covers local operations only. It does not sign in, test network transfers or confirm support for a particular hosting provider.

## Use a verified portable install

The extracted directory is the installation. Keep both files together. To use the command in your current macOS or Linux shell, add the verified folder to your path for this session.

```sh
cd "$HOME/dyv-preview" || exit 1
export PATH="$HOME/dyv-preview:$PATH"
dyv --version
```

On Windows, use a PowerShell session.

```powershell
cd "$HOME\dyv-preview" -ErrorAction Stop
$env:Path = "$HOME\dyv-preview;$env:Path"
dyv --version
```

[Try a local commit](../README.md#try-a-local-commit). Closing the shell clears this temporary path change. To remove the portable installation, delete only its extracted directory. For a newer preview, verify and test it in a different folder before switching paths. Keep the previous working install until you finish checking the new one.

## Run the verifier tests

```sh
cd "$HOME/dyv" && python3 -B -m unittest discover -s distribution
```

The tests use dummy files for macOS, Linux and Windows on ARM64 and x64. Passing them checks archive handling only.
