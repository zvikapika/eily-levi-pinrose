"""STEP for Pinrose v8 (cover frame): assembly (with the tilt 0 / +-20 pass-through channel test bodies) + cover and bracket alone. Printed parts are sewn from the
print meshes (same geometry as the STLs); motor / coupler / crank are B-rep placeholders (as v6)."""
import sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v9 as P9
from build123d import Solid, Compound, export_step, Color
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain


def mesh_to_solid(m):
    """same as step_v6.mesh_to_solid (step_v6 exports on import, so it is copied, not imported)."""
    from OCP.ShapeFix import ShapeFix_Shape
    sew = BRepBuilderAPI_Sewing(1e-3)
    V = m.vertices
    for f in m.faces[m.area_faces > 1e-7]:
        poly = BRepBuilderAPI_MakePolygon(*[gp_Pnt(*map(float, V[i])) for i in f], True)
        face = BRepBuilderAPI_MakeFace(poly.Wire(), True)
        if face.IsDone():
            sew.Add(face.Face())
    sew.Perform()
    ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    mk = BRepBuilderAPI_MakeSolid()
    while ex.More():
        mk.Add(TopoDS.Shell(ex.Current())); ex.Next()
    u = ShapeUpgrade_UnifySameDomain(mk.Solid(), True, True, True); u.Build()
    s = Solid(u.Shape())
    if not s.is_valid:
        fx = ShapeFix_Shape(s.wrapped); fx.Perform()
        s = Solid(fx.Shape())
    return s


t = time.time()
A = P9.OUT / "asm"
cols = dict(cover=(0.95, 0.94, 0.91), bracket=(0.91, 0.89, 0.85), strap=(0.97, 0.96, 0.94), strap2=(0.97, 0.96, 0.94),
            ring=(0.94, 0.91, 0.86))
labels = {"cover": "pinrus_v9_cover_band", "bracket": "pinruswall_v9_bracket", "strap": "motor_strap_v9_a",
          "strap2": "motor_strap_v9_b", "ring": "pinruso_ring"}
children = []
for n in labels:
    s = mesh_to_solid(trimesh.load(A / f"{n}.stl"))
    s.label = labels[n]; s.color = Color(*cols[n])
    print(n, "valid", s.is_valid, "vol", round(s.volume, 1), f"{time.time() - t:.1f}s")
    children.append(s)
d = P.derived(); zA = P.MOTOR_AXIS_Z
ph = dict(
    motor_placeholder_D22x55=P.ycyl(P.AXIS_X, zA, P.MOTOR_D, P.Y_FACE, d["y_rear"]) + P.ycyl(P.AXIS_X, zA, P.FLANGE_D, P.Y_FACE - P.FLANGE_L, P.Y_FACE)
    + P.ycyl(P.AXIS_X, zA, P.SHAFT_D, P.Y_FACE - P.FLANGE_L - P.SHAFT_L, P.Y_FACE - P.FLANGE_L),
    coupler_placeholder=P.ycyl(P.AXIS_X, zA, P.COUPLER_D, d["cpl0"], d["cpl1"]),
)
colsp = dict(motor_placeholder_D22x55=(0.62, 0.64, 0.67), coupler_placeholder=(0.79, 0.64, 0.23))
for k, v in ph.items():
    v.label = k; v.color = Color(*colsp[k]); children.append(v)
cr = mesh_to_solid(trimesh.load(A / "crank.stl")); cr.label = "crank_wire_placeholder"; cr.color = Color(0.2, 0.2, 0.2)
children.append(cr)
for tk in ("+0", "+20", "-20"):            # pass-through channel pairs (tilt 0 / +-20), both ends 10 mm in
    for k in ("left", "right"):
        s = mesh_to_solid(trimesh.load(A / f"channel_pass{tk}_{k}.stl")); s.label = f"channel_17x17_pass_tilt{tk}_{k}"
        s.color = Color(0.5, 0.7, 0.85)
        children.append(s)
export_step(Compound(children=children, label="pinrose_unit_v9"), P9.OUT / "pinrose_v9_assembly.step")
print("assembly step", f"{time.time() - t:.1f}s")
for n, lab, fn in (("cover", "pinrus_v9_cover_band", "pinrus_v9.step"), ("bracket", "pinruswall_v9_bracket", "pinruswall_v9.step")):
    s = mesh_to_solid(trimesh.load(A / f"{n}.stl")); s.label = lab; s.color = Color(*cols[n])
    print(n, "valid", s.is_valid)
    export_step(s, P9.OUT / fn)
print("step ok", f"{time.time() - t:.1f}s")
