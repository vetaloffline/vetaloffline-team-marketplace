#!/usr/bin/env python3
"""Mechanical gate for user-documentation output (the folder tree of references/layout.md).

Usage:
    validate-docs.py <target-dir> [--embed wikilink|markdown|auto] [--video] [--strict]

The target holds one folder per feature, one per case inside it, one per variant inside that:

    <target>/README.md                                   the index: links every feature
    <target>/<feature>/README.md                         links every case of the feature
    <target>/<feature>/<case>/README.md                  links every variant of the case
    <target>/<feature>/<case>/<variant>/guide.md         the guide
    <target>/<feature>/<case>/<variant>/screenshots/NN-<state>.png
    <target>/<feature>/<case>/<variant>/video.webm       optional
    <target>/.docgen/                                    manifest, journals (checked here only
                                                         as far as the manifest matches the tree)

Every guide is checked against the style-guide invariants (references/determinism.md §4), every
README against the link chain, the whole tree against the layout. Zero dependencies: PNG width is
read straight from the IHDR header. Exit code 1 when any ERROR is found; WARNINGs never fail the
run unless --strict.
"""

import argparse
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PNG_NAME_RE = re.compile(r"^\d{2}-[a-z0-9-]+\.png$")
WIKI_EMBED_RE = re.compile(r"!\[\[([^\]|]+?)(?:\|[^\]]*)?\]\]")
MD_EMBED_RE = re.compile(r"!\[[^\]]*\]\(<?([^)>]+?)>?\)")
WIKI_LINK_RE = re.compile(r"(?<!!)\[\[([^\]|#]+?)(?:[|#][^\]]*)?\]\]")
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(<?([^)>]+?)>?\)")
# The doc is written in the language of the app's UI (style-guide.md), so the Step / State
# heading word is accepted in the languages the style guide lists.
STEP_WORDS = "Step|Крок|Шаг|Schritt|Étape|Paso|Passo|Krok|Pas|Stap|Adım"
STATE_WORDS = "State|Стан|Состояние|Zustand|État|Estado|Stato|Stan|Stav|Toestand|Durum"
STEP_RE = re.compile(rf"^(#{{2,3}}) (?:{STEP_WORDS}) (\d+)[:.]")
STATE_RE = re.compile(rf"^(#{{2,3}}) (?:{STATE_WORDS}) (\d+)[:.]")

GUIDE, VIDEO, SHOTS, README = "guide.md", "video.webm", "screenshots", "README.md"
ROOT_EXTRA = {".docgen", ".gitignore", ".obsidian"}  # allowed at the target root besides features
FLAT_LEFTOVERS = ("Flow - *.md", "* - User Guide.md")
OS_LITTER = {".DS_Store", "Thumbs.db", "desktop.ini"}  # written by file managers; ignored everywhere


def png_width(path: Path):
    try:
        with open(path, "rb") as f:
            head = f.read(24)
    except OSError:
        return None
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big")


def strip_code_fences(lines):
    out, fenced = [], False
    for ln in lines:
        if ln.strip().startswith("```"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else ln)
    return out


def vault_root(start: Path):
    for p in [start, *start.parents]:
        if (p / ".obsidian").is_dir():
            return p
    return None


class Doc:
    def __init__(self, path: Path, target: Path, vault):
        self.path = path
        self.target = target
        self.vault = vault
        self.raw = path.read_text(encoding="utf-8")
        self.lines = strip_code_fences(self.raw.splitlines())
        self.errors = []
        self.warnings = []

    @property
    def name(self):
        return str(self.path.relative_to(self.target))

    def err(self, check, msg):
        self.errors.append((check, msg))

    def warn(self, check, msg):
        self.warnings.append((check, msg))

    def resolve(self, syntax, raw):
        """A markdown path is relative to this doc; a wikilink path starts at the vault root."""
        if syntax == "markdown":
            return (self.path.parent / raw).resolve()
        if self.vault is None:
            return None
        p = (self.vault / raw).resolve()
        if not p.suffix and not p.exists():
            p = p.with_name(p.name + ".md")
        return p

    def embeds(self):
        """(syntax, raw-path) pairs for image/video embeds."""
        found = []
        for ln in self.lines:
            for m in WIKI_EMBED_RE.finditer(ln):
                found.append(("wikilink", m.group(1).strip()))
            for m in MD_EMBED_RE.finditer(ln):
                found.append(("markdown", m.group(1).strip().replace("%20", " ")))
        return found

    def links(self):
        """(syntax, raw-path) pairs for links to other docs (not embeds, not external URLs)."""
        found = []
        for ln in self.lines:
            for m in WIKI_LINK_RE.finditer(ln):
                found.append(("wikilink", m.group(1).strip()))
            for m in MD_LINK_RE.finditer(ln):
                raw = m.group(1).strip().replace("%20", " ").split("#")[0]
                if not raw or "://" in raw or raw.startswith("mailto:"):
                    continue
                found.append(("markdown", raw))
        return found

    def linked_files(self):
        out = set()
        for syntax, raw in self.links():
            p = self.resolve(syntax, raw)
            if p is not None:
                out.add(p)
        return out


def check_frame(doc: Doc, expected_title=None):
    if doc.lines and doc.lines[0].strip() == "---":
        doc.err("no-frontmatter", "file starts with frontmatter fence")
    first = next((ln for ln in doc.lines if ln.strip()), "")
    if not first.startswith("# ") or not first[2:].strip():
        doc.err("h1", f"first line is {first.strip()!r}, expected '# <title>'")
    elif expected_title is not None and first.strip() != f"# {expected_title}":
        doc.err("h1-title", f"H1 is {first.strip()!r}, the manifest's title is {expected_title!r}")
    h2_idx = [i for i, ln in enumerate(doc.lines) if ln.startswith("## ")]
    for a, b in zip(h2_idx, h2_idx[1:]):
        if not any(doc.lines[i].strip() == "---" for i in range(a + 1, b)):
            doc.err("hr-separators", f"no '---' between '{doc.lines[a].strip()}' and '{doc.lines[b].strip()}'")
    if "> [!" in doc.raw:
        doc.err("no-obsidian-callouts", "uses '> [!...]' callout; use '> **Note:**'")


def check_numbering(doc: Doc):
    h2_steps, h3_groups, states = [], {}, []
    cur_h2 = None
    for ln in doc.lines:
        if ln.startswith("## "):
            cur_h2 = ln
        m = STEP_RE.match(ln)
        if m:
            if m.group(1) == "##":
                h2_steps.append(int(m.group(2)))
            else:
                h3_groups.setdefault(cur_h2, []).append(int(m.group(2)))
        m = STATE_RE.match(ln)
        if m:
            states.append(int(m.group(2)))
    for label, seq in [("Step(##)", h2_steps)] + [
        (f"Step(### under {str(g).strip()[:40]})", s) for g, s in h3_groups.items()
    ] + [("State", states)]:
        if seq and seq != list(range(1, len(seq) + 1)):
            doc.err("step-numbering", f"{label} sequence {seq} is not gapless from 1")


def check_embed_syntax(doc: Doc):
    syntaxes = {s for s, _ in doc.embeds()} | {s for s, _ in doc.links()}
    if len(syntaxes) > 1:
        doc.err("embed-syntax", f"mixed embed/link syntaxes in one doc: {sorted(syntaxes)}")
    if "wikilink" in syntaxes and doc.vault is None:
        doc.err("embed-syntax", "wikilinks outside an Obsidian vault (no .obsidian/ above the target)")


def check_guide_embeds(doc: Doc):
    """A guide embeds only its own screenshots and its own video, each PNG once, in number order."""
    variant = doc.path.parent
    shots_dir = (variant / SHOTS).resolve()
    pngs = [(s, p) for s, p in doc.embeds() if p.lower().endswith(".png")]
    if not (1 <= len(pngs) <= 10):
        doc.err("embed-count", f"{len(pngs)} png embeds (allowed 1-10)")
    seen, last = set(), 0
    for syntax, rel in pngs:
        f = doc.resolve(syntax, rel)
        if f is None or not f.is_file():
            doc.err("embed-exists", f"missing file: {rel}")
            continue
        if f.parent != shots_dir:
            doc.err("embed-own-dir", f"{rel} is not in this guide's own screenshots/ folder")
        if f in seen:
            doc.warn("embed-duplicate", f"{rel} embedded more than once in this doc")
        seen.add(f)
        if not PNG_NAME_RE.match(f.name):
            doc.err("png-name", f"{f.name} does not match NN-kebab-state.png")
        else:
            num = int(f.name[:2])
            if last > num:
                doc.warn("embed-order", f"{f.name} embedded after a higher-numbered shot")
            last = max(last, num)
        w = png_width(f)
        if w is None:
            doc.err("png-width", f"{rel}: not a readable PNG")
        elif w > 780:
            doc.err("png-width", f"{rel} is {w}px wide (max 780: a desktop view is published at 780, a phone view as captured)")
    for syntax, rel in [(s, p) for s, p in doc.embeds() if p.lower().endswith(".webm")]:
        f = doc.resolve(syntax, rel)
        if f is None or not f.is_file():
            doc.err("screencast", f"missing screencast file: {rel}")
        elif f != (variant / VIDEO).resolve():
            doc.err("screencast", f"{rel} is not this guide's own {VIDEO}")
    return seen


def check_links_resolve(doc: Doc):
    for syntax, raw in doc.links():
        p = doc.resolve(syntax, raw)
        if p is None or not p.is_file():
            doc.err("links", f"link target not found: {raw}")


def check_children_linked(doc: Doc, children, what):
    linked = doc.linked_files()
    for child in children:
        if child.resolve() not in linked:
            doc.err("index-links", f"does not link the {what} {child.relative_to(doc.target)}")


def subdirs(p: Path):
    return sorted(d for d in p.iterdir() if d.is_dir() and not d.name.startswith("."))


def load_manifest(target: Path):
    f = target / ".docgen" / "flows-manifest.json"
    if not f.is_file():
        return None, None
    try:
        return json.loads(f.read_text(encoding="utf-8")), None
    except ValueError as e:
        return None, f"flows-manifest.json is not valid JSON: {e}"


def check_tree(target: Path, leftovers, g_err):
    """Walk <feature>/<case>/<variant>/ and report every folder or file out of place."""
    for p in sorted(target.iterdir()):
        if p.name in ROOT_EXTRA or p.name in OS_LITTER or p.name == README or p.name in leftovers:
            continue
        if p.name == ".playwright-cli":
            g_err.append(("cli-litter", ".playwright-cli/ in the target: playwright-cli was run from here; delete it"))
        elif not p.is_dir():
            g_err.append(("layout", f"unexpected file at the root: {p.name}"))

    tree = {}  # feature -> case -> [variants]
    for feat in [d for d in subdirs(target) if d.name not in leftovers]:
        tree[feat] = {}
        _check_folder(target, feat, "the feature page", "README.md and case folders", g_err)
        for case in subdirs(feat):
            _check_folder(target, case, "the case page", "README.md and variant folders", g_err)
            variants = subdirs(case)
            if not variants:
                g_err.append(("layout", f"{case.relative_to(target)}/ has no variant folder "
                                        "(even a single guide lives in <case>/basic/)"))
            tree[feat][case] = variants
            for var in variants:
                _check_variant(target, var, g_err)
        if not tree[feat]:
            g_err.append(("layout", f"{feat.name}/ has no case folder"))
    return tree


def _check_folder(target, folder, page, holds, g_err):
    rel = folder.relative_to(target)
    if not NAME_RE.match(folder.name):
        g_err.append(("folder-name", f"{rel}/: folder names are lowercase ASCII kebab-case"))
    if not (folder / README).is_file():
        g_err.append(("layout", f"{rel}/README.md missing ({page})"))
    for f in folder.iterdir():
        if f.is_file() and f.name != README and f.name not in OS_LITTER:
            g_err.append(("layout", f"unexpected file {f.relative_to(target)} (this folder holds {holds})"))


def _check_variant(target, var, g_err):
    rel = var.relative_to(target)
    if not NAME_RE.match(var.name):
        g_err.append(("folder-name", f"{rel}/: folder names are lowercase ASCII kebab-case"))
    if not (var / GUIDE).is_file():
        g_err.append(("layout", f"{rel}/guide.md missing"))
    for f in var.iterdir():
        if (f.name in (GUIDE, VIDEO) and f.is_file()) or f.name in OS_LITTER:
            continue
        if f.name == SHOTS and f.is_dir():
            for s in f.iterdir():
                if s.name not in OS_LITTER and not (s.is_file() and s.suffix == ".png"):
                    g_err.append(("layout", f"unexpected {s.relative_to(target)} (screenshots/ holds only PNGs)"))
            continue
        g_err.append(("layout", f"unexpected {f.relative_to(target)} "
                                "(a variant folder holds guide.md, screenshots/ and video.webm)"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--embed", choices=["wikilink", "markdown", "auto"], default="auto")
    ap.add_argument("--video", action="store_true")
    ap.add_argument("--strict", action="store_true", help="warnings also fail the run")
    args = ap.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"ERROR: target dir not found: {target}")
        return 1
    vault = vault_root(target)
    g_err, g_warn = [], []

    # the flat layout written by plugin versions before 2.0
    leftovers = sorted({p.name for pat in FLAT_LEFTOVERS for p in target.glob(pat)}
                       | {d for d in ("screenshots", "screencasts") if (target / d).is_dir()})
    if leftovers:
        g_err.append(("flat-layout", f"old flat layout in the target ({', '.join(leftovers)}): migrate it "
                                     "with scripts/migrate-tree.py (references/layout.md §Migration)"))

    manifest, m_err = load_manifest(target)
    if m_err:
        g_err.append(("manifest", m_err))
    titles = {}
    for fl in (manifest or {}).get("flows", []):
        if fl.get("out_file"):
            titles[(target / fl["out_file"]).resolve()] = fl.get("title")

    root_readme = target / README
    if not root_readme.is_file():
        g_err.append(("layout", "no README.md (the index) in the target"))
    tree = check_tree(target, leftovers, g_err)

    readmes, guides = [], []

    def page(path, children, what):
        d = Doc(path, target, vault)
        check_frame(d)
        check_embed_syntax(d)
        check_links_resolve(d)
        check_children_linked(d, children, what)
        readmes.append(d)

    if root_readme.is_file():
        page(root_readme, [f / README for f in tree], "feature page")
    for feat, cases in tree.items():
        if (feat / README).is_file():
            page(feat / README, [c / README for c in cases], "case page")
        for case, variants in cases.items():
            if (case / README).is_file():
                page(case / README, [v / GUIDE for v in variants], "guide")
            for var in variants:
                if not (var / GUIDE).is_file():
                    continue
                d = Doc(var / GUIDE, target, vault)
                check_frame(d, titles.get((var / GUIDE).resolve()))
                check_numbering(d)
                check_embed_syntax(d)
                referenced = check_guide_embeds(d)
                check_links_resolve(d)
                for png in sorted((var / SHOTS).glob("*.png")) if (var / SHOTS).is_dir() else []:
                    if png.resolve() not in referenced:
                        g_err.append(("orphan-png", f"never embedded: {png.relative_to(target)}"))
                if (var / VIDEO).is_file() and not any(p.lower().endswith(".webm") for _, p in d.embeds()):
                    g_err.append(("orphan-video", f"{(var / VIDEO).relative_to(target)} is not embedded in its guide"))
                guides.append(d)
    docs = readmes + guides
    if not guides and not leftovers:
        g_err.append(("layout", "no <feature>/<case>/<variant>/guide.md in the target"))

    # the manifest and the tree name the same guides
    if manifest:
        listed = set()
        for fl in manifest.get("flows", []):
            slug, out = fl.get("slug", "?"), fl.get("out_file")
            if out != f"{slug}/{GUIDE}":
                g_err.append(("manifest", f"flow {slug}: out_file is {out!r}, expected '{slug}/{GUIDE}'"))
                continue
            listed.add((target / out).resolve())
            if fl.get("status") == "ok":
                if not (target / out).is_file():
                    g_err.append(("manifest", f"flow {slug}: status ok but {out} does not exist"))
                if fl.get("journal") != f".docgen/journals/{slug}.jsonl":
                    g_err.append(("manifest", f"flow {slug}: journal is {fl.get('journal')!r}, "
                                              f"expected '.docgen/journals/{slug}.jsonl'"))
                elif not (target / fl["journal"]).is_file():
                    g_err.append(("manifest", f"flow {slug}: journal {fl['journal']} does not exist"))
        for d in guides:
            if d.path.resolve() not in listed:
                g_err.append(("manifest", f"{d.name} has no entry in .docgen/flows-manifest.json"))

    # one syntax across the target, matching --embed
    global_syntaxes = {s for d in docs for s, _ in d.embeds() + d.links()}
    if len(global_syntaxes) > 1:
        g_err.append(("embed-syntax", f"mixed embed syntaxes across docs: {sorted(global_syntaxes)}"))
    elif args.embed != "auto" and global_syntaxes and global_syntaxes != {args.embed}:
        g_err.append(("embed-syntax", f"docs use {global_syntaxes.pop()}, manifest mode is {args.embed}"))

    if args.video and not any(p.lower().endswith(".webm") for d in guides for _, p in d.embeds()):
        g_err.append(("screencast", "--video set but no guide embeds a video.webm"))

    # ---- report -----------------------------------------------------------------------------
    n_err = n_warn = 0
    for doc in docs:
        if not doc.errors and not doc.warnings:
            print(f"✓ {doc.name}")
            continue
        print(f"{'✗' if doc.errors else '⚠'} {doc.name}")
        for check, msg in doc.errors:
            print(f"    ERROR {check}: {msg}")
            n_err += 1
        for check, msg in doc.warnings:
            print(f"    warn  {check}: {msg}")
            n_warn += 1
    if g_err or g_warn:
        print("GLOBAL (whole target dir)")
        for check, msg in g_err:
            print(f"    ERROR {check}: {msg}")
            n_err += 1
        for check, msg in g_warn:
            print(f"    warn  {check}: {msg}")
            n_warn += 1

    print(f"\nSUMMARY: {n_err} error(s), {n_warn} warning(s) across {len(docs)} doc(s)")
    return 1 if n_err or (args.strict and n_warn) else 0


if __name__ == "__main__":
    sys.exit(main())
