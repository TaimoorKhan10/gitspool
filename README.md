# GitSpool

Replay a repository’s history in a single offline HTML file. See which files keep changing together, then jump to a commit they shared.

[![A graph of files changed together across 40 Flask commits](preview.svg)](https://gitspool.publicmug1.chatgpt.site/)

**[Play the Flask sample](https://gitspool.publicmug1.chatgpt.site/)** · [Inspect the 40 source records](example.json)

Select `src/flask/app.py`, then `tests/test_basic.py`. They changed together three times in this sample. The player jumps to the last shared commit at or before your position. Use the slider to go back and inspect an earlier one.

## Make your own

Use Git and Python 3.10 or newer. No dependencies, server or API token.

```sh
git clone https://github.com/TaimoorKhan10/gitspool.git
python gitspool/gitspool.py /path/to/repo -o replay.html
```

Open replay.html in a browser. Send that single file to a teammate to share the interactive replay. Use a fresh output filename. The exporter refuses to overwrite existing files.

### Sharing a private project

```sh
python gitspool/gitspool.py /path/to/repo --limit 500 --mask -o masked.html
```

Normal exports include the directory name, paths, dates and commit IDs. Source text, messages, author names and email fields are omitted. Masking replaces paths and the project name, removes dates and substitutes sequence numbers for IDs. Counts and co-change patterns remain visible. Review the output before sharing.

### Run in GitHub Actions

Run this workflow manually to download a masked replay from the run summary. The action requires Git and Python 3.10+ on the runner. It writes a temporary file and returns its path. Only the last step uploads anything. For reproducible builds, replace `@main` with a reviewed commit SHA.

```yaml
name: History replay
on: workflow_dispatch
permissions:
  contents: read
jobs:
  replay:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: TaimoorKhan10/gitspool@main
        id: spool
        with:
          limit: '500'
      - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: history-replay
          path: ${{ steps.spool.outputs.path }}
          retention-days: 1
```

A shallow clone lacks the parents needed to compare its oldest commits. GitSpool skips those boundaries to avoid counting every file as changed. A depth-one checkout has no comparable history and stops without creating a file. Use `fetch-depth: 0` as above or run `git fetch --unshallow` in a local shallow clone.

## How to read it

- Paths sit at fixed positions around the circle. Colors group top-level directories. The outer bars count touches, and white dots mark paths edited in the current frame.
- Each shared commit adds one to the edge between two files. A large formatting commit can connect many unrelated files. This view cannot establish a dependency.
- The timeline shows the number of paths touched per commit on a square-root scale. The graph shows up to 48 most frequently touched paths in the entire selected history, so its layout stays stable as you scrub.
- The local exporter reads the last 300 non-merge commits reachable from HEAD by default. Set a limit from 1 to 5,000. It skips empty commits. Renames count as a deletion and an addition. Only history available locally is included.
- The demo uses a separate sample of 40 public [Flask](https://github.com/pallets/flask) commits and the paths reported by GitHub. It is a snapshot, not the complete history. Click the displayed commit ID to inspect the original change.

## Verify locally

```sh
cd gitspool
python -m unittest -v
python gitspool.py --demo -o sample.html
python preview.py
```
