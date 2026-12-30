# Asset acquisition

The curated six-asset candidate list is tracked in `asset-manifest.json`. It covers the Level 0 carpet candidate, comparison wall materials, and two industrial models reserved for lore-appropriate later levels.

## Validate the manifest

Run from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

The validator is offline. It checks unique IDs, provider and asset categories, decision states, HTTPS source and license URLs, and guards against assigning the industrial model candidates to Level 0.

## Download toolkit

The standalone downloader and its seven provider/verification tests are available separately here: [Backrooms asset acquisition kit](sandbox:/mnt/data/backrooms-asset-acquisition-kit.zip). Extract it and follow its README to acquire real files in a network-enabled environment.

## Binary asset policy

No texture or model binaries are currently committed. A candidate is not an acquired asset. Commit only files actually downloaded from official provider endpoints and verified for archive integrity, checksums, licensing, geometry, scale, material maps, and intended level suitability.
