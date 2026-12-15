import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import mystic as M
M.reset()
root = M.group("test_ring")
t1 = M.group("tier1", root)
M.cyl(0.32, 0.12, (0, 0, 0.06), M.stone(), t1, verts=8, bevel=0.015, name="base")
M.torus(0.26, 0.025, (0, 0, 0.16), M.gold(), t1, name="ring")
M.rune_ring(0.30, 10, 0.07, 0.11, M.glow("atlas"), t1)
t2 = M.group("tier2", root)
M.gem_mesh(0.12, (0, 0, 0.55), M.gem("atlas"), t2, name="gem")
M.finish("test_ring", target_z=0.3, dist=2.2)
