<p align="center"><img src="assets/brand/dark.svg" alt="KINETIQ" width="480"></p>

# Finalverse KINETIQ

**Human Intelligence, in Motion.**

Build a head or body from parameters. Recover a 3D head from a portrait.
Hand the same mesh to a Python pipeline, an artist or an interactive viewer.
KINETIQ is Finalverse's independent human modeling and digital embodiment
toolkit, built on Google’s open GNM research.

[The Second Hand · cooperative motion](docs/second-hand.md) ·
[Installation](docs/INSTALLATION.md) · [SDK reference](docs/SDK.md) ·
[Examples](examples) · [Build the interactive site](docs/DEVELOPMENT.md#website) ·
[Migration](docs/MIGRATION.md) · [Verification](docs/engineering/KINETIQ_PHASE_05_REPORT.md)

![Original GNM research visualization of parametric heads and bodies](gnm/shape/assets/readme/kinetiq_shape_teaser.gif)

## The First Shared Load

Two people who have never worked together carry one litter. A short rehearsal kept every
open load level and still cost more time than it saved. Palms stay within 2.6 mm of the
pole on the skinned mesh.
[Results](docs/engineering/KINETIQ_PHASE_13_REPORT.md) ·
[Protocol](studies/shared-load-1/protocol.md)

## The Promise at the Crossing

**World Studio · 0.9.0.dev0** lets a guest rehearse the same promise as a carrier,
a flying Echo or a rooted witness. Compare 192 matched evenings and one voluntary
handoff in a separate learning trial. The earlier controller remains the reference.
[Results](docs/engineering/KINETIQ_PHASE_09_REPORT.md) ·
[Verification](docs/engineering/KINETIQ_PHASE_09_VERIFICATION.md) ·
[Integration](docs/engineering/KINETIQ_09_BOUNDARIES.md)

## Before You Let Go

**World Studio · 0.8.0.dev0** follows two volunteers carrying a lamp to the ferry.
Ask for relief, compare the consequences one second apart and see how the next passenger fares.
Across 256 evenings, rules with memory matched the strongest local hybrid.
[Read the results](docs/engineering/KINETIQ_PHASE_08_REPORT.md) ·
[Verify the study](docs/engineering/KINETIQ_PHASE_08_VERIFICATION.md)

## The Second Crossing

**World Studio · 0.7.0.dev0** follows a volunteer who can leave the lamp,
wait a second or finish the job. Inspect 128 paired worlds and 40 private
round trips between Pier and Inlet. In the primary comparison rules got
172 of 256 passengers across on time. The local hybrid got 130.
[Study results](docs/engineering/KINETIQ_PHASE_07_REPORT.md) ·
[Verify a private run](docs/engineering/KINETIQ_PHASE_07_VERIFICATION.md)

## The Last Ferry

**World Studio · 0.6.0.dev0** follows eight synthetic passengers on the same pier.
Compare two local planners across 32 signed trials. Rewind a commitment, follow
a traveller and see whether the light helped. The rules planner delivered more
on-time arrivals in this study. See the [results](docs/engineering/KINETIQ_PHASE_06_REPORT.md)
and [private replay procedure](docs/engineering/KINETIQ_PHASE_06_VERIFICATION.md).
The source distribution excludes trial vaults, model files and review media.

## Meet two residents at Evening Pier

**World Studio · 0.5.0.dev0** is a private experiment with two synthetic
residents. Change either body, exchange a greeting, review a generated lighting
proposal and revisit the scene after restart. Requires separately provisioned
Finalverse libraries and the local model cache. The core SDK works independently.

[Walkthrough](docs/engineering/KINETIQ_PHASE_05_REPORT.md) ·
[Build the bridge](docs/architecture/FINALVERSE_CIVILIZATION_INTEGRATION.md) ·
[What was tested](docs/engineering/KINETIQ_PHASE_05_VERIFICATION.md)

## Direct a performance

The private **0.4.0.dev0** preview adds a persistent actor, four timed gestures,
five animated facial controls and a skinned Blender-compatible GLB. Use the
[verified v4 cache](docs/architecture/MCP_INTEGRATION.md) and the
[Studio setup](docs/architecture/KINETIQ_STUDIO.md). Start with local rules.

```sh
python -m kinetiq.creator --loader /tmp/three-0.134.0.tgz
```

Try `wave, present, nod, listen` in Director, inspect the proposal and apply
it. Save the project to resume edits. Export GLB for a baked take. Adding
`--ollama` enables natural language when the local model is installed.

[Runtime](docs/architecture/KINETIQ_RUNTIME.md) ·
[Agent permissions](docs/architecture/KINETIQ_EMBODIED_AGENTS.md) ·
[Blender and limitations](docs/architecture/KINETIQ_CONNECT.md) ·
[How to verify](docs/engineering/KINETIQ_RUNTIME_VERIFICATION.md)

## Try the Human State Space

In 0.3.0.dev0, fit a seeded Head to one articulated Body, change proportions
and replay a greeting across identities. The Body model remains a research
preview. Use the [local cache setup](docs/architecture/MCP_INTEGRATION.md) for
v4 Head, OpenXR Head and Body. The SDK checks the cached weights before use.

```python
from kinetiq import profile
from kinetiq.performer import Performer

clip = Performer().bind(profile(seed=17, target=63, mix=.4, shoulders=.25))
frame = clip.at(.5)
print(frame.state["validation"])
```

After [staging the reviewed Three.js scripts](docs/DEVELOPMENT.md#website),
run the first command to create a standalone editor or the second for live
local assistance with an already installed Ollama and gemma4:e2b.

```sh
python -m kinetiq.world study.html
python -m kinetiq.lab --ollama
```

Drag to orbit, compare two performers, adjust the smile and scrub the wave.
Save a JSON profile for a [native rehearsal](docs/architecture/AGENTIC_KINETIQ_2.md).
The portable editor uses interpolated display geometry. Its OBJ includes the
suit silhouette. Native mesh exports contain the underlying model.

## Create. Understand. Embody.

| Component | Available in this development build | Scope |
| --- | --- | --- |
| [Shape · Head](gnm/shape/README_HEAD.md) | Identity, localized expression, eyes, teeth and tongue | v4 Head and OpenXR Head, with historical v3 loaders |
| [Shape · Body](gnm/shape/README_BODY.md) | Full body, head and hands with skeletal and soft-tissue controls | v4 preview, no trained pose correctives |
| [Perception](gnm/prediction/README.md) | Single-portrait SDK, dense landmarks, mesh regression | Multi-image fitting and video tracking via research API |
| [Studio](docs/guide.html) | Interactive identity and expression editing, displacement maps and OBJ export | Local WebGL 2 viewer, with advanced research widgets in the staged site |
| [SDK](docs/SDK.md) | Native backend loaders, OBJ, GLB, NPZ, JSON recipes and command line | Local Python API, no model service required |

## Installation

Start in this checkout on Python 3.12 with a **fresh** environment.
The distribution provides both kinetiq and gnm. Keep google-gnm in a separate environment.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
kinetiq capabilities
```

[Windows, optional backends and model cache](docs/INSTALLATION.md) ·
[Development and rendering setup](docs/DEVELOPMENT.md)

## Try the expression editor

Open [Studio](docs/atelier.html) from the checkout with WebGL 2. Move the
identity and expression sliders, choose Change to see displacement in
millimetres, then save a project. Use the project as input to
`kinetiq run` for full-precision geometry. The [six workflows](examples/README.md)
include a real stdio [MCP client](examples/agent.py) and a local, pinned
portrait review. The 0.2 development build has [open verification gates](docs/engineering/PLATFORM_COMPATIBILITY.md).

## Quick start

```sh
kinetiq inspect head
kinetiq run --output head.glb --preview head.html < examples/head.json
```

Open head.html in a browser. Drag the mesh, change the shading and press Home
to reset. The first model call downloads external weights. Outputs must use
new paths. To edit a coefficient, run `kinetiq inspect head --names` and
choose one from the model. See the [recipe](examples/head.json).

```python
import kinetiq as k

model = k.load_shape(k.ShapeConfig("body"))
body = k.generate(model)
print(body.summary())
k.preview(body, "body.html")
```

### Reconstruct a synthetic portrait

```sh
python -m pip install ".[image]"
python examples/portrait.py
```

Open portrait.html to inspect the result. The example uses an included
synthetic image, GLR Edge landmarks and GMR Large regression. Reserve several
GB for model downloads. For moving footage start with the
[tracking and fitting examples](gnm/prediction/README.md#examples).

### Architecture

The SDK calls the same NumPy, JAX, PyTorch and TensorFlow model classes as
the [research interface](gnm/shape/README.md). The CLI accepts
[Shape recipes](kinetiq/recipe.schema.json) and [v4 projects](kinetiq/human.schema.json). The caller
controls file paths and downloads. Studio takes mesh arrays and needs no
running AI service. See [integration boundaries](docs/architecture/FINALVERSE_INTEGRATION.md)
and the [research roadmap](docs/ROADMAP.md).

## Research and responsible use

GNM stands for Generative aNthropometric Model. Original models, demos and
research code are credited to Google and the upstream contributors. Finalverse
maintains these changes independently. No Google endorsement is implied.

Cite Ploumpis et al., [GNM Head](https://arxiv.org/abs/2607.23687), using the
[original BibTeX and author list](gnm/shape/README_HEAD.md#citation). For
predictors retain their model IDs and [model cards](gnm/prediction/models/cards).
Use consented media and protect inputs, coefficients and exports. Training
coverage is limited. Geometry and landmark uncertainty cannot establish
identity, demographic fairness or fitness for a specific use.

## Community and licensing

[Contribute](CONTRIBUTING.md) · [Change history](CHANGELOG.md) ·
[Brand kit](docs/brand/BRAND_GUIDELINES.md) · [Attribution](docs/ATTRIBUTION.md)

Apache License 2.0. Preserve the [full license](LICENSE), including the
MIT notice for the tongue mesh component. External assets have their own
source records. This development build has no published release.
