"""Synthetic performers. Registration only on the verified v4 facial mask."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .checkpoints import PINS, local_shape
from .shape import Mesh
from .state import PROFILE, STATE, digest, identity_key, profile, validate


def array_hash(a, dtype):
    return sha256(np.ascontiguousarray(a, dtype=dtype).tobytes()).hexdigest()


def rms_mm(delta):
    return float(1000 * np.sqrt(np.mean(np.sum(delta**2, axis=-1))))


@dataclass(frozen=True)
class Sample:
    mesh: Mesh
    joints: np.ndarray
    state: dict


class Performer:
    """Reusable local CPU adapter. No download, training or asset writes."""

    def __init__(self, cache=None, *, loader=None):
        from gnm.shape.conversion.openxr.openxr_to_pca.openxr_to_pca_converter import (
            OpenXRToPCAConverter)
        root = Path(cache or Path.home()/".cache/gnm").resolve()
        load = loader or (lambda name: local_shape(root, name))
        h, b, x = map(load, ("head", "body", "openxr_head"))
        self.head, self.body, self.xr = h, b, x
        self.convert = OpenXRToPCAConverter(h, x)
        self.rest = b()
        self.topology = array_hash(b.triangles, "<u4")
        if list(h.expression_names) != list(b.expression_names):
            raise ValueError("Expression basis mismatch")

        def eyes(m):
            return m.template_joint_positions[[m.joint_names.index(s + "_eye")
                                               for s in ("left", "right")]].mean(0)

        self.hi = h.vertex_group_indices("hockey_mask")
        indices = b.vertex_group_indices("hockey_mask")
        distance, match = cKDTree(self.rest[indices]).query(
            h()[self.hi] + (eyes(b) - eyes(h)))
        if (len(indices) != len(self.hi) or len(np.unique(match)) != 4592
                or len(indices) != 4592 or distance.max() > 1e-6):
            raise ValueError("Unregistered mask")
        self.bi = indices[match]
        self.face = [i for i, key in enumerate(b.identity_names) if key.startswith("face_")]
        self.train = np.arange(len(self.hi)) % 5 != 0
        # Remove translations using training points only, even at evaluation.
        basis = b.vertex_identity_basis[np.ix_(self.face, self.bi)].astype(float)
        basis -= basis[:, self.train].mean(1, keepdims=True)
        a = basis[:, self.train].reshape(len(self.face), -1).T
        self.solver = np.linalg.solve(a.T @ a + 1e-5 * np.eye(len(self.face)), a.T)

    @staticmethod
    def _latent(seed):
        return np.random.Generator(np.random.PCG64(seed)).normal(0, .86, 64).clip(-2, 2)

    def bind(self, params):
        validate(PROFILE, params)
        p = profile(**params)
        h, b = self.head, self.body
        z = (1-p["mix"]) * self._latent(p["seed"]) + p["mix"] * self._latent(p["target"])
        head = np.zeros(h.identity_dim, np.float32)
        body = np.zeros(b.identity_dim, np.float32)
        for i, value in enumerate(z):
            if i < 40:
                head[h.identity_names.index(f"head_{i:03d}")] = value
            else:
                body[b.identity_names.index(f"body_{i-40:03d}")] = value
        for side in ("left", "right"):
            for joint in ("knee", "foot"):
                body[b.identity_names.index(f"skel_{side}_{joint}")] = .095 * p["legs"]
            body[b.identity_names.index(f"skel_{side}_arm")] = .16 * p["shoulders"]
        target = h(identity=head)[self.hi].astype(float)

        def residual():
            delta = target - b(identity=body)[self.bi]
            return delta - delta[self.train].mean(0)

        before = residual()
        body[self.face] = (self.solver @ before[self.train].ravel()).clip(-2.8, 2.8)
        after = residual()
        joints = b.joint_positions_bind_pose(body)
        metrics = dict(baseline_mm=rms_mm(before[~self.train]), heldout_mm=rms_mm(after[~self.train]),
                       shoulder_span_m=float(np.linalg.norm(joints[b.joint_names.index("left_arm")]
                                                   - joints[b.joint_names.index("right_arm")])),
                       height_m=float(np.ptp(b(identity=body)[:, 1])))
        return Performance(self, p, body, joints, metrics)


class Performance:
    def __init__(self, engine, p, identity, joints, metrics):
        self.engine, self.p = engine, p
        self.identity, self.joints, self.metrics = identity, joints, metrics

    def at(self, phase=0):
        validate(STATE["properties"]["motion"]["properties"]["phase"], phase)
        p, b, x = self.p, self.engine.body, self.engine.xr
        t = (phase % 1) * 2 * np.pi
        pulse = .5 - .5 * np.cos(t)
        lift = p["wave"] * (1 - (1 - pulse)**3)
        rotation = np.zeros((b.num_joints, 3), np.float32)

        def rotate(joint, rx=0, ry=0, rz=0):
            rotation[b.joint_names.index(joint)] = rx, ry, rz

        yaw = np.radians(p["turn"]) * pulse
        rotate("head", -.045 * np.sin(t), .78*yaw, .055*lift)
        rotate("neck", 0, .22*yaw)
        rotate("right_arm", -.05, 0, .52)
        rotate("right_elbow", -.23, 0, .03)
        rotate("left_arm", -.12, -.15*lift, -.52+1.04*lift)
        rotate("left_elbow", -.18, 0, -.02+1.78*lift)
        rotate("left_hand", 0, .25*lift, .34*lift*np.sin(4*t))
        rot = b.world_aligned_to_bone_aligned_rotations(rotation)
        blink = max(0., 1 - abs(phase-.375)*18)**2
        smile = p["smile"] * pulse
        channels = np.zeros(x.expression_dim, np.float32)
        for side in ("l", "r"):
            for channel, value in (("eyes_closed", blink), ("lip_corner_puller", smile),
                                   ("inner_brow_raiser", .24*smile)):
                channels[x.expression_names.index(channel + "_" + side)] = value
        channels[x.expression_names.index("jaw_drop")] = .10*smile
        vertices = b(identity=self.identity, rotations=rot, expression=self.engine.convert(channels))
        mesh = Mesh(vertices, b.triangles)
        transforms = b.joint_transforms_world(self.joints, rot, np.zeros(3, np.float32))
        joints = transforms[:, :3, 3]
        state = dict(schema="kinetiq.state/1", identity=identity_key(p),
                     geometry=dict(frame="model-y-up", units="m", vertices=len(vertices),
                                   triangles=len(mesh.faces), topology=self.engine.topology,
                                   positions=array_hash(vertices, "<f4")),
                     anatomy=dict(rig="v4", joints=len(joints), regions=["head", "torso", "limbs", "hands"]),
                     semantics={k: p[k] for k in ("seed", "target", "mix", "legs", "shoulders")},
                     appearance=dict(palette=p["palette"]), expression=dict(smile=smile, blink=blink),
                     pose=dict(yaw_deg=p["turn"]*pulse, wave=lift),
                     motion=dict(clip="greeting/1", phase=phase, seconds=p["seconds"]),
                     model=dict(adapter="gnm-numpy", version="4.0", manifest=digest(PINS)),
                     provenance=dict(source="generated", recipe=digest(p), rights="private-review"),
                     evidence=dict(confidence=None, uncertainty="Synthetic geometry. Body preview."),
                     validation=dict(status="pass" if self.metrics["heldout_mm"] <=
                                     self.metrics["baseline_mm"] else "fail", metrics=self.metrics.copy()))
        validate(STATE, state)
        return Sample(mesh, joints, state)
