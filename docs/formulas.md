# Formulas

Three ratio checks, one comparison rule. All three are straight-line 2D distances.
Nothing here is a population statistic: the only fixed value is `phi = 1.618`.

## 1. The three pairs

| ID | Numerator | Denominator | Landmark indices |
| --- | --- | --- | --- |
| R1 | hairline centre → bottom of chin | cheekbone → cheekbone | H → 152 / 234 → 454 |
| R2 | mouth corner → mouth corner | outer nostril edge → outer nostril edge | 61 → 291 / 98 → 327 |
| R3 | lip centre → bottom of chin | lip centre → base of the nose | L → 152 / L → 2 |

`L` is the midpoint of the upper and lower lip contact points (indices 13 and 14),
taken where the lips meet.

Landmark indices are listed in [`data/landmark-indices.csv`](../data/landmark-indices.csv).
They come from the 468-point face mesh the browser tool loads locally; the same
index numbers are used by the reference script here so that results are
reproducible across the two.

## 2. Units

- One pair, one unit. Never mix photo pixels with millimetres.
- Manual entry: any consistent unit (mm, cm, inches).
- Photo entry: the tool works in pixels, because a single portrait has no scale reference.

## 3. Distance and score

```
ratio    = numerator / denominator
distance = |ratio - 1.618| / 1.618        # displayed as a percentage
score    = round(max(0, 100 - 250 * distance))
complete = (score1 + score2 + score3) / 3 # only when all three exist
```

Worked example, synthetic numbers in one consistent unit:

| Pair | Numerator | Denominator | Ratio | Distance | Score |
| --- | --- | --- | --- | --- | --- |
| R1 | 20 | 13 | 1.5385 | 4.92% | 88 |
| R2 | 5.2 | 3.2 | 1.6250 | 0.43% | 99 |
| R3 | 3.4 | 2.1 | 1.6190 | 0.06% | 100 |

Complete score = (88 + 99 + 100) / 3 = **96**. Reproduce with
`python3 golden_ratio_face.py --example`.

These are arithmetic examples, not measurements of a person.

### On the 250 multiplier

`250` is a design choice of the reference tool, chosen so that a 40% relative
deviation from phi maps to a score of zero. It is not a scientific constant, not
an official standard and not comparable with the multipliers used by other
calculators. Change it and every score changes; the distances do not.

### On the reference value

`1.618` is a truncated value of the golden ratio; the exact closed form is
`(1 + sqrt(5)) / 2 ≈ 1.6180339887`. Using the truncated value keeps this toolkit
byte-for-byte comparable with the browser tool, which also compares against 1.618.

## 4. Hairline fallback

Hair segmentation can fail on cropped, low-contrast or hat-wearing portraits.
When no boundary above the forehead is found:

```
H = chin + 1.15 * (mesh_top - chin)
```

where `10` is the topmost predicted mesh point. This is a specified heuristic:
it produces a usable point when segmentation fails, and it is *not* a measured
hairline. A result computed from it should be labelled as such, because a shorter
or longer hairline changes R1 directly.

## 5. Scope

- Photo landmarks are model estimates, not measurements. Correct them before relying on a number.
- Camera perspective and point placement move every ratio; a calibrated error margin is unknown.
- Closeness to phi does not establish attractiveness, health or symmetry quality. A 2024 review by F. B. Naini found no convincing evidence linking phi to facial beauty ([DOI 10.1186/s40902-024-00411-2](https://doi.org/10.1186/s40902-024-00411-2)).
- Different tools pick different landmarks, so their scores are not interchangeable.
