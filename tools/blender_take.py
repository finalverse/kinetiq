"""Run in Blender factory mode. Import and evaluate one KINETIQ GLB."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
import numpy as np

args = sys.argv[sys.argv.index("--")+1:]
source, directory = map(Path, args[:2])
directory.mkdir(mode=0o700, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
result = bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=False)
assert "FINISHED" in result
character, = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons)==74000]
rig, = [o for o in scene.objects if o.type == "ARMATURE"]
keys = character.data.shape_keys.key_blocks
assert len(rig.data.bones)==88 and len(keys)==6 and len(character.data.polygons)==74000
assert character.data.uv_layers and len(character.data.materials)==1
info = dict(blender=bpy.app.version_string, bones=len(rig.data.bones),
            vertices=len(character.data.vertices), keys=[k.name for k in keys], samples={})
scene.frame_start = 0
scene.frame_end = int(round(rig.animation_data.action.frame_range[1]))
for n in sorted(set([0,scene.frame_end]+[int(i) for i in args[2:]])):
    scene.frame_set(n)
    mesh = character.evaluated_get(bpy.context.evaluated_depsgraph_get())
    xyz = np.empty(len(mesh.data.vertices)*3,"f4")
    mesh.data.vertices.foreach_get("co",xyz)
    mat = np.array(mesh.matrix_world)
    world = xyz.reshape(-1,3)@mat[:3,:3].T + mat[:3,3]
    np.save(directory/f"{n}.npy",world[:,[0,2,1]]*[1,1,-1])
    info["samples"][n] = [k.value for k in keys[1:]]
(directory/"evaluation.json").write_text(json.dumps(info,indent=2))
print("KINETIQ_IMPORT", info, flush=True)


def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


for pos,power,size,tint in [((-3,-3,4),260,3.0,(1,.86,.7)), ((2,-3,3),150,4,(.67,.82,1)),
                            ((1,1,3),360,1.4,(.64,.87,1))]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    source_light = bpy.context.object
    source_light.data.energy,source_light.data.size,source_light.data.color = power,size,tint
    aim(source_light,(0,0,1.3))
# Derive a full-height studio frame from the actor, including raised hands.
scene.frame_set(min(45,scene.frame_end))
points = [character.matrix_world @ Vector(p) for p in
          character.evaluated_get(bpy.context.evaluated_depsgraph_get()).bound_box]
floor, top = min(p.z for p in points), max(p.z for p in points)
center = (top+floor)/2
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,floor-.0005))
ground = bpy.context.object
ground.name = "Studio ground"
material = bpy.data.materials.new("Graphite")
material.diffuse_color = (.038, .064, .079, 1.)
material.use_nodes = True
material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.053,.092,.118,1)
ground.data.materials.append(material)
bpy.ops.object.camera_add(location=(.61,-(top-floor)*2.37,center+.48))
scene.camera=bpy.context.object
scene.camera.data.lens=68
aim(scene.camera,(.065,0,center))
scene.world = bpy.data.worlds.new("Slate")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.075,.11,.15,1)
scene.frame_set(min(45,scene.frame_end))
scene.render.engine="CYCLES"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=880
scene.render.resolution_y=1120
scene.render.resolution_percentage=100
scene.render.filepath=str(directory/"frame.png")
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(directory/"Performance.blend"))
bpy.ops.render.render(write_still=True)
