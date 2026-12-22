"""Re-verify the v18 brackets (unchanged files) against the v19 covers with the FULL v18 check suite (checks_v18.py, unchanged):
same clash checks, bracket-vs-cover interference outside the arc-snap preload zones, channel clearances, side-clip engagement /
hold / release / insertion, arc-snap preload. The only difference from the v18 run: the covers loaded are out_v19/cover_<t>.stl.
Writes out_v19/v18_bracket_recheck/checks.json (ALL_OK must be true)."""
import runpy, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pinrose_v18 as P18                     # BASE v17 (default), REF_LOG from out_v17 at import
assert P18.BASE == "v17"
O19 = HERE / "out_v19"
RC = O19 / "v18_bracket_recheck"              # copy of the v18 run directory (brackets, placeholders, logs)
REF = O19 / "v18_bracket_recheck_covers"      # the covers under test (v19) + the v17 channel/clip/snap json
for d in (RC, REF):
    if d.exists():
        shutil.rmtree(d)
shutil.copytree(HERE / "out_v18" / "asm", RC / "asm")
for f in ["build_log.json", "chans.json"] + [f"pinruswall_{t}.stl" for t in P18.TYPES]:
    shutil.copyfile(HERE / "out_v18" / f, RC / f)
REF.mkdir()
for t in P18.TYPES:
    shutil.copyfile(O19 / f"cover_{t}.stl", REF / f"cover_{t}.stl")
for f in ("chans.json", "build_log.json"):
    shutil.copyfile(HERE / "out_v17" / f, REF / f)
P18.OUT = RC
P18.REF_OUT = REF
runpy.run_path(str(HERE / "checks_v18.py"), run_name="__main__")
