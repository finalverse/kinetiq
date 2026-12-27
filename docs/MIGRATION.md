# Migration and compatibility

| Existing workflow | KINETIQ development build |
| --- | --- |
| google-gnm 3.0.0 wheel | Install finalverse-kinetiq 0.5.0.dev0 from the checkout |
| `from gnm.shape import gnm_numpy` | Unchanged, or use `kinetiq.load_shape()` |
| `gnm.prediction` | Unchanged, or use Perception for one portrait |
| predict, predict-all, shape-all, all, dev extras | Retained. perception aliases predict. render is optional |
| v3 and v4 weights, enums, filenames | Unchanged. SDK defaults to v4. Body requires v4 |
| Custom parameter files | Continue with GNM.from_custom_file using trusted model data |
| Existing editors and optimizers | Use the native backend callable returned by load_shape |
| Research GIF links | Descriptive filenames now use kinetiq in place of gnm. Notebook paths remain stable |

Distribution, SDK recipe and checkpoint versions have independent lifecycles.
The dev version marks a new product line and does not downgrade v4 model data.
The research namespace remains supported in this build. There is no scheduled
removal. Avoid installing both distributions in one environment because they
own the same gnm paths. Roll back by reactivating the original environment.

The PyPI PyRender route on macOS now uses a native context by default.
Offscreen rendering removes the automatic Retina resize. The high-level
render_gnm default there is 4× linear-space supersampling, replacing the
implicit two-stage 2× by 2× resize. Pass an explicit factor to control cost.
Numerical model evaluation is unchanged. Raster edges may differ.

The package declares Python 3.12+. The original workflow targets 3.12 and
3.13 on Linux, macOS and Windows. Only the host and configurations in the
[verification report](engineering/KINETIQ_PHASE_02_REPORT.md) were tested
locally. Availability of third-party wheels limits future Python versions.

0.2 supersedes the **unpublished** 1.0.0.dev0 rebrand build. Use a clean
environment. NumPy is the default. Select the tensorflow, notebooks or image
extras as needed. The agent extra adds stdio MCP. Existing single-shape
recipes continue to work. New composition uses kinetiq.human/1.
