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
