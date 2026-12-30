# Asset Acquisition Pipeline

## Current state

The repository tracks a curated six-asset manifest, offline schema validation, and automated tests. The first binary request is Carpet016 2K-JPG from ambientCG, intended as a candidate for Level 0 flooring.

## Candidates

| Candidate | Provider | Intended use | Selection status |
|---|---|---|---|
| Carpet 016 | ambientCG | Level 0 beige carpet | Priority download; visual approval pending |
| Yellow Plaster | Poly Haven | Surface comparison | Evaluation only; not confirmed wallpaper |
| Beige Wall 002 | Poly Haven | Surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Later pack |
| Modular Electric Cables | Poly Haven | Lore-appropriate utility/industrial levels | Later pack |

## Carpet016 acquisition

The request is defined in `tools/assets/download-request.json`. A push touching that request on `assets/acquisition-pipeline` triggers the dedicated hosted-runner workflow.

The acquisition code:
- downloads only from the asset URL recorded in the reviewed manifest;
- enforces a download size cap and HTTPS;
- verifies ZIP CRCs, rejects path traversal and symbolic links, and caps expanded size;
- selects only 2K Carpet016 JPEG PBR maps;
- verifies JPEG signatures and computes SHA-256 for every staged file;
- writes source, CC0 license, retrieval time, archive hash, and per-map hashes;
- commits the maps only after verification succeeds.

After commit, the asset still requires engine-side inspection for physical scale, UV tiling, roughness response, normal-map orientation, memory use, and lighting compatibility before it is marked production-approved.

## Offline validation

Run from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

GitHub Actions runs these tests on relevant pull requests and pushes to `main`.

## Later acquisition

Poly Haven material maps are obtained individually through its official API. Models are obtained as glTF plus API-listed dependencies; a generic ZIP download must not be assumed. The existing manifest reserves pipes and electric cables for level-specific review.

## Binary asset status

No external binary asset is marked acquired until its files, checksums, source, license, and validation evidence exist in Git. CC0 status alone does not prove lore accuracy, realism, correct scale, or performance.
