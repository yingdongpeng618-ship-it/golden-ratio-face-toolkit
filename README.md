# Golden Ratio Face Toolkit

Documented definitions, landmark indices and a dependency-free Python script for
the three facial proportion checks that compare a face against `phi = 1.618`:
face length over face width, mouth width over nose width, and lip centre to chin
over lip centre to nose base.

The point of this repository is reproducibility. Most golden-ratio face
calculators publish a formula in prose and leave the landmark choice and the
scoring multiplier unstated, which makes two tools impossible to compare. Here
the ratios, the landmark indices, the fallback heuristic and the exact rounding
are all written down, and the script produces the same numbers as the browser
tool the definitions were taken from.

```bash
python3 golden_ratio_face.py --example
```

```
phi = 1.618    score multiplier = 250
------------------------------------------------------------------------
component                                        ratio   dist%  score
R1 face length / face width                     1.5385    4.92     88
R2 mouth width / nose width                      1.625    0.43     99
R3 lip centre to chin / lip centre to nose base   1.619    0.06    100
------------------------------------------------------------------------
complete score (mean of three) = 96
```

## What is in here

| Path | Contents |
| --- | --- |
| [`docs/formulas.md`](docs/formulas.md) | The three pairs, units, distance and score formulas, worked example, hairline fallback, scope limits |
| [`data/ratio-definitions.csv`](data/ratio-definitions.csv) | Machine-readable pair definitions: numerator, denominator, reference, formulas |
| [`data/landmark-indices.csv`](data/landmark-indices.csv) | The 11 landmark indices, their anatomical names and which pair uses them |
| [`golden_ratio_face.py`](golden_ratio_face.py) | CLI: scalar distances or 2D landmark coordinates → ratios, distances, scores |
| [`examples/distances.json`](examples/distances.json) | Synthetic scalar example (the one printed above) |
| [`examples/synthetic_points.json`](examples/synthetic_points.json) | Synthetic 1000×1000 px landmark grid built to land exactly on phi |

## Two input modes

Scalar distances, one consistent unit per pair:

```bash
python3 golden_ratio_face.py --input examples/distances.json
```

Landmark coordinates in pixels for indices 152, 234, 454, 61, 291, 98, 327, 13,
14, 2 and 10, optionally with an explicit hairline point:

```bash
python3 golden_ratio_face.py --input examples/synthetic_points.json --mode points
```

Add `--json` for machine-readable output. Both modes return the same shape:
per-pair `ratio`, `distance_pct`, `score`, a `missing_components` list, and a
`complete_score` that stays `null` unless all three pairs exist. Missing pairs are
named, never filled in.

## The formula, in short

```
ratio    = numerator / denominator
distance = |ratio - 1.618| / 1.618
score    = round(max(0, 100 - 250 * distance))
complete = mean of the three scores
```

`250` is a design constant, not a scientific one: it makes a 40% relative
deviation from phi map to zero. The hairline fallback, used only when hair
segmentation fails, is `H = chin + 1.15 * (mesh_top - chin)`.

## Scope

This is a proportions calculator. It is not a beauty rating, not a population
percentile, not a diagnosis and not a measurement-accuracy estimate. Landmarks
predicted from a photo are estimates, and camera perspective moves them. A 2024
review by F. B. Naini found no convincing evidence linking phi to facial beauty
([DOI 10.1186/s40902-024-00411-2](https://doi.org/10.1186/s40902-024-00411-2)).

The definitions here match the browser implementation at
[goldenratiofacecheck.com](https://goldenratiofacecheck.com/), which runs the
same three ratios locally in the page and needs no upload.

## License

MIT. See [LICENSE](LICENSE).
