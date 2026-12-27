# Clothing and appearance · research preview

**Hypothesis.** A dressed derivative can share animation weights while keeping the underlying synthetic identity and native body positions identical. The experiment requires identical identity and native geometry hashes, at least 100 display vertices changed by more than 0.1 mm between cuts, and zero triangles of area at most 10⁻¹² m² on each rest derivative.

## Construction

[Wardrobe](../../kinetiq/wardrobe.py) evaluates the v4 bind body, softens the torso on a copy and adds width and depth for the studio jacket. The race suit uses a closer cut. A reference-space mask determines appearance consistently across identities. Sleeve bands, pocket lines, seams, a zipper, enamel pin and a subtle weave are baked in jade, ember or cobalt. These are procedural albedo details. There is no fabric microgeometry.

```text
fitted identity ─→ native geometry and state hashes
       └→ bind copy → garment shaping → skinning with original weights
reference UVs → seven tiles → triangle rasterization → edge dilation → 2048² PNG
```

The main surface occupies the left 83.5% of the texture. The smaller oral and eye islands occupy six rows on the right. Vertices split only at UV discontinuities. The painter interpolates bind coordinates and region labels across each triangle. This method assumes the known v4 topology. New topologies need separate registration and UV inspection.

## Findings

`python tools/check_wardrobe.py` exercised four profile combinations, including opposing leg and shoulder extremes, and all six texture choices. All four bind pairs retained identity and native sampled geometry. Maximum jacket-to-suit displacement by pair was 13.67, 14.31, 12.63 and 14.04 mm. Both cuts passed the rest area check. These distances quantify variation between designs. Tailoring accuracy is unmeasured.

The first render showed stacked texture islands and hair pigment on the raised hand. Repacking tiles and restricting the mask corrected those artifacts. A ray query under the lip identified an interior cheek triangle in front of the outer face during a smile. Added up to 4.5 mm of depth clearance and narrowed the front lining on the display copy. Rechecked the rendered still and rig transfer. Expression extremes may still intersect. The display mesh has no independent cloth shell. Joint folding, rigid hair, facial texture transitions and painted shoes remain visible.

## Decision

- Procedural display cuts provide a small, reproducible CPU baseline. They support fast testing of transfer and identity invariance.
- A simulated garment would need panels, sewing constraints, thickness, collision tolerances and stable contact across poses. Test dynamic clearance and strain before accepting it. [4D-DRESS](https://github.com/eth-ait/4d-dress) suggests a possible evaluation structure. Its data was not downloaded or licensed for this work.
- A learned material or drape model needs explicitly licensed multi-view data and temporal stability checks. Require held-out bodies, consistent seams, contact metrics and owner review before any photorealism claim.

The [Body model](../../gnm/shape/README_BODY.md) remains a research preview. Dressing a derivative cannot correct missing anatomical pose correctives or establish likeness rights.
