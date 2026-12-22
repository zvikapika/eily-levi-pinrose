"""STEP for Pinrose v19: the 9 covers (sewn from the print meshes = the STLs) + an m40 assembly (v19 cover + v18 bracket + straps + ring
+ motor/coupler placeholders). Bracket STEPs are the v18 ones (unchanged parts), copied."""
import shutil, sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v19 as P19
from build123d import Compound, export_step, Color
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from build123d import Solid


def mesh_to_solid(m):
    """= step_v17.mesh_to_solid (copied: step_v17 runs its export at import)."""
    from OCP.ShapeFix import ShapeFix_Shape
    m = m.copy(); v0 = m.volume; m0 = m.copy()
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
O = P19.OUT; A18 = P.HERE / "out_v18" / "asm"
cols = dict(cover=(0.95, 0.94, 0.91), bracket=(0.91, 0.89, 0.85), strap=(0.97, 0.96, 0.94), ring=(0.94, 0.91, 0.86))
TN = "m40"
children = []
for path, lab, col in ((O / f"cover_{TN}.stl", f"cover_{TN}_v19", "cover"), (A18 / f"bracket_{TN}.stl", f"pinruswall_{TN}_v18", "bracket"),
                       (A18 / "strap.stl", "motor_strap_a", "strap"), (A18 / "strap2.stl", "motor_strap_b", "strap"), (A18 / "ring.stl", "pinruso_ring", "ring")):
    s = mesh_to_solid(trimesh.load(path)); s.label = lab; s.color = Color(*cols[col]); children.append(s)
    print(lab, "valid", s.is_valid, f"{time.time() - t:.1f}s", flush=True)
d = P.derived(); zA = P.MOTOR_AXIS_Z
mot = P.ycyl(P.AXIS_X, zA, P.MOTOR_D, P.Y_FACE, d["y_rear"]) + P.ycyl(P.AXIS_X, zA, P.FLANGE_D, P.Y_FACE - P.FLANGE_L, P.Y_FACE) \
    + P.ycyl(P.AXIS_X, zA, P.SHAFT_D, P.Y_FACE - P.FLANGE_L - P.SHAFT_L, P.Y_FACE - P.FLANGE_L)
mot.label = "motor_placeholder_D22x55"; mot.color = Color(0.62, 0.64, 0.67); children.append(mot)
cp = P.ycyl(P.AXIS_X, zA, P.COUPLER_D, d["cpl0"], d["cpl1"]); cp.label = "coupler_placeholder"; cp.color = Color(0.79, 0.64, 0.23); children.append(cp)
export_step(Compound(children=children, label=f"pinrose_unit_v19_{TN}"), O / f"pinrose_v19_assembly_{TN}.step")
print("assembly step", f"{time.time() - t:.1f}s", flush=True)
for tn in P19.TYPES:
    s = mesh_to_solid(trimesh.load(O / f"cover_{tn}.stl")); s.label = f"cover_{tn}_v19"; s.color = Color(*cols["cover"])
    print(tn, "valid", s.is_valid, f"{time.time() - t:.1f}s", flush=True)
    export_step(s, O / f"cover_{tn}.step")
    shutil.copyfile(P.HERE / "out_v18" / f"pinruswall_{tn}.step", O / f"pinruswall_{tn}.step")
print("step ok", f"{time.time() - t:.1f}s")
