"""STEP for Pinrose v14 (cover frame): assembly of type -40 (cover + its bracket + 2 closure screws + straps + ring + placeholders +
its two channel ends) + each of the 7 covers and 7 brackets alone. Printed parts are sewn from the print meshes (= the STLs)."""
import sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v14 as P14
from build123d import Solid, Compound, export_step, Color
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain


def mesh_to_solid(m):
    """= step_v12.mesh_to_solid (that module runs its export on import): merge vertices to 1e-3, sew, solid, unify."""
    from OCP.ShapeFix import ShapeFix_Shape
    m = m.copy()
    v0 = m.volume
    m0 = m.copy()
    m.merge_vertices(digits_vertex=3)
    m.update_faces(m.nondegenerate_faces(height=1e-6))
    m.remove_unreferenced_vertices()
    if not (m.is_watertight and abs(m.volume - v0) < 0.05):
        m = m0
    assert m.is_watertight, "input mesh not watertight"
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
A = P14.OUT / "asm"
TN = "m40"
cols = dict(cover=(0.95, 0.94, 0.91), bracket=(0.91, 0.89, 0.85), strap=(0.97, 0.96, 0.94), ring=(0.94, 0.91, 0.86), screw=(0.35, 0.39, 0.44))
children = []
for fn, lab, col in ((f"cover_{TN}", f"cover_{TN}_v14", "cover"), (f"bracket_{TN}", f"pinruswall_{TN}_v14", "bracket"),
                     (f"screw_{TN}_round_end", "screw_ST2.9x9.5_round_end", "screw"), (f"screw_{TN}_tip", "screw_ST2.9x9.5_tip", "screw"),
                     ("strap", "motor_strap_a", "strap"), ("strap2", "motor_strap_b", "strap"), ("ring", "pinruso_ring", "ring")):
    s = mesh_to_solid(trimesh.load(A / f"{fn}.stl"))
    s.label = lab; s.color = Color(*cols[col])
    print(fn, "valid", s.is_valid, "vol", round(s.volume, 1), f"{time.time() - t:.1f}s", flush=True)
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
for sd in ("left", "right"):
    s = mesh_to_solid(trimesh.load(A / f"channel_{TN}_{sd}.stl")); s.label = f"channel_17x17_end_{sd}_{TN}"; s.color = Color(0.5, 0.7, 0.85)
    children.append(s)
export_step(Compound(children=children, label=f"pinrose_unit_v14_{TN}"), P14.OUT / f"pinrose_v14_assembly_{TN}.step")
print("assembly step", f"{time.time() - t:.1f}s", flush=True)
for tn in P14.TYPES:
    for fn, out, col in ((f"cover_{tn}", f"cover_{tn}.step", "cover"), (f"bracket_{tn}", f"pinruswall_{tn}.step", "bracket")):
        s = mesh_to_solid(trimesh.load(A / f"{fn}.stl")); s.label = out[:-5] + "_v14"; s.color = Color(*cols[col])
        print(fn, "valid", s.is_valid, f"{time.time() - t:.1f}s", flush=True)
        export_step(s, P14.OUT / out)
print("step ok", f"{time.time() - t:.1f}s")
