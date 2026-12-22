G = 20 mm, rule: v17: centreline >= 10 and whole end face >= 5.5 inside the real inner outline

### A - parts as now, only the bracket reliefs get longer (all checks ok: True)

| type | M offset from gap middle | left: centreline in / corner min / deeper than now | right: centreline in / corner min / deeper than now | min clearance to internals | clip moved |
|---|---|---|---|---|---|
| 0 | 0 | 10.6 / 8.2 / +0.6 | 10.9 / 8.5 / +0.9 | 4.7 | - |
| +12 | 0.1 left | 10.0 / 9.4 / +0.0 | 12.6 / 8.1 / +2.6 | 4.1 | - |
| -14 | 0 | 12.9 / 8.0 / +2.5 | 10.1 / 9.8 / +0.1 | 3.9 | - |
| +25 | 0 | 10.1 / 8.7 / +0.1 | 16.7 / 9.2 / +3.7 | 2.7 | - |
| -27 | 0 | 17.1 / 9.2 / +3.7 | 10.5 / 8.8 / +0.5 | 2.5 | - |
| +38 | 3.6 left | 14.9 / 11.5 / +4.9 | 20.7 / 8.9 / +3.4 | 2.0 | - |
| -40 | 4.0 right | 21.5 / 8.9 / +3.4 | 16.0 / 12.2 / +6.0 | 2.0 | - |
| +45 | 7.5 left | 20.1 / 15.4 / +9.9 | 24.1 / 8.7 / +3.2 | 2.0 | - |
| +50 | 11.8 left | 25.7 / 20.0 / +14.5 | 27.7 / 8.6 / +3.1 | 2.0 | - |

### B - plus one side clip moved on the steep types -> all centred (all checks ok: True)

| type | M offset from gap middle | left: centreline in / corner min / deeper than now | right: centreline in / corner min / deeper than now | min clearance to internals | clip moved |
|---|---|---|---|---|---|
| 0 | 0 | 10.6 / 8.2 / +0.6 | 10.9 / 8.5 / +0.9 | 4.7 | - |
| +12 | 0.1 left | 10.0 / 9.4 / +0.0 | 12.6 / 8.1 / +2.6 | 4.1 | - |
| -14 | 0 | 12.9 / 8.0 / +2.5 | 10.1 / 9.8 / +0.1 | 3.9 | - |
| +25 | 0 | 10.1 / 8.7 / +0.1 | 16.7 / 9.2 / +3.7 | 2.7 | - |
| -27 | 0 | 17.1 / 9.2 / +3.7 | 10.5 / 8.8 / +0.5 | 2.5 | - |
| +38 | 0 | 11.4 / 7.9 / +1.4 | 24.3 / 12.5 / +7.0 | 2.1 | right 2.4 mm (window y 94->96) |
| -40 | 0 | 25.5 / 12.9 / +7.4 | 12.0 / 8.2 / +2.0 | 2.1 | left 3.0 mm (window y 93->96) |
| +45 | 0 | 12.6 / 7.9 / +2.4 | 31.6 / 16.2 / +10.7 | 2.0 | right 5.4 mm (window y 89->94) |
| +50 | 0 | 13.9 / 8.2 / +2.7 | 39.6 / 20.4 / +14.9 | 2.1 | right 9.1 mm (window y 84->92) |

3D gap from the channel stubs to motor / straps / coupler / crank / ring: >= 4.5 mm in every type (they all sit below z 28.5, the channel band is z 33..50).
