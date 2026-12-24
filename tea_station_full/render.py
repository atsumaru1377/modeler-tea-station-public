"""Render the three finished components from their delivered STLs."""
import math, bpy
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parent
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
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

def stl(name,mat,at=(0,0,0)):
    bpy.ops.wm.stl_import(filepath=str(ROOT/(name+".stl")))
    obj=bpy.context.object
    obj.location=at
    color(obj,mat)
    return obj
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


def picture(name,target,scale,dx=-350,dy=-820,dz=300):
    cam.location=Vector(target)+Vector((dx,dy,dz))
    cam.data.ortho_scale=scale
    aim(cam,target)
    scene.render.filepath=str(ROOT/(name+".png"))
    bpy.ops.render.render(write_still=True)

def bag_row(y,z):
    row=[]
    for i in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(88,y+9.1+14.6*i,z+116+11*i))
        bag=bpy.context.object
        bag.dimensions=(120,10,220)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        mod=bag.modifiers.new("packet edge","BEVEL")
        mod.width=1.8
        mod.segments=3
        color(bag,pigment("Packet",(.53-.04*i,.39+.02*i,.25+.04*i)))
        row.append(bag)
    return row

body=stl("teabag_full_body",green)
roof=stl("teabag_full_roof",green,(0,0,75.8))
bucket=stl("teabag_full_drawer",stone,(0,-105,6))
fb=stl("divider_front_back",green,(86.7,8.15-105,9.6))
fb.rotation_euler=(math.pi/2,0,math.pi/2)
lr=stl("divider_left_right",green,(10.45,63.85-105,9.6))
lr.rotation_euler=(math.pi/2,0,0)
scene.render.resolution_x=1000
scene.render.resolution_y=850
picture("full_drawer",(88,7,34),315,280,-610,570)
# Demonstrate a complete set with the drawer partially opened.
for ob in (body,roof,bucket,fb,lr):
    ob.location.z+=178
for ob in (bucket,fb,lr):
    ob.location.y+=43
stl("can_body",green)
stl("roof",green,(0,0,172))
stl("can_tray",stone,(0,0,6))
for x in (21,155):
    peg=stl("travel_pin",stone,(x,54,13.1))
    peg.rotation_euler.x=math.pi
bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=53,depth=143,location=(88,58.5,82.5))
color(bpy.context.object,pigment("Tin",(.31,.215,.13)))
z=262.2
stl("tea_half_4",green,(0,62,z))
bag_row(62,z)
stl("filter_half_body",green,(0,0,z))
stl("filter_half_roof",green,(0,0,z+160))
stl("filter_half_tray",stone,(0,0,z+6))
scene.render.resolution_x=830
scene.render.resolution_y=950
picture("station",(88,46,250),600,380,-800,345)
