G = 24 mm, rule: relaxed: whole end face >= 5.5 inside the real inner outline

### A - parts as now, only the bracket reliefs get longer (all checks ok: True)

| type | M offset from gap middle | left: centreline in / corner min / deeper than now | right: centreline in / corner min / deeper than now | min clearance to internals | clip moved |
|---|---|---|---|---|---|
| 0 | 0 | 8.6 / 6.2 / -1.4 | 8.9 / 6.5 / -1.1 | 4.7 | - |
| +12 | 0 | 7.9 / 7.3 / -2.1 | 10.8 / 6.2 / +0.7 | 4.5 | - |
| -14 | 0 | 10.9 / 6.0 / +0.5 | 8.1 / 7.8 / -1.9 | 4.6 | - |
| +25 | 0 | 8.1 / 6.7 / -1.9 | 14.7 / 7.2 / +1.7 | 3.7 | - |
| -27 | 0 | 15.1 / 7.2 / +1.7 | 8.5 / 6.8 / -1.5 | 3.6 | - |
| +38 | 1.6 left | 10.9 / 7.5 / +0.9 | 20.7 / 8.9 / +3.4 | 2.0 | - |
| -40 | 2.0 right | 21.5 / 8.9 / +3.4 | 12.0 / 8.2 / +2.0 | 2.0 | - |
| +45 | 5.5 left | 16.1 / 11.4 / +5.9 | 24.1 / 8.7 / +3.2 | 2.0 | - |
| +50 | 9.8 left | 21.7 / 16.0 / +10.5 | 27.7 / 8.6 / +3.1 | 2.0 | - |

### B - plus one side clip moved on the steep types -> all centred (all checks ok: True)

| type | M offset from gap middle | left: centreline in / corner min / deeper than now | right: centreline in / corner min / deeper than now | min clearance to internals | clip moved |
|---|---|---|---|---|---|
| 0 | 0 | 8.6 / 6.2 / -1.4 | 8.9 / 6.5 / -1.1 | 4.7 | - |
| +12 | 0 | 7.9 / 7.3 / -2.1 | 10.8 / 6.2 / +0.7 | 4.5 | - |
| -14 | 0 | 10.9 / 6.0 / +0.5 | 8.1 / 7.8 / -1.9 | 4.6 | - |
| +25 | 0 | 8.1 / 6.7 / -1.9 | 14.7 / 7.2 / +1.7 | 3.7 | - |
| -27 | 0 | 15.1 / 7.2 / +1.7 | 8.5 / 6.8 / -1.5 | 3.6 | - |
| +38 | 0 | 9.4 / 5.9 / -0.6 | 22.3 / 10.5 / +5.0 | 2.1 | right 1.4 mm (window y 94->95) |
| -40 | 0 | 23.5 / 10.9 / +5.4 | 10.0 / 6.2 / -0.0 | 2.1 | left 1.8 mm (window y 93->95) |
| +45 | 0 | 10.6 / 5.9 / +0.4 | 29.6 / 14.2 / +8.7 | 2.1 | right 4.7 mm (window y 89->93) |
| +50 | 0 | 11.9 / 6.2 / +0.7 | 37.6 / 18.4 / +12.9 | 2.1 | right 8.6 mm (window y 84->92) |

3D gap from the channel stubs to motor / straps / coupler / crank / ring: >= 5.0 mm in every type (they all sit below z 28.5, the channel band is z 33..50).
