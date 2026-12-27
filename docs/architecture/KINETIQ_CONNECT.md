# KINETIQ Connect · experimental

**Objective.** Preserve deformation in an external DCC within 0.25 mm maximum bidirectional vertex distance and 0.0001 absolute facial weight error at sampled keys. The test uses a dressed display mesh on both sides. Registration to an independent human scan is a separate question.

```text
native v4 identity → dress copy → UV splits + texture + normalized influences
          ↓                                    ↓
64 control poses → 88 deformation transforms → glTF skin
five OpenXR combinations → position morphs → GLB animation
                                                ├→ WebGL preview
                                                └→ Blender import → evaluated vertices → comparison
```

[Exporter](../../kinetiq/connect.py) uses right-handed Y-up metres, inverse bind matrices, local quaternion tracks, local translations, one embedded 2048² PNG, a metallic-roughness material and five named position targets. It computes normals before splitting seams. Two joint/weight sets preserve up to eight influences. The fixture uses at most six. Each helper inherits its associated control. Sampling the final deformation transforms recovers twist motion that the first control-only export lost. [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) is the transport reference.

## Fidelity matrix

| Consumer | Evidence and retained features | Loss or next experiment |
| --- | --- | --- |
| Blender 5.3.1 | Automated import and evaluation, 88 bones, 74,000 triangles, five shape keys plus Basis, UVs, suit material and animation | DCC controls are baked. No source rig constraints, speech recording, agent or editable score. Check other versions independently. |
| Chrome / Three r134 | Offline and live GLB viewing, skinned body, face, material and playback | Runtime uses four primary influences. Differences near twist joints are possible. Texture lighting and unanimated normals are approximate. |
| Existing static GLB, OBJ and NPZ | Sampled geometry via prior SDK and MCP | No timed articulation. Keep the runtime project to restore behavior. |
| [Unreal glTF](https://dev.epicgames.com/documentation/en-us/unreal-engine/gltf-file-format-support-in-unreal-engine) | Planned editor fixture | Import as skeletal mesh, inspect axis, centimetres, morph names and helper tracks. Compare nine sampled point sets before wrapping animation playback in a Blueprint component. |
| [Unity glTFast](https://github.com/Unity-Technologies/com.unity.cloud.gltfast) | Planned Generic rig test | Validate handedness, skin quality settings, translation tracks and blendshape scale. Humanoid mapping needs independent retargeting and twist checks. |
| USD Skel / FBX / BVH | Design only | Probe skin, units, blend shapes and timing in USD and FBX. A BVH path would carry motion only and require a joint map and rotation order. |
| Robotics and simulation | Visualization proposal only | Start with read-only joints and unit/frame conversion in an isolated simulator. Require separate mass, contact, actuator and safety models for any physical use. |

## Reproduce in Blender

Use [Creator](KINETIQ_STUDIO.md) to build a new directory named `take`. Substitute the Blender executable on PATH. The import script resets a **disposable background process** and creates a new output directory.

```sh
blender -b -t 6 --factory-startup --disable-autoexec --python-exit-code 1 \
  --python tools/blender_take.py -- "$PWD/take/Performance.glb" "$PWD/evaluated" 45 61 103 120 149 202 245
python tools/compare_take.py take/Performer.json evaluated
```

Frame zero and the last frame are automatic. Choose intermediate frames within the take. [Evaluation](../../tools/blender_take.py) saves the imported rig with a studio ground, camera, light rig and a Cycles still. [Comparison](../../tools/compare_take.py) converts evaluated positions back to Y-up, performs symmetric nearest-vertex queries after seam duplication and checks expression values. It requires at least five samples. It cannot detect every topology, normal or shading error. The 9.4 s reference lands exactly on frame 282. Fractional-frame endpoints, extremes of the seed range, alternative engines and round-trip re-export remain unqualified.

The file's extras include generation class, review scope and recipe digest. Keep the original project and [private asset manifest policy](../research/KINETIQ_PHASE_04_RESEARCH.md) alongside any approved derivative. The GLB includes synthetic geometry and conveys no sharing rights.
