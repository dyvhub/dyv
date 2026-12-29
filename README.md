# DYV

DYV is a command-line tool for working with Git repositories. Developers and coding agents can review changes, stage files, commit, push and inspect history in the same checkout. You can keep your existing Git remote.

**Preview status** — Public downloads are pending. This repository contains documentation, offline verification tools and the [issue tracker](https://github.com/dyvhub/dyv/issues). It does not contain the CLI source. Official downloads and checksums will appear in [Releases](https://github.com/dyvhub/dyv/releases).

## Installation

| Platform | Planned distribution | Current availability |
| --- | --- | --- |
| macOS | Homebrew and portable archive | Private testing |
| Linux | Debian package and portable archive | Private testing |
| Windows | WinGet and portable ZIP | Pending Windows testing |

Already have a preview build? [Verify the archive or test an installation](distribution/README.md) without connecting to a hosting service.

## Try a local commit

With DYV on your path, start in your home directory and choose an unused project name. Replace the example author details with your own. They apply to this repository.

```sh
cd "$HOME" || exit 1
mkdir dyv-example && cd "$HOME/dyv-example" || exit 1
dyv init -b main
dyv config user.name "Example Developer"
dyv config user.email "dev@example.com"
printf 'Hello from DYV\n' > hello.txt
dyv status
dyv add hello.txt
dyv diff --staged
dyv commit --staged -m "Add greeting"
dyv log -n 5
```

In an existing repository, start with `dyv status` and `dyv diff`. DYV shares the repository and staging area with Git. Review the entire staged diff before committing. Run `dyv <command> --help` for supported flags.

## For coding agents

| Task | Command |
| --- | --- |
| Read the repository state, including staged and untracked files | `dyv status --json` |
| Check if the working tree is clean | `dyv status --json --filter '.clean'` |
| Read five recent commits | `dyv log -n 5 --json` |
| Print the agent workflow guide | `dyv skill` |

Check the process exit code before parsing output. A successful status command can return `false` when files have changed.

## Feedback

[Report an issue](https://github.com/dyvhub/dyv/issues/new) with the DYV version, operating system, CPU architecture, installation method and a minimal example. Remove private paths, repository content and credentials before posting.

DYV includes work from [Grit](https://github.com/gitbutlerapp/grit). See the [Grit license notice](distribution/LICENSE-Grit).
