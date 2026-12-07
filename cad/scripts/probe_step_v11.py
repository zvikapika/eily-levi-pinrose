"""probe: which step of mesh_to_solid hangs for a cover (sew / solid / unify / valid / fix)."""
import sys, time
import trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pinrose_v11 as P11
from build123d import Solid
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
tn = sys.argv[1]
tol = float(sys.argv[2]) if len(sys.argv) > 2 else 1e-3
t = time.time()
m = trimesh.load(P11.OUT / "asm" / f"cover_{tn}.stl")
if len(sys.argv) > 3:
    m.merge_vertices(digits_vertex=int(sys.argv[3]))
    m.update_faces(m.nondegenerate_faces(height=1e-6))
    m.remove_unreferenced_vertices()
    print("merged: watertight", m.is_watertight, "vol", m.volume, flush=True)
print("faces", len(m.faces), flush=True)
sew = BRepBuilderAPI_Sewing(tol)
V = m.vertices
for f in m.faces[m.area_faces > 1e-7]:
    poly = BRepBuilderAPI_MakePolygon(*[gp_Pnt(*map(float, V[i])) for i in f], True)
    face = BRepBuilderAPI_MakeFace(poly.Wire(), True)
    if face.IsDone():
        sew.Add(face.Face())
sew.Perform()
print("sewn", f"{time.time() - t:.1f}", flush=True)
ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
mk = BRepBuilderAPI_MakeSolid(); n = 0
while ex.More():
    mk.Add(TopoDS.Shell(ex.Current())); ex.Next(); n += 1
print("shells", n, f"{time.time() - t:.1f}", flush=True)
s0 = Solid(mk.Solid())
print("raw valid", s0.is_valid, f"{time.time() - t:.1f}", flush=True)
u = ShapeUpgrade_UnifySameDomain(mk.Solid(), True, True, True); u.Build()
s = Solid(u.Shape())
print("unified", f"{time.time() - t:.1f}", flush=True)
print("valid", s.is_valid, f"{time.time() - t:.1f}", flush=True)
