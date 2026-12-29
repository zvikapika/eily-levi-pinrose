"""Pinrose v21: the FULL v18 bracket / closure suite (checks_v20_suite.py, unchanged) run on the v21 parts: every v20 bracket
(unchanged) against the v21 cover of its type (v20 cover + the new nut slots / funnels / landings).
How: a suite folder out_v21/suite = the v20 build data (asm, build_log.json, chans.json, brackets) + the v21 covers; pinrose_v20.OUT is
pointed there before the v20 suite runs. Result copied to out_v21/checks_suite.json; ALL_OK must be true."""
import os, sys, json, runpy, shutil
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
O20, O21 = H / "out_v20", H / "out_v21"
S = O21 / "suite"
S.mkdir(parents=True, exist_ok=True)
if not (S / "asm").exists():
    os.symlink(O20 / "asm", S / "asm")
for n in ("build_log.json", "chans.json"):
    shutil.copyfile(O20 / n, S / n)
import pinrose_v21 as P21
for tn in P21.TYPES:
    shutil.copyfile(O20 / f"pinruswall_{tn}.stl", S / f"pinruswall_{tn}.stl")
    shutil.copyfile(O21 / f"cover_{tn}.stl", S / f"cover_{tn}.stl")
import pinrose_v20 as P20
P20.OUT = S
runpy.run_path(str(H / "checks_v20_suite.py"), run_name="__main__")
R = json.loads((S / "checks_suite.json").read_text())
R["v21_note"] = "checks_v20_suite.py run unchanged with the v21 covers (out_v21/suite = v20 build data + v21 covers)"
(O21 / "checks_suite.json").write_text(json.dumps(R, indent=1, default=float))
print("v21 suite ALL_OK", R["ALL_OK"], R["fails"])
