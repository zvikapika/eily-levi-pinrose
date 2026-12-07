"""STEP for Pinrose v11 (cover frame): assembly (type +25 cover + bracket + straps + ring + placeholders + the 2 real channels
butting its stubs) + each of the 7 covers and the bracket alone. Printed parts are sewn from the print meshes (= the STLs)."""
import sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v11 as P11
from build123d import Solid, Compound, export_step, Color
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain


def mesh_to_solid(m):
    """as step_v10.mesh_to_solid, plus a pre-clean: the stub booleans leave a few 1e-6 mm edges / near-duplicate vertices that made
    BRepBuilderAPI_Sewing hang (> 25 min on cover_t0). Merging vertices to 1e-3 mm keeps the mesh watertight and the volume."""
    from OCP.ShapeFix import ShapeFix_Shape
    m = m.copy()
    v0 = m.volume
    m.merge_vertices(digits_vertex=3)
    m.update_faces(m.nondegenerate_faces(height=1e-6))
    m.remove_unreferenced_vertices()
    assert m.is_watertight and abs(m.volume - v0) < 0.05, (m.is_watertight, m.volume, v0)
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
A = P11.OUT / "asm"
cols = dict(cover_p25=(0.95, 0.94, 0.91), bracket=(0.91, 0.89, 0.85), strap=(0.97, 0.96, 0.94), strap2=(0.97, 0.96, 0.94),
            ring=(0.94, 0.91, 0.86))
labels = {"cover_p25": "cover_p25_v11", "bracket": "pinruswall_v11_bracket", "strap": "motor_strap_a",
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
for k in ("left", "right"):
    s = mesh_to_solid(trimesh.load(A / f"realchannel_p25_{k}.stl")); s.label = f"real_channel_17x17_60mm_p25_{k}"
    s.color = Color(0.5, 0.7, 0.85)
    children.append(s)
export_step(Compound(children=children, label="pinrose_unit_v11_p25"), P11.OUT / "pinrose_v11_assembly_p25.step")
print("assembly step", f"{time.time() - t:.1f}s", flush=True)
for n in [f"cover_{tn}" for tn in P11.TYPES] + ["bracket"]:
    s = mesh_to_solid(trimesh.load(A / f"{n}.stl")); s.label = labels.get(n, f"{n}_v11"); s.color = Color(*cols.get(n, cols["cover_p25"]))
    print(n, "valid", s.is_valid, flush=True)
    export_step(s, P11.OUT / ("pinruswall_v11.step" if n == "bracket" else f"{n}.step"))
print("step ok", f"{time.time() - t:.1f}s")
