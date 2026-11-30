#!/usr/bin/env python3
"""Validate packs/*.json and write catalog.json + LICENSES.md.

Usage: python3 -I tools/build_catalog.py [--check | --selftest]
"""
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ["en", "en-US", "ar-EG", "de-DE", "es-ES", "fil-PH", "fr-FR", "hi-IN", "id-ID", "pt-BR", "ru-RU"]
COLORS = {"butter", "blush", "lilac", "mint", "peach"}
MOODS = {"calm", "happy", "sleepy", "angry", "shock"}
LICENSES = {"CC0", "CC-BY-3.0", "CC-BY-4.0"}
IMAGE_LICENSES = {"CC0", "PDM", "CC-BY-2.0", "CC-BY-2.5", "CC-BY-3.0", "CC-BY-4.0", "Unsplash", "Pexels"}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MIN_VISIBLE = 6


def check_titles(t, where, errs):
    if not isinstance(t, dict):
        errs.append(f"{where}: titles is not an object")
        return
    for k in LOCALES:
        if not isinstance(t.get(k), str) or not t[k].strip():
            errs.append(f"{where}: titles.{k} missing or empty")


def check_image(root, obj, expected, where, errs):
    """Validate the optional image + image_credit of a sound or pack."""
    img = obj.get("image")
    if img is None:
        return
    if img != expected:
        errs.append(f"{where}: image must be {expected}")
        return
    if not (root / img).is_file():
        errs.append(f"{where}: image {img} does not exist")
    cr = obj.get("image_credit")
    if not isinstance(cr, dict):
        errs.append(f"{where}: image_credit missing")
        return
    for k in ("title", "author", "license", "source_url"):
        if not isinstance(cr.get(k), str) or not cr[k].strip():
            errs.append(f"{where}: image_credit.{k} missing or empty")
    if cr.get("license") not in IMAGE_LICENSES:
        errs.append(f"{where}: bad image license {cr.get('license')!r}")
    if not str(cr.get("source_url", "")).startswith("https://"):
        errs.append(f"{where}: image_credit.source_url must start with https://")


def load_packs(root):
    packs = []
    for f in sorted((root / "packs").glob("*.json")):
        packs.append((f, json.loads(f.read_text(encoding="utf-8"))))
    return packs


def validate(root, packs):
    errs = []
    seen_ids = set()
    for f, p in packs:
        pid = p.get("id")
        if not isinstance(pid, str) or not re.fullmatch(r"[a-z]+", pid):
            errs.append(f"{f.name}: bad pack id {pid!r}")
            continue
        if f.stem != pid:
            errs.append(f"{f.name}: file name does not match pack id {pid}")
        if p.get("color") not in COLORS:
            errs.append(f"{pid}: bad color {p.get('color')!r}")
        if not isinstance(p.get("locked"), bool):
            errs.append(f"{pid}: locked must be a bool")
        if not isinstance(p.get("order"), int) or isinstance(p.get("order"), bool):
            errs.append(f"{pid}: order must be an int")
        if not isinstance(p.get("emoji"), str) or not p.get("emoji"):
            errs.append(f"{pid}: emoji missing")
        check_titles(p.get("titles"), f"{pid}", errs)
        check_image(root, p, f"images/covers/{pid}.webp", pid, errs)
        for s in p.get("sounds", []):
            sid = s.get("id", "?")
            w = f"{pid}/{sid}"
            m = re.fullmatch(rf"{pid}-(.+)", sid) if isinstance(sid, str) else None
            slug = m.group(1) if m else None
            if not slug or not SLUG.fullmatch(slug):
                errs.append(f"{w}: id must be {pid}-<slug> with a lowercase-hyphen slug")
                continue
            if sid in seen_ids:
                errs.append(f"{w}: duplicate id")
            seen_ids.add(sid)
            if s.get("file") != f"sounds/{pid}/{slug}.mp3":
                errs.append(f"{w}: file must be sounds/{pid}/{slug}.mp3")
            elif not (root / s["file"]).is_file():
                errs.append(f"{w}: file {s['file']} does not exist")
            check_titles(s.get("titles"), w, errs)
            check_image(root, s, f"images/{pid}/{sid}.webp", w, errs)
            face = s.get("face") or {}
            fur = face.get("fur")
            if not isinstance(fur, int) or isinstance(fur, bool) or not 0 <= fur <= 5:
                errs.append(f"{w}: face.fur must be 0-5")
            if face.get("mood") not in MOODS:
                errs.append(f"{w}: bad face.mood {face.get('mood')!r}")
            d = s.get("duration_ms")
            if not isinstance(d, int) or isinstance(d, bool) or d <= 0:
                errs.append(f"{w}: duration_ms must be a positive int")
            if s.get("license") not in LICENSES:
                errs.append(f"{w}: bad license {s.get('license')!r}")
            if not str(s.get("source_url", "")).startswith("https://"):
                errs.append(f"{w}: source_url must start with https://")
            if not isinstance(s.get("author"), str) or not s["author"].strip():
                errs.append(f"{w}: author is empty")
    # survival rule (Pitfall 8, D-02)
    cat = root / "catalog.json"
    if cat.is_file():
        removed = set()
        rf = root / "tools" / "removed_ids.txt"
        if rf.is_file():
            removed = {l.strip() for l in rf.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
        old = json.loads(cat.read_text(encoding="utf-8"))
        for op in old.get("packs", []):
            for os_ in op.get("sounds", []):
                if os_["id"] not in seen_ids and os_["id"] not in removed:
                    errs.append(f"{os_['id']}: shipped id vanished (list it in tools/removed_ids.txt to retire it)")
    return errs


def with_image(src, base):
    """Copy the optional image fields of src onto the output dict base."""
    for k in ("image", "image_credit"):
        if k in src:
            base[k] = src[k]
    return base


def build(root, packs):
    out = []
    photos = []
    for _, p in sorted(packs, key=lambda x: x[1]["order"]):
        sounds = p.get("sounds", [])
        out.append(with_image(p, {
            "id": p["id"], "emoji": p["emoji"], "color": p["color"], "locked": p["locked"],
            "hidden": len(sounds) < MIN_VISIBLE, "order": p["order"], "titles": p["titles"],
            "sounds": [with_image(s, {k: s[k] for k in ("id", "file", "duration_ms", "titles", "face", "license", "author", "source_url")})
                       for s in sounds],
        }))
    catalog = json.dumps({"version": 1, "packs": out}, ensure_ascii=False, separators=(",", ":")) + "\n"
    lic = ["# Licenses and credits", "",
           "Every clip is a real recording published under CC0 or a Creative Commons Attribution license.", ""]
    for p in out:
        lic += [f"## {p['titles']['en']} ({p['id']})", ""]
        if not p["sounds"]:
            lic += ["_No clips yet._", ""]
        for s in p["sounds"]:
            lic.append(f"- {s['titles']['en']} - {s['author']} - {s['license']} - {s['source_url']}")
        lic.append("")
        if "image" in p:
            photos.append((f"{p['id']} (cover)", p["image_credit"]))
        photos += [(s["id"], s["image_credit"]) for s in p["sounds"] if "image" in s]
    if photos:
        lic += ["## Photos", "", "Tile and cover photos, with author, license and source.", ""]
        for target, c in photos:
            lic.append(f"- {target} - {c['title']} - {c['author']} - {c['license']} - {c['source_url']}")
        lic.append("")
    return catalog, "\n".join(lic)


def run(root, check_only):
    errs = validate(root, load_packs(root))
    if errs:
        print("\n".join(errs))
        return 1
    if check_only:
        return 0
    catalog, lic = build(root, load_packs(root))
    (root / "catalog.json").write_text(catalog, encoding="utf-8")
    (root / "LICENSES.md").write_text(lic, encoding="utf-8")
    n = sum(len(p.get("sounds", [])) for _, p in load_packs(root))
    print(f"wrote catalog.json ({n} sounds) and LICENSES.md")
    return 0


def selftest():
    def mk(root, sounds_a=6, sounds_b=5, title_missing=False, bad_slug=False):
        (root / "packs").mkdir(parents=True)
        (root / "tools").mkdir()
        (root / "tools" / "removed_ids.txt").write_text("# none\n")
        for pid, order, n in (("aaa", 1, sounds_a), ("bbb", 2, sounds_b)):
            (root / "sounds" / pid).mkdir(parents=True)
            titles = {k: "t" for k in LOCALES}
            snds = []
            for i in range(n):
                slug = f"s{i}"
                (root / "sounds" / pid / f"{slug}.mp3").write_bytes(b"x")
                sid = f"{pid}-{'Bad Slug' if bad_slug and pid == 'aaa' and i == 0 else slug}"
                st = dict(titles)
                if title_missing and pid == "aaa" and i == 0:
                    del st["ru-RU"]
                snds.append({"id": sid, "file": f"sounds/{pid}/{slug}.mp3", "duration_ms": 500, "titles": st,
                             "face": {"fur": 0, "mood": "calm"}, "license": "CC0", "author": "a",
                             "source_url": "https://example.org/x"})
            (root / "packs" / f"{pid}.json").write_text(json.dumps(
                {"id": pid, "emoji": "x", "color": "butter", "locked": False, "order": order,
                 "titles": titles, "sounds": snds}))

    def tree(**kw):
        d = Path(tempfile.mkdtemp())
        mk(d, **kw)
        return d

    d = tree()
    assert not validate(d, load_packs(d)), "valid tree must pass"
    cat, _ = build(d, load_packs(d))
    packs = {p["id"]: p for p in json.loads(cat)["packs"]}
    assert packs["bbb"]["hidden"] is True, "5 sounds must be hidden"
    assert packs["aaa"]["hidden"] is False, "6 sounds must be visible"
    d4 = tree(title_missing=True)
    assert validate(d4, load_packs(d4)), "missing title key must fail"
    d2 = tree(bad_slug=True)
    assert validate(d2, load_packs(d2)), "bad slug must fail"
    d3 = tree()
    (d3 / "catalog.json").write_text(cat)
    (d3 / "packs" / "aaa.json").write_text(json.dumps(
        {**json.loads((d3 / "packs" / "aaa.json").read_text()),
         "sounds": json.loads((d3 / "packs" / "aaa.json").read_text())["sounds"][1:]}))
    assert validate(d3, load_packs(d3)), "removed id must fail"
    (d3 / "tools" / "removed_ids.txt").write_text("aaa-s0\n")
    assert not validate(d3, load_packs(d3)), "listed removed id must pass"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(run(ROOT, a == ["--check"]))
