# Pinrose study: one common channel gap G for all 9 types (STUDY ONLY, no print files)

Artist: *"Can all the channel distances be unified, so I can prepare the walls first and only at the end choose which Pinrose
goes where - without harming the outside look?"*  Base: v19 (2d17b47) = v17 covers + square bosses, v18 brackets.

## Correction to the task's numbers
The figures in the card (t0 44.9 … p50 79.3, "ends 21.5..53.5 from M") are the distances between the two **notch centres on the
outer face** (`c0` in chans.json), not the channel **end faces**. The real end-to-end gaps today (build_log `channel_end_gap_mm`)
are **t0 21.5, +12 22.6, -14 22.6, +25 23.8, -27 24.2, +38 28.4, -40 29.4, +45 33.1, +50 37.6 mm**. The study uses these.

## Method (gap_study.py -> gap_solve.py -> gap_final.py -> gap_screw2.py -> gap_render.py)
* Every type keeps its channel line through M at its angle, so the notches and the outside look do not change.
* For each side, an end may sit anywhere between two limits:
  * **Rule limit (farthest from M):** v17 rule = centreline ≥ 10 and the whole end face ≥ 5.5 inside the real inner outline. Relaxed = 5.5 corner only.
  * **Clash limit (deepest):** the 17×17 stub (z 33..50) and its 20-wide bracket relief (0.5 past the end) must stay ≥ 2.0 mm from the motor (+flange, shaft), coupler/crank sweeps, straps, ring, cover inside features (v19), side-clip zones, arc-snap zones, wire gate and wall-screw-1 countersink. The stub must also stay inside the inner outline.
* A type can take G if both ends fit for some position of the gap middle. The offset of M from the gap middle is set as close to 0 as possible.
* The final numbers were re-checked on the real meshes: volume intersection and minimum distance to the v19 cover and to every internal part, the 69-line whole-end-face test, plan clearances, and the wall-screw-2 rule from v17.

## Result
* The motor, straps, coupler, crank and ring all sit below z 28.5. The channel band is z 33..50, so the 3D gap is ≥ 4.5 mm in every type. Inside the band there is nothing but the wall-side features.
* **The only real limit is the side clip on the steep side** of +38, -40, +45 and +50. On that side the channel runs along the wall, and its relief reaches the clip after only 3–3.4 mm of extra depth.
* Feasible common G: **12.5–21.5 mm** with the v17 rule (t0 is the binding type). Relaxing t0/+12/-14 to the pure 5.5-corner rule gives **≤ 23.8** (+25 then binds). Relaxing all 9 gives **≤ 25.6**.
* **Chosen G = 20 mm**, v17 rule kept, so no relaxation is needed. The tightest type (t0) still has 0.6–0.9 mm of hand-cut length tolerance per side beyond the rule.

### G = 20 mm, v17 rule (final_G20_strict_v17.json, ALL_OK_A = ALL_OK_B = true)
| type | A: M offset | B: M offset | B: clip moved | wall screw 2 (A / B) |
|---|---|---|---|---|
| 0 | 0 | 0 | – | 95 / 95 |
| +12 | 0.1 left | 0.1 left | – | 95 / 95 |
| -14 | 0 | 0 | – | 95 / 95 |
| +25 | 0 | 0 | – | 95 / 95 |
| -27 | 0 | 0 | – | 93.25 / 93.25 |
| +38 | 3.6 left | 0 | right clip 2.4 mm (window y 94→96) | 86.75 / 92.75 |
| -40 | 4.0 right | 0 | left clip 3.0 mm (window y 93→96) | 85.25 / 91.5 |
| +45 | 7.5 left | 0 | right clip 5.4 mm (window y 89→94) | 81.25 / 91.75 |
| +50 | 11.8 left | 0 | right clip 9.1 mm (window y 84→92) | 111.75 / 91.5 |

* **A:** the parts stay as they are and only the bracket reliefs get longer. Wall screw 2 moves on the axis where a relief comes near it, the same rule as v17. The covers are unchanged.
* **B:** same as A, plus on 4 types the steep-side clip (bracket finger and cover window) moves along its straight side. With that, every type is centred on the gap.
* "Left" and "right" are as seen from the room. Per-side insertion, corner minimum, extra depth and clearances are in `_table_G20.md`. In short: centreline insertion is 10.0–27.7 mm (A) or 10.0–39.6 mm (B), the corner minimum is ≥ 7.9 mm everywhere, and the minimum clearance to internals is ≥ 2.0 mm everywhere (the clip-zone limit).
* There are ≥ 19 mm of bracket plate between the two reliefs. That is the same as t0 has today.
* Relaxed variant G = 24 (final_G24_relax_all.json, `_table_G24_relaxed.md`): A offsets are +38 1.6, -40 2.0, +45 5.5, +50 9.8, all others 0, and B is all 0. Centreline insertion goes down to 7.9 mm, and the corner minimum stays ≥ 6.0.

## Images
* `pinrose_gap_G20_wall_prep.png`: how to prepare the wall, and each type over the same gap (A offsets marked).
* `pinrose_gap_G20_front_all9_A.png` and `..._B.png`: the 9 types from the room, cover see-through, all framed on the same gap.

No print files. The next step, once the artist approves, is v20 = longer bracket reliefs (+ screw 2 moves), and for B also the 4 clip moves.
