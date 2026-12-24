"""Generate compact drawer station in Blender. Coordinates in millimetres."""
import sys
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import mesh_harness as mh
mh.setup_scene()

def extrusion(name, points, low, high, front=False):
    def position(p, h):
        return (p[0], h, p[1]) if front else (*p,h)
    n = len(points)
    verts = [position(p,h) for h in (low,high) for p in points]
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    return mh.link_with_outward_normals(name,mesh)


def rounded(x,y,w,d,r,lo,hi):
    pts = []
    for cx,cy,start in [(x+w-r,y+r,-90),(x+w-r,y+d-r,0),
                        (x+r,y+d-r,90),(x+r,y+r,180)]:
        for i in range(13):
            a = math.radians(start+i*7.5)
            pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return extrusion("rounded",pts,lo,hi)


def combine(obj,tool,mode):
    mod = obj.modifiers.new(mode,"BOOLEAN")
    mod.operation = mode
    mod.solver = "EXACT"
    mod.object = tool
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)


def key_outline(play=0):
    # 8 mm each side of seam, wider at the ends to resist separation.
    a,b,h = 3.8+play,6.6+play,8+play
    return [(-b,-h),(b,-h),(a,0),(b,h),(-b,h),(-a,0)]



def add(obj, tool):
    combine(obj, tool, "UNION")


def cut(obj, tool):
    combine(obj, tool, "DIFFERENCE")


def finish(obj, name):
    bpy.context.view_layer.update()
    obj.name = name
    checks = mh.check_mesh(obj)
    print(name, mh.check_export(mh.export_stl(obj, ROOT/(name+".stl")), checks))
    return obj


def load(name):
    bpy.ops.wm.stl_import(filepath=str(ROOT/(name+".stl")))
    return bpy.context.object


def pin(x,y,d,lo,hi):
    pts = [(x+d/2*math.cos(a*math.tau/48),y+d/2*math.sin(a*math.tau/48))
           for a in range(48)]
    return extrusion("pin",pts,lo,hi)



def rounded_profile(points, distance=5):
    """Quadratic corner transitions, capped at a third of adjacent edge lengths."""
    from mathutils import Vector
    result = []
    pts = [Vector(p) for p in points]
    for i,b in enumerate(pts):
        a,c = pts[i-1],pts[(i+1)%len(pts)]
        r = min(distance,(a-b).length/3,(c-b).length/3)
        start = b+(a-b).normalized()*r
        end = b+(c-b).normalized()*r
        for j in range(9):
            u = j/8
            result.append(tuple((1-u)**2*start + 2*u*(1-u)*b + u*u*end))
    return result





PINS=[(x,y) for x in (9,167) for y in (10,52)]
def footprint(z0,z1):
    return rounded(.2,.2,175.6,61.6,5.8,z0,z1)
def sockets(obj,lo,hi):
    for x,y in PINS:
        cut(obj,rounded(x-6.4,y-5.4,12.8,10.8,2.4,lo,hi))
def base():
    obj=footprint(0,6)
    sockets(obj,-1,3.8)
    for x in (41,135):
        for y in (0,62):
            outline=[(x+u,y+v) for u,v in key_outline(.32)]
            cut(obj,extrusion("join",outline,-1,3.4))
    return obj

tea=base()
wall=2.6
pitch=14.6
for i in range(5):
    y=.5+i*pitch
    z=6+11*min(i,3)
    if i in (1,2,3):
        add(tea,rounded(19,y-.15,138,pitch+.3,2.8,5.6,z))
    top=z+(64 if i==4 else 54)
    shape=rounded_profile([(19,5.7),(157,5.7),(157,top),(145,top),
                           (130,top-22),(46,top-22),(31,top),(19,top)],7)
    add(tea,extrusion("divider",shape,y,y+wall,True))
    if i<4:
        for x in (22.5,150.5):
            add(tea,rounded(x,y+1.3,3,pitch,1.45,z-.4,z+16))
finish(tea,"tea_half_4")

SCREWS=[(x,y) for x in (4.2,171.8) for y in (22,40)]
def drawer_body(name,height):
    obj=base()
    for x in (.4,168.3):
        add(obj,rounded(x,2,7.3,57.5,3,5.7,height))
    add(obj,rounded(1.3,57.7,173.4,4.1,2,5.7,height))
    for x,y in SCREWS:
        cut(obj,pin(x,y,2.6,height-13,height+1))
    return finish(obj,name)

drawer_body("filter_half_body",160)
drawer_body("teabag_half_body",75.8)
roof=footprint(0,8.4)
sockets(roof,4.6,9)
for x,y in SCREWS:
    cut(roof,pin(x,y,3.5,-1,9))
    cut(roof,pin(x,y,6.4,5.7,9))
finish(roof,"filter_half_roof")
plug=finish(rounded(0,0,12,10,2,0,6.9),"half_stack_key")
bpy.data.objects.remove(plug,do_unlink=True)

tray=rounded(8.6,1,158.8,55.8,4,0,147)
cut(tray,rounded(11.4,3.8,153.2,50.2,1.5,3.6,149))
shape=rounded_profile([(32,154),(32,146),(46,126),(130,126),(144,146),(144,154)],7)
cut(tray,extrusion("pull",shape,-1,5,True))
finish(tray,"filter_half_tray")

# Closed-front sachet drawer with an integral sloped pull and lift-out partition.
small=rounded(8.6,6.3,158.8,50.5,4,0,68.8)
cut(small,rounded(11.4,9.1,153.2,44.9,1.6,3.6,70))
cut(small,rounded(86.35,7.8,3.3,47.5,.5,3.6,70))
pull=extrusion("finger ledge",rounded_profile([(6.7,41),(6.7,54),(.9,54),
                                               (.9,47)],1.1),-113,-63,True)
pull.rotation_euler.z=math.pi/2
add(small,pull)
finish(small,"teabag_half_drawer")
# Printed flat; rotate around Y by -90 degrees for use in the center grooves.
finish(rounded(0,0,63,46.8,1.7,0,2.6),"teabag_divider")

def full_plate(low,high):
    return rounded(0,0,176,124,6,low,high)

def full_sockets(obj,low,high):
    for x in (9,167):
        for y in (10,52,72,114):
            cut(obj,rounded(x-6.4,y-5.4,12.8,10.8,2.4,low,high))

mounts=[(x,y) for x in (4.2,171.8) for y in (22,102)]
full=full_plate(0,6)
full_sockets(full,-1,3.8)
for x in (0,176):
    for y in (41,83):
        cut(full,extrusion("side key",[(x+v,y+u) for u,v in key_outline(.32)],-1,3.4))
for x in (.4,168.3):
    add(full,rounded(x,2,7.3,119.5,3,5.7,75.8))
add(full,rounded(1.3,119.7,173.4,4.1,2,5.7,75.8))
for x,y in mounts:
    cut(full,pin(x,y,2.6,62.8,77))
finish(full,"teabag_full_body")

top=full_plate(0,8.4)
full_sockets(top,4.6,9)
for x,y in mounts:
    cut(top,pin(x,y,3.5,-1,9))
    cut(top,pin(x,y,6.4,5.7,9))
finish(top,"teabag_full_roof")

bucket=rounded(8.6,6.3,158.8,112.5,4,0,68.8)
cut(bucket,rounded(11.4,9.1,153.2,106.9,1.6,3.6,70))
cut(bucket,rounded(86.35,7.8,3.3,109.5,.5,3.6,70))
cut(bucket,rounded(10.1,60.9,155.8,3.3,.5,3.6,70))
lip=extrusion("finger ledge",rounded_profile([(6.7,41),(6.7,54),(.9,54),(.9,47)],1.1),-113,-63,True)
lip.rotation_euler.z=math.pi/2
add(bucket,lip)
finish(bucket,"teabag_full_drawer")

def partition(name,length,slot_bottom,slot_top):
    obj=rounded(0,0,length,63,1.5,0,2.6)
    cut(obj,rounded(length/2-1.65,slot_bottom,3.3,slot_top-slot_bottom,.4,-1,3.6))
    return finish(obj,name)

partition("divider_front_back",108.8,31,64)
partition("divider_left_right",155.1,-1,32.2)
