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



W, D, H = 192, 132, 172
STROKE = 62
SEATS = [(x,y) for x in (4,188) for y in (14,117)]
BAG = float(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else 10
if not 1 <= BAG <= 11:
    raise ValueError("Bag thickness must be 1–11 mm for this pull-out stroke")

def box(x,y,w,d,lo,hi):
    return extrusion("box",[(x,y),(x+w,y),(x+w,y+d),(x,y+d)],lo,hi)

def chassis(height, floor):
    obj = rounded(0,0,W,D,6,0,height)
    cut(obj,rounded(7,-15,W-14,144,3,4 if floor else -1,height+1))
    for y in (16,54,92):
        shape = rounded_profile([(y,30),(y+12,18),(y+25,31),
                                 (y+25,height-35),(y+12,height-22),(y,height-34)],9)
        window = extrusion("light",shape,-W-1,1,True)
        window.rotation_euler.z = math.pi/2
        cut(obj,window)
    for x,y in SEATS:
        cut(obj,box(x-2.9,y-2.9,5.8,5.8,-1,4.6))
        add(obj,pin(x,y,5, height-.3,height+4))
    # Paired slots at each seam for ties, also available for restraint.
    for z in (7,height-17):
        for x in (47,142):
            cut(obj,extrusion("tie",[(x,z),(x+4,z),(x+4,z+10),(x,z+10)],126,134,True))
    if floor:
        for x in (17,175):
            cut(obj,pin(x,61,5.3,-1,5))
        for x,sgn in ((6.6,1),(185.4,-1)):
            profile=[(x,9.4),(x+sgn*5.2,11.8),(x+sgn*5.2,14.4),(x,14.4)]
            add(obj,extrusion("runner",profile,5,117,True))
    return obj

def carrier():
    obj=rounded(8,1,176,127,4,0,5)
    add(obj,rounded(69,1.4,54,3,1.4,4.6,15))
    for x in (17,175):
        cut(obj,rounded(x-2.9,58.1,5.8,67.8,2.89,-1,6))
    return obj

def rim(x,y,w,d,r,wall,lo,hi):
    outer=rounded(x,y,w,d,r,lo,hi)
    cut(outer,rounded(x+wall,y+wall,w-2*wall,d-2*wall,max(.6,r-wall),lo-1,hi+1))
    return outer

frame=finish(chassis(H,True),"frame")
riser=finish(chassis(132,False),"height_ring")
stop=pin(0,0,8,0,2)
add(stop,pin(0,0,4.85,1.8,10.6))
finish(stop,"travel_pin")
bpy.data.objects.remove(stop,do_unlink=True)

can=carrier()
add(can,rim(38,8,116,116,7,3,4.7,10))
finish(can,"can_drawer")

tea=carrier()
pitch=BAG+7
for i in range(4):
    y=4+pitch*i
    bottom=5+32*min(i,2)
    if i in (1,2):
        add(tea,rounded(25,y-.2,142,pitch+.4,3,4.6,bottom))
    high=bottom+48
    profile=rounded_profile([(25,4.6),(167,4.6),(167,high),(155,high),
                             (141,high-23),(51,high-23),(37,high),(25,high)],6)
    add(tea,extrusion("leaf",profile,y,y+4,True))
    if i<3:
        for x in (30,159):
            add(tea,rounded(x,y+2,3,pitch,1.4,bottom-.3,bottom+12))
finish(tea,"tea_drawer")

legacy=carrier()
add(legacy,rim(12,1.9,168,55,3,2,4.7,12))
finish(legacy,"original_case_drawer")
case=carrier()
case_wall=rim(15,3,162,52,7,2.8,4.7,151)
cut(case_wall,extrusion("access",rounded_profile([(47,160),(47,150),(59,133),(133,133),
                                                  (145,150),(145,160)],7),0,8,True))
add(case,case_wall)
finish(case,"filter_drawer")
lid=rim(12.3,.3,167.4,57.4,9.7,2.3,0,10)
add(lid,rounded(12.3,.3,167.4,57.4,9.7,0,2.8))
apron=rounded_profile([(43,2),(149,2),(149,9),(134,22),(58,22),(43,9)],5)
add(lid,extrusion("apron",apron,.6,2.3,True))
finish(lid,"filter_cap")
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.world.color = (.42,.42,.42)

def pigment(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*color,1)
    mat.diffuse_color = (*color,1)
    return mat



green = pigment("Mineral green",(.18,.27,.225))
stone = pigment("Warm porcelain",(.60,.54,.44))

def color(obj,mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for f in obj.data.polygons:
        f.material_index=0
for obj in (frame,riser):
    color(obj,green)
for obj in (tea,case,can,lid):
    color(obj,stone)
legacy.hide_render=True
def duplicate(obj):
    other=obj.copy()
    bpy.context.scene.collection.objects.link(other)
    return other
frame2=duplicate(frame)
frame3=duplicate(frame)
# Middle tea stage, with the filter above it.
frame2.location.z=H
frame3.location.z=2*H+132
riser.location.z=2*H
can.location.z=4
tea.location.z=H+4
case.location.z=2*H+136
lid.rotation_euler.y=math.pi
lid.location=(192,0,case.location.z+153.8)
example=pin(96,66,106,9,152)
color(example,pigment("Canister",(.26,.18,.12)))
bags=[]
for i in range(3):
    z=tea.location.z+5+32*i
    bag=rounded(36,9.5+pitch*i,120,BAG,min(2.6,BAG*.45),z,z+220)
    color(bag,pigment("Pouch",(.59-.05*i,.44+.025*i,.28+.04*i)))
    bags.append(bag)
def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=4000,location=(88,66,-.1))
bpy.context.object.data.materials.append(pigment("Background",(.69,.66,.6)))
for loc,power,size in [((-240,-240,560),4800000,330),((380,160,440),2500000,270)]:
    bpy.ops.object.light_add(type="AREA",location=loc)
    lamp = bpy.context.object
    lamp.data.energy = power
    lamp.data.size = size
    aim(lamp,(88,66,140))
bpy.ops.object.camera_add(location=(390,-550,390))
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.clip_end = 3000
cam.data.ortho_scale = 420
scene.camera = cam
aim(cam,(88,46,154))

cam.data.ortho_scale = 530
cam.location = (375,-540,395)
aim(cam,(88,62,166))
def render(name):
    bpy.context.view_layer.update()
    scene.render.filepath = str(ROOT/(name+".png"))
    bpy.ops.render.render(write_still=True)

cam.location=(455,-780,610)
cam.data.ortho_scale=905
aim(cam,(96,53,320))
render("tea_middle")
tea.location.y=-STROKE
for ob in bags:
    ob.location.y=-STROKE
render("tea_access")
# Swap complete levels; show the same filter unit below the tea rack.
frame2.location.z=H
frame3.location.z=2*H
riser.location.z=3*H
case.location.z=H+4
lid.location.z=case.location.z+153.8
tea.location=(0,0,2*H+4)
for ob in bags:
    ob.location=(0,0,H)
render("filter_middle")
