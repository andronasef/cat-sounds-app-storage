# cat-sounds-app-storage

Audio and catalog for the Cat Sounds app, served by GitHub Pages at
https://andronasef.github.io/cat-sounds-app-storage/ (`catalog.json` plus `sounds/<pack>/<slug>.mp3`).
All clips are real cat (or toy) recordings under CC0 or CC-BY. Every clip is listed in `LICENSES.md`.

## Add a clip

Run from this directory. Tools use only the Python stdlib, curl, ffmpeg and ffprobe.

```sh
python3 -I tools/fetch.py search "cat meow" --license cc0        # list candidates
python3 -I tools/fetch.py list https://freesound.org/people/<user>/packs/<id>/
python3 -I tools/fetch.py inspect https://freesound.org/people/<user>/sounds/<id>/
python3 -I tools/fetch.py add meow hungry https://freesound.org/people/<user>/sounds/<id>/ --en "Hungry Meow" --fur 2 --mood calm
python3 -I tools/fetch.py add-direct meow tiny --audio-url <mp3 url> --source-url <page url> --license CC0 --author <name> --en "Tiny Mew"
```

`add` checks license, vocabulary and loudness, normalizes with `tools/norm.sh`, then appends the sound to
`packs/<pack>.json`. Fill the other title locales in that JSON by hand.

## Photos

Every sound and every pack needs an `image` and `image_credit` (`title`, `author`, `license`, `source_url`); the catalog does not build without them.
Sound photos live at `images/<pack>/<sound id>.webp`, pack covers at `images/covers/<pack id>.webp`
(320 px square WebP, at most 40 KB). Allowed licenses: CC0, PDM, Unsplash, Pexels, CC-BY-2.0/2.5/3.0/4.0.
Never NC, ND, SA, editorial, people, text, logos or watermarks. Each photo is credited in `LICENSES.md`.

Tools: `tools/fetch_images.py` (stdlib, run as `/opt/homebrew/bin/python3 -I tools/fetch_images.py ...`),
`tools/vision.swift` (Apple Vision; compiled into a temp dir on first use), `tools/image_terms.json`
(search terms and expected Vision labels per pack and sound), `tools/rejected_images.txt` (source URLs never to use again).

```sh
python3 -I tools/fetch_images.py search "cat hissing" [--tier 1|2|3]   # list candidates, ids look like openverse:<id>
python3 -I tools/fetch_images.py auto <pack> [--only cover,<sound id>] # fill every photo still missing
python3 -I tools/fetch_images.py sheet <pack> --out sheet.jpg [--cell 256]  # numbered contact sheet to review by eye
python3 -I tools/fetch_images.py pick <pack> <sound id|cover> <provider>:<id>  # use one searched candidate
python3 -I tools/fetch_images.py drop <pack> <sound id|cover>          # remove a bad photo and blacklist its source
python3 -I tools/fetch_images.py reuse <pack> <sound id|cover> <pack>/<sound id|cover>  # last resort
python3 -I tools/fetch_images.py --selftest
```

Tiers, tried in order: 1 = Openverse CC0/PDM and Commons CC0/Public domain; 2 = Unsplash (keyless) and Pexels
(only when the `PEXELS_API_KEY` environment variable is set; it is sent as a header and never stored);
3 = Openverse and Commons CC-BY (an author is required); 4 = `reuse`, a photo already used by a pack at least 3
`order` steps away, recorded as `image_reuse_of`. `auto` never reuses. Every candidate must pass Vision (a cat or
expected label, no human face, no people label, no text, at least 400 px) and must not be a near-duplicate
(dHash distance 8 or less) of any photo already in `images/`.

Review loop: `auto`, then `sheet`, look at every cell, `drop` the bad ones, `auto --only` again (or `search` + `pick`),
repeat until the sheet is clean, then `build_catalog.py --check`.

## Facts

Fun Fact tab content: `facts/<locale>.json` for the 10 locales, each `{"version": 1, "facts": [{"id": "f001", "title": "...", "body": "..."}]}`,
written canonically (`json.dumps(obj, ensure_ascii=False, indent=2) + "\n"`). Every locale has the same ids in the same order.
Facts are append-only: never reorder, edit an id or delete one, because the app's day number picks `facts[(day-1) % N]`.
`facts/sources.json` holds one `{id, url, note}` per fact (https only); it is never bundled in the app.
Limits: en-US title 45 / body 200 chars, other locales 60 / 260; no `<` or `http` in text.

```sh
python3 -I tools/build_facts.py --check     # validate
python3 -I tools/build_facts.py --selftest
python3 -I tools/build_facts.py --format    # rewrite files canonically
```

## Rebuild

```sh
python3 -I tools/build_catalog.py          # writes catalog.json and LICENSES.md
python3 -I tools/build_catalog.py --check  # validate only
python3 -I tools/build_catalog.py --selftest
```

A pack with fewer than 6 sounds is published with `hidden: true`.

## Retire a clip

Remove it from the pack JSON and add its id to `tools/removed_ids.txt`. Sound ids never change once shipped
(the app stores favorites by id), so any id missing from the new catalog that is not listed there fails the build.
