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


full=mesh("roof",(0,0,0))
for y in (0,62):
    for kind in ("tea_half_4","rear_step_44","filter_half_body"):
        clear(full,mesh(kind,(0,y,6.02)))
riser=mesh("rear_step_44",(0,62,6.02))
tea=mesh("tea_half_4",(0,62,50.04))
clear(riser,tea)
front=mesh("tea_half_4",(0,0,6.02))
clear(front,riser)
rear_filter=mesh("filter_half_body",(0,62,6.02))
clear(front,rear_filter)
for i in range(4):
    y=9.1+14.6*i
    z=12.05+11*i
    for lift in (0,1,5,15,40,70):
        clear(front,envelope((28,y-5,z+lift),(148,y+5,z+220+lift)))
case=mesh("filter_half_body",(0,0,0))
cap=mesh("filter_half_roof",(0,0,160.02))
clear(case,cap)
for dy in (0,-14,-28,-42,-56,-60):
    tray=mesh("filter_half_tray",(0,dy,6.02))
    clear(case,tray)
    clear(cap,tray)
    clear(tray,envelope((15,12+dy,9.7),(161,46+dy,149.7)))
for x in (9,167):
    for y in (10,52):
        k=mesh("half_stack_key",(x-6,y-5,164.65))
        clear(cap,k)
        clear(mesh("filter_half_body",(0,0,168.44)),k)
        clear(mesh("tea_half_4",(0,0,168.44)),k)
# Full-width component supported across two matching half cases.
upper=mesh("can_body",(0,0,168.44))
for y in (0,62):
    clear(upper,mesh("filter_half_roof",(0,y,160.02)))
for x in (9,167):
    for y in (10,114):
        clear(upper,mesh("half_stack_key",(x-6,y-5,164.65)))
print("PASS mixed and eight-bag assembly, four pouch clearances, paper envelope, drawer and stack keys")
small=mesh("teabag_half_body",(0,0,0))
small_cap=mesh("filter_half_roof",(0,0,75.82))
clear(small,small_cap)
for dy in (0,-10,-20,-30,-40,-50,-60):
    tray=mesh("teabag_half_drawer",(0,dy,6.02))
    divider=mesh("teabag_divider",(89.3,8.15+dy,9.64),(0,-math.pi/2,0))
    for ob in (tray,divider):
        clear(small,ob)
        clear(small_cap,ob)
    clear(divider,tray)
    for x in (22,99):
        sample=envelope((x,14+dy,9.7),(x+62,40+dy,69.7))
        clear(tray,sample)
        clear(divider,sample)
for upper_name in ("filter_half_body","teabag_half_body","tea_half_4"):
    ob=mesh(upper_name,(0,0,84.24))
    clear(small_cap,ob)
    for x in (9,167):
        for y in (10,52):
            k=mesh("half_stack_key",(x-6,y-5,80.45))
            clear(small_cap,k)
            clear(ob,k)
print("PASS sachet drawer motion, divider, sample envelopes, shared stack interface")
