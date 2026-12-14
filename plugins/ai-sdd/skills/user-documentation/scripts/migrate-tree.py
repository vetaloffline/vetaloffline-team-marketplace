#!/usr/bin/env python3
"""Move a user guide from the flat layout (plugin < 2.0) into the folder tree (references/layout.md).

Usage:
    migrate-tree.py <target-dir> [--map <old-slug>=<feature>/<case>/<variant> ...] [--dry-run]

For every flow of `.docgen/flows-manifest.json` whose `out_file` is still a flat `Flow - <Title>.md`:

    Flow - <Title>.md                    -> <feature>/<case>/<variant>/guide.md   (H1 becomes '# <title>')
    screenshots/<old-slug>/NN-*.png      -> <feature>/<case>/<variant>/screenshots/NN-*.png
    screencasts/<old-slug>.webm          -> <feature>/<case>/<variant>/video.webm
    .docgen/journals/<old-slug>.jsonl    -> .docgen/journals/<feature>/<case>/<variant>.jsonl

The new path is `--map` when given, else `<last segment of the flow's feature>/<old-slug>/basic`
(`general/<old-slug>/basic` for a flow without a feature). Inside every guide the embeds and the
links to other guides are rewritten to the new places (markdown: relative to the guide; wikilinks:
from the vault root). The manifest entry gets the new slug, paths, `feature_dir`, `case`, `variant`
and the manifest `layout: "tree"`.

It never deletes a document and never writes prose: the README pages (index, feature, case) are
written afterwards by the skill from templates/, and the old `<Product> - User Guide.md` stays until
then — its text is the source of the new index. Journals keep their content: a `screenshot` record
names a file inside the flow's screenshots folder, wherever that folder is. Exit 1 when a destination
already exists or a new name is not lowercase ASCII kebab-case; nothing is moved then.
"""

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
OS_LITTER = {".DS_Store", "Thumbs.db", "desktop.ini"}


def vault_root(start: Path):
    for p in [start, *start.parents]:
        if (p / ".obsidian").is_dir():
            return p
    return None


def plan(target: Path, manifest: dict, mapping: dict):
    moves, renames, problems = [], {}, []
    for fl in manifest.get("flows", []):
        out = fl.get("out_file", "")
        if out.endswith("/guide.md"):
            continue  # already in the tree
        old = fl["slug"]
        if old in mapping:
            new = mapping[old]
        else:
            feature = (fl.get("feature") or "").rstrip("/").split("/")[-1] or "general"
            new = f"{feature}/{old}/basic"
        parts = new.split("/")
        if len(parts) != 3 or not all(NAME_RE.match(p) for p in parts):
            problems.append(f"{old}: new path {new!r} is not <feature>/<case>/<variant> in kebab-case")
            continue
        renames[old] = (new, fl)
        pairs = [(target / out, target / new / "guide.md"),
                 (target / "screenshots" / old, target / new / "screenshots"),
                 (target / "screencasts" / f"{old}.webm", target / new / "video.webm"),
                 (target / ".docgen" / "journals" / f"{old}.jsonl", target / ".docgen" / "journals" / f"{new}.jsonl")]
        for src, dst in pairs:
            if not src.exists():
                continue
            if dst.exists():
                problems.append(f"{old}: destination exists: {dst.relative_to(target)}")
            moves.append((src, dst))
    return moves, renames, problems


def rewrite_guide(text: str, new: str, fl: dict, renames: dict, target: Path, vault):
    old = fl["slug"]
    title = fl.get("title") or ""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.strip():
            if ln.startswith("# Flow - "):
                lines[i] = f"# {title or ln[len('# Flow - '):].strip()}"
            break
    text = "\n".join(lines)
    guide_dir = target / new
    vpre = f"{target.relative_to(vault)}/" if vault and target != vault else ""
    vpre = "" if vpre == "./" else vpre

    # embeds of this flow's own files
    text = text.replace(f"](screenshots/{old}/", "](screenshots/")
    text = text.replace(f"](<screenshots/{old}/", "](<screenshots/")
    text = text.replace(f"](screencasts/{old}.webm)", "](video.webm)")
    text = text.replace(f"](<screencasts/{old}.webm>)", "](video.webm)")
    text = text.replace(f"![[screenshots/{old}/", f"![[{vpre}{new}/screenshots/")
    text = text.replace(f"![[screencasts/{old}.webm]]", f"![[{vpre}{new}/video.webm]]")

    # links to other flow docs, by their old file name
    by_title = {}
    for o, (n, ofl) in renames.items():
        stem = Path(ofl["out_file"]).stem
        by_title[stem] = (n, ofl.get("title") or stem[len("Flow - "):])

    def md_link(m):
        label, dest = m.group(1), m.group(2).replace("%20", " ")
        stem = Path(dest).stem
        if stem not in by_title:
            return m.group(0)
        n, _ = by_title[stem]
        rel = os.path.relpath(target / n / "guide.md", guide_dir)
        return f"[{label}]({rel})"

    text = re.sub(r"(?<!!)\[([^\]]+)\]\(<?(Flow[^)>]*?\.md)>?\)", md_link, text)

    def wiki_link(m):
        stem = m.group(1).strip()
        if stem not in by_title:
            return m.group(0)
        n, t = by_title[stem]
        return f"[[{vpre}{n}/guide|{m.group(2) or t}]]"

    text = re.sub(r"(?<!!)\[\[(Flow - [^\]|#]+?)(?:\|([^\]]*))?\]\]", wiki_link, text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--map", action="append", default=[], help="<old-slug>=<feature>/<case>/<variant>")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    target = Path(a.target).resolve()
    mf = target / ".docgen" / "flows-manifest.json"
    if not mf.is_file():
        print(f"ERROR: no {mf}: nothing tells which guide is which flow")
        return 1
    manifest = json.loads(mf.read_text(encoding="utf-8"))
    mapping = {}
    for item in a.map:
        if "=" not in item:
            print(f"ERROR: --map {item!r}: expected <old-slug>=<feature>/<case>/<variant>")
            return 1
        k, v = item.split("=", 1)
        mapping[k.strip()] = v.strip().strip("/")

    moves, renames, problems = plan(target, manifest, mapping)
    if problems:
        for p in problems:
            print(f"ERROR: {p}")
        print("nothing moved")
        return 1
    if not renames:
        print("already in the tree layout: nothing to do")
        return 0

    for src, dst in moves:
        print(f"{'would move' if a.dry_run else 'move'}  {src.relative_to(target)}  ->  {dst.relative_to(target)}")
    if a.dry_run:
        return 0

    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    for d in ("screenshots", "screencasts"):
        p = target / d
        if p.is_dir() and all(f.name in OS_LITTER for f in p.iterdir()):
            shutil.rmtree(p)  # holds only file-manager litter (.DS_Store) once the flows moved out

    vault = vault_root(target)
    for old, (new, fl) in renames.items():
        g = target / new / "guide.md"
        if g.is_file():
            g.write_text(rewrite_guide(g.read_text(encoding="utf-8"), new, fl, renames, target, vault),
                         encoding="utf-8")
    for old, (new, fl) in renames.items():
        feature_dir, case, variant = new.split("/")
        fl.update({
            "slug": new, "feature_dir": feature_dir, "case": case, "variant": variant,
            "out_file": f"{new}/guide.md", "screenshots_dir": f"{new}/screenshots",
            "video_file": f"{new}/video.webm", "journal": f".docgen/journals/{new}.jsonl",
        })
    manifest["layout"] = "tree"
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"moved {len(renames)} flow(s). Next: write README.md for the index, every feature and every case "
          "(templates/), then delete the old '* - User Guide.md' and run validate-docs.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
