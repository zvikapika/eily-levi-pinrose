"""STEP for Pinrose v10 (cover frame): assembly (type-0 cover + bracket + straps + ring + placeholders + the channel ends of
all 5 types) + each of the 5 covers and the bracket alone. Printed parts are sewn from the print meshes (same geometry as the STLs)."""
import sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v10 as P10
from build123d import Solid, Compound, export_step, Color
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain


def mesh_to_solid(m):
    """same as step_v9.mesh_to_solid (step_v9 exports on import, so it is copied, not imported)."""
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
A = P10.OUT / "asm"
cols = dict(cover_t0=(0.95, 0.94, 0.91), bracket=(0.91, 0.89, 0.85), strap=(0.97, 0.96, 0.94), strap2=(0.97, 0.96, 0.94),
            ring=(0.94, 0.91, 0.86))
labels = {"cover_t0": "cover_t0_v10", "bracket": "pinruswall_v10_bracket", "strap": "motor_strap_a",
          "strap2": "motor_strap_b", "ring": "pinruso_ring"}
children = []
for n in labels:
    s = mesh_to_solid(trimesh.load(A / f"{n}.stl"))
    s.label = labels[n]; s.color = Color(*cols[n])
    print(n, "valid", s.is_valid, "vol", round(s.volume, 1), f"{time.time() - t:.1f}s", flush=True)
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
for tn in P10.TYPES:                    # channel ends (40 mm outside the unit, square end inside) for every type
    for k in ("left", "right"):
        s = mesh_to_solid(trimesh.load(A / f"channel_{tn}_{k}.stl")); s.label = f"channel_17x17_type_{tn}_{k}"
        s.color = Color(0.5, 0.7, 0.85)
        children.append(s)
export_step(Compound(children=children, label="pinrose_unit_v10"), P10.OUT / "pinrose_v10_assembly.step")
print("assembly step", f"{time.time() - t:.1f}s", flush=True)
for n in [f"cover_{tn}" for tn in P10.TYPES] + ["bracket"]:
    s = mesh_to_solid(trimesh.load(A / f"{n}.stl")); s.label = labels.get(n, f"{n}_v10"); s.color = Color(*cols.get(n, cols["cover_t0"]))
    print(n, "valid", s.is_valid, flush=True)
    export_step(s, P10.OUT / ("pinruswall_v10.step" if n == "bracket" else f"{n}.step"))
print("step ok", f"{time.time() - t:.1f}s")
