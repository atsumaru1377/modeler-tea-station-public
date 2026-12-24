import bpy, math
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Euler, Vector
from itertools import combinations
root = Path.cwd()
def mesh(name, loc, axis=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=str(root/(name+".stl")))
    obj = bpy.context.object
    rot = Euler(axis).to_matrix()
    pts = [rot @ v.co + Vector(loc) for v in obj.data.vertices]
    return BVHTree.FromPolygons(pts,[p.vertices[:] for p in obj.data.polygons])
def clear(a,b):
    hits = a.overlap(b)
    assert not hits, len(hits)

from itertools import product
def envelope(lows,highs):
    from itertools import product
    points=list(product(*zip(lows,highs)))
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return BVHTree.FromPolygons(points,faces)



from itertools import combinations
lower=mesh("teabag_full_body",(0,0,0))
top=mesh("teabag_full_roof",(0,0,75.82))
clear(lower,top)
clear(mesh("roof",(0,0,-6.02)),lower)
for dy in (0,-20,-40,-60,-75,-90,-119):
    bucket=mesh("teabag_full_drawer",(0,dy,6.02))
    fb=mesh("divider_front_back",(86.7,8.15+dy,9.65),(math.pi/2,0,math.pi/2))
    lr=mesh("divider_left_right",(10.45,63.85+dy,9.65),(math.pi/2,0,0))
    for a,b in combinations((bucket,fb,lr),2):
        clear(a,b)
    for part in (bucket,fb,lr):
        clear(lower,part)
        clear(top,part)
    for x in (14,92):
        for y in (11,66):
            sample=envelope((x,y+dy,9.72),(x+70,y+dy+48,72))
            for part in (bucket,fb,lr):
                clear(sample,part)
for y in (0,62):
    for name in ("tea_half_4","filter_half_body","teabag_half_body"):
        ob=mesh(name,(0,y,84.24))
        clear(top,ob)
        for x in (9,167):
            for yy in (10,52):
                key=mesh("half_stack_key",(x-6,y+yy-5,80.45))
                clear(top,key)
                clear(ob,key)
for name in ("can_body","teabag_full_body"):
    ob=mesh(name,(0,0,84.24))
    clear(top,ob)
    for x in (9,167):
        for y in (10,114):
            k=mesh("half_stack_key",(x-6,y-5,80.45))
            clear(ob,k)
            clear(top,k)
print("PASS drawer, cross, four interiors, top + full and half modules")
