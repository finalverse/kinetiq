"""Animated glTF 2.0 export. The portable mesh is a dressed derivative."""
import json
import struct

import numpy as np
from scipy.spatial.transform import Rotation

from .motion import MORPHS
from .state import digest
from .wardrobe import atlas, paint, png, surface, packed_uv


def padded(data, byte=b"\0"):
    return data + byte*((-len(data))%4)


class Binary:
    def __init__(self):
        self.data = bytearray()
        self.views = []
        self.accessors = []

    def view(self, data, target=None):
        info = dict(buffer=0, byteOffset=len(self.data), byteLength=len(data))
        if target:
            info["target"] = target
        self.views.append(info)
        self.data.extend(padded(data))
        return len(self.views)-1

    def add(self, x, kind, *, target=None, bounds=False, dtype="<f4"):
        a = np.ascontiguousarray(x, dtype=dtype)
        if not np.isfinite(a).all():
            raise ValueError("Nonfinite export")
        entry = dict(bufferView=self.view(a.tobytes(),target), count=len(a), type=kind,
                     componentType={"<f4":5126, "<u2":5123, "u1":5121}[dtype])
        if bounds:
            flat = a.reshape(len(a), -1)
            entry.update(min=flat.min(0).tolist(), max=flat.max(0).tolist())
        self.accessors.append(entry)
        return len(self.accessors)-1

    def pack(self, doc):
        doc.update(buffers=[dict(byteLength=len(self.data))], bufferViews=self.views,
                   accessors=self.accessors)
        text = padded(json.dumps(doc, separators=(",",":"), allow_nan=False).encode(), b" ")
        return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(text)+len(self.data), len(text), b"JSON")
                +text+struct.pack("<I4s",len(self.data),b"BIN\0")+self.data)


def portable_weights(weights):
    top = np.argsort(-weights.T, axis=1, kind="stable")[:, :8]
    w = np.take_along_axis(weights.T, top, axis=1)
    top[w == 0] = 0
    return top, w/w.sum(1, keepdims=True)


def animation(runtime, buf, cancelled, parents):
    # Sample cue boundaries exactly, while retaining a regular 30 Hz grid.
    ends = np.cumsum([c["ms"] for c in runtime.document["cues"]])
    times = np.unique(np.r_[np.arange(0, runtime.duration*3, 100)/3, ends])
    poses = []
    for t in times:
        if cancelled():
            raise InterruptedError
        poses.append(runtime.pose(float(t)))
    time = buf.add(times/1000, "SCALAR", bounds=True)
    angles = np.stack([p.angles for p in poses])
    from gnm.shape.gnm_deformation_rig import deformation_joint_transforms_world
    b = runtime.clip.engine.body
    n = len(poses)
    joints = np.broadcast_to(runtime.clip.joints, (n,*runtime.clip.joints.shape))
    control = b.joint_transforms_world(joints,b.world_aligned_to_bone_aligned_rotations(angles),
                                       np.zeros((n,3),"f4"))
    world = deformation_joint_transforms_world(joint_transforms=control, rotations=angles,
        bone_aligned_template_joint_orientations=b.bone_aligned_template_joint_orientations,
        deformation_rig=b.deformation_rig)
    tracks = []
    for j, parent in enumerate(parents):
        if parent < 0:
            continue
        # Helpers and driven control joints both carry twist. Recover their
        # actual relative transforms, including child offsets, from forward kinematics.
        inverse = world[:,parent,:3,:3].transpose(0,2,1)
        local = inverse @ world[:,j,:3,:3]
        offset = np.einsum("ijk,ik->ij",inverse,world[:,j,:3,3]-world[:,parent,:3,3])
        quat = Rotation.from_matrix(local).as_quat(canonical=True)
        if np.max(abs(quat[:,:3]))>1e-6:
            tracks.append((j,"rotation",buf.add(quat,"VEC4")))
        if np.max(abs(offset-offset[0]))>1e-6:
            tracks.append((j,"translation",buf.add(offset,"VEC3")))
    values = np.stack([p.face for p in poses]).ravel()
    tracks.append((len(parents),"weights",buf.add(values,"SCALAR")))
    return dict(name="Performance", samplers=[dict(input=time,output=a,interpolation="LINEAR")
                                             for _,_,a in tracks],
                channels=[dict(sampler=i,target=dict(node=j,path=k))
                          for i,(j,k,_) in enumerate(tracks)])


def glb(runtime, *, cancelled=lambda:False):
    if cancelled():
        raise InterruptedError
    clip, doc = runtime.clip, runtime.document
    e, buf = clip.engine, Binary()
    b = e.body
    verts = surface(clip, doc["garment"])
    triangles = b.triangles
    # Duplicate only UV seams. Smooth normals before splitting.
    face = verts[triangles]
    normals = np.zeros_like(verts)
    cross = np.cross(face[:,1]-face[:,0], face[:,2]-face[:,0])
    for corner in triangles.T:
        np.add.at(normals, corner, cross)
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-15)
    uv = packed_uv(b).reshape(-1,2)
    key = np.column_stack([triangles.ravel(),uv])
    _, first, ids = np.unique(key,axis=0,return_index=True,return_inverse=True)
    source = triangles.ravel()[first]
    if len(source) > 65535:
        raise ValueError("Unexpected topology")
    rig = b.deformation_rig
    top,w = portable_weights(rig.skinning_weights)
    attrs = dict(POSITION=buf.add(verts[source],"VEC3",target=34962,bounds=True),
                 NORMAL=buf.add(normals[source],"VEC3",target=34962),
                 TEXCOORD_0=buf.add(uv[first],"VEC2",target=34962),
                 JOINTS_1=buf.add(top[source,4:],"VEC4",dtype="u1",target=34962),
                 WEIGHTS_1=buf.add(w[source,4:],"VEC4",target=34962),
                 JOINTS_0=buf.add(top[source,:4],"VEC4",dtype="u1",target=34962),
                 WEIGHTS_0=buf.add(w[source,:4],"VEC4",target=34962))
    deltas = (runtime.basis @ b.expression_basis.reshape(b.expression_dim,-1)).reshape(len(MORPHS),-1,3)
    targets = [dict(POSITION=buf.add(delta[source],"VEC3",target=34962,bounds=True))
               for delta in deltas]
    primitive = dict(attributes=attrs, targets=targets, material=0,
                     indices=buf.add(ids.ravel(),"SCALAR",target=34963,dtype="<u2"))
    mesh = dict(primitives=[primitive],weights=[0.]*len(targets),extras=dict(targetNames=MORPHS))
    nodes = []
    joints = clip.joints[rig.control_joint_indices]
    parents = np.r_[b.joint_parent_indices,rig.control_joint_indices[b.num_joints:]]
    for j, (name,parent) in enumerate(zip(rig.joint_names,parents,strict=True)):
        local = joints[j]-(joints[parent] if parent>=0 else 0)
        nodes.append(dict(name=name,translation=local.tolist()))
        if parent >= 0:
            nodes[parent].setdefault("children",[]).append(j)
    n = len(nodes)
    nodes.append(dict(name="Performer", mesh=0, skin=0))
    inv = np.tile(np.eye(4,dtype="f4"),(n,1,1))
    inv[:,3,:3] = -joints  # column-major
    skin = dict(skeleton=0, joints=list(range(n)), inverseBindMatrices=buf.add(inv,"MAT4"))
    anim = animation(runtime, buf, cancelled, parents)
    if not hasattr(e, "_atlas"):
        e._atlas = atlas(e)
    texture = png(paint(e._atlas,doc["profile"]["palette"],doc["garment"]))
    image = dict(bufferView=buf.view(texture),mimeType="image/png")
    material = dict(name="Performance suit", pbrMetallicRoughness=dict(
        metallicFactor=0.,roughnessFactor=.68,baseColorTexture=dict(index=0)))
    if cancelled():
        raise InterruptedError
    return buf.pack(dict(asset=dict(version="2.0",generator="KINETIQ Connect",
                                    extras=dict(source="synthetic",scope="private-review",
                                                recipe=digest(dict(doc, cursor=0, loop=False)))),
                         scene=0,scenes=[dict(nodes=[0,n])],nodes=nodes,meshes=[mesh],skins=[skin],
                         animations=[anim],materials=[material],images=[image],textures=[dict(source=0)]))
