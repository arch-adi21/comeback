import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from looks import *
import looks

def build(c):
    r = c.root("demo")
    t1, t2, t3, t4, t5 = [c.tier(i) for i in range(1, 6)]
    cyl(0.4, 0.1, (0, 0, 0.05), c.m.stone(), t1, verts=8, bevel=0.01)
    cyl(0.18 * c.uni(0.8, 1.2), 0.6, (0, 0, 0.4), c.m.primary(), t1, verts=c.pick([6, 8]), bevel=0.01)
    gem_mesh(0.1, (0, 0, 0.82), c.m.gem(), t1)
    torus(0.3, 0.02, (0, 0, 0.2), c.m.metal(), t2)
    for i in range(3): gem_mesh(0.05, (0.3 * math.cos(i * 2.1), 0.3 * math.sin(i * 2.1), 0.3), c.m.gem(), t2)
    rune_ring(0.36, 8, 0.06, 0.11, c.m.glow(), t3)
    cyl(0.05, 0.4, (0.25, 0, 0.3), c.m.metal(), t3, verts=6)
    torus(0.4, 0.015, (0, 0, 0.95), c.m.metal(), t4, rot=(0.4, 0, 0))
    for i in range(6): sphere(0.03, (0.4 * math.cos(i), 0.4 * math.sin(i), 0.95 + 0.1 * math.sin(i)), c.m.glow(), t4)
    gem_mesh(0.2, (0, 0, 1.1), c.m.gem(2.0), t5, stretch=1.8)
    torus(0.55, 0.02, (0, 0, 0.25), c.m.metal(), t5)

looks.run("demo", "world", build, ["Spire", "Beacon", "Pillar"], default_seeds=range(0, 3), tags=("demo",))
