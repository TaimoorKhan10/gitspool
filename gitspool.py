"""Build a standalone Git history viewer using Python 3.10+ and Git."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def history(repo, limit=300):
    if not 1 <= limit <= 5000:
        raise ValueError("choose 1–5000 commits")
    # Git presents a shallow boundary as a root, assigning every path to it.
    shallow = subprocess.check_output([
        "git", "-C", str(repo), "rev-parse", "--git-path", "shallow"
    ]).decode(errors="surrogateescape").rstrip("\r\n")
    try:
        boundaries = set((Path(repo) / shallow).read_bytes().splitlines())
    except FileNotFoundError:
        boundaries = set()
    raw = subprocess.check_output([
        "git", "-C", str(repo), "log", "--root", "--no-merges", "--no-renames", "--no-color",
        "--no-notes", "--no-show-signature", "--format=format:%x00%H%x00%cs%x00",
        "--name-only", "-z", "-n", str(limit), "HEAD", "--"
    ])
    rows = []
    for record in re.split(rb"\0(?=[a-f0-9]{40,64}\0[0-9]{4}-[0-9]{2}-[0-9]{2}\0)", raw):
        if not record:
            continue
        sha, day, names = record.split(b"\0", 2)
        if sha in boundaries:
            continue
        files = [s.decode("utf-8", "replace") for s in names.removeprefix(b"\n").split(b"\0") if s]
        if files:
            rows.append(dict(id=sha.decode(), day=day.decode(), files=files))
    if boundaries:
        hint = "For full history use git fetch --unshallow or actions/checkout with fetch-depth: 0."
        if not rows:
            raise ValueError("no comparable changes in this shallow checkout. " + hint)
        print("Shallow checkout: boundary commits are excluded. " + hint, file=sys.stderr)
    return rows[::-1]


def model(rows, name, mask=False, demo=False):
    counts = Counter(f for r in rows for f in r["files"])
    if not counts:
        raise ValueError("no changed files in the selected history")
    paths = sorted(sorted(counts, key=lambda f: (-counts[f], f))[:48])
    index = {f: i for i, f in enumerate(paths)}
    frames = []
    for i, row in enumerate(rows, 1):
        frames.append(dict(id=str(i) if mask else row["id"], day="" if mask else row["day"],
                           total=len(row["files"]), nodes=sorted({index[f] for f in row["files"] if f in index})))
    return dict(name="Private project" if mask else name, demo=demo, frames=frames, total=len(counts),
                paths=[f"File {i+1:02}" for i in range(len(paths))] if mask else paths)


def render(data):
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return (ROOT / "player.html").read_text(encoding="utf8").replace("/*DATA*/null", payload, 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", nargs="?", default=".", type=Path)
    p.add_argument("-o", "--output", type=Path, default=Path("gitspool.html"))
    p.add_argument("--limit", type=int, default=300)
    p.add_argument("--mask", action="store_true", help="hide paths, project name, dates and commit IDs")
    p.add_argument("--demo", action="store_true")
    args = p.parse_args()
    try:
        if args.demo:
            rows = json.loads((ROOT / "example.json").read_text(encoding="utf8"))
        else:
            rows = history(args.repo, args.limit)
        data = model(rows, "pallets/flask" if args.demo else args.repo.resolve().name,
                     args.mask, args.demo and not args.mask)
        with args.output.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(render(data))
        print(f"{len(rows)} commits, {data['total']} paths. Saved {args.output}")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
