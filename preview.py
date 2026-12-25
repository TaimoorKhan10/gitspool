"""Generate the README chart from the public sample."""
import json
from itertools import combinations
from collections import Counter
from math import sin, cos, pi
from pathlib import Path

rows = json.loads(Path("example.json").read_text())
freq = Counter(p for row in rows for p in row["files"])
files = sorted(freq)
edges = Counter(pair for row in rows for pair in combinations(sorted(row["files"]), 2))
colors = ["#e4f972", "#76d5ff", "#ff9873", "#c499fd", "#77e7b3", "#f9c75e"]
def point(name, r):
    a = 2*pi*files.index(name)/len(files)
    return f"{r*cos(a):.2f},{r*sin(a):.2f}"

parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="490" viewBox="0 0 1120 490" font-family="Arial,sans-serif" fill="#f6f6ef"><title>GitSpool — paths that changed together in 40 Flask commits</title><rect width="1120" height="490" fill="#111214"/><g transform="translate(269 245)">']
for (a,b),count in edges.items():
    parts.append(f'<path d="M{point(a,193)} C{point(a,61)} {point(b,61)} {point(b,193)}" stroke="{colors[files.index(a)//8]}" stroke-width="{1+count*0.55}" stroke-opacity="{min(.9,.18+.1*count)}" fill="none"/>')
for i,name in enumerate(files):
    parts.append(f'<g transform="rotate({360*i/len(files)})" fill="{colors[i//8]}"><circle cx="193" r="4"/><rect x="201" y="-4" width="{7+freq[name]*2.7}" height="8"/></g>')
parts.append('</g><text x="540" y="115" font-size="19" fill="#e4f972" font-family="monospace">GITSPOOL   /   PALLETS/FLASK</text><text x="536" y="199" font-size="65" font-weight="bold" letter-spacing="-3">40 commits.</text><text x="536" y="271" font-size="65" font-weight="bold" letter-spacing="-3">42 files.</text><text x="540" y="333" font-size="22">Which files keep changing together?</text><text x="540" y="409" font-size="21" fill="#e4f972">Play the history ↗</text></svg>')
Path("preview.svg").write_text("\n".join(parts)+"\n",encoding="utf8")
