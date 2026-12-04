import numpy as np
from pathlib import Path
a = np.loadtxt(Path(__file__).resolve().parents[1] / "out_v9" / "_sections_v8_v9.csv", delimiter=",")
for lo, hi in ((20, 128), (44, 124), (20, 140)):
    m = (a[:, 0] >= lo) & (a[:, 0] <= hi)
    for nm, ca, ci in (("v8", 1, 2), ("v9", 3, 4)):
        b = a[m]; i = np.argmin(b[:, ci]); j = np.argmin(b[:, ca])
        print(lo, hi, nm, "minI", b[i, [0, ca, ci]], "minA", b[j, [0, ca, ci]])
