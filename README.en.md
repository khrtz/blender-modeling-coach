# Blender Modeling Coach

[日本語](README.md) · [Illustrated workbook (Japanese)](docs/workshop.md) · [CI](https://github.com/khrtz/blender-modeling-coach/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/blender-modeling-coach/releases)

## Review your own mesh

[Add-on ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/blender-modeling-coach-0.4.0-blender.zip) · [Practice bottle](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/review-practice.blend) · [Detailed guide (Japanese)](docs/review.md)

![Three views of the sample bottle. Orange marks the reversed face.](docs/review.png)

1. Install the ZIP from **Edit → Preferences → Add-ons → Install from Disk**. Select one mesh. Open **N → Modeling Coach → Review** and choose English. Optionally select a smaller area in Edit Mode.
2. **Check** measures the base mesh offline. **AI review** sends your goal and measurements to local [Ollama](https://ollama.com/) on `127.0.0.1:11434`. Install a model with `ollama pull qwen3-vl:4b-instruct` if needed. The CPU option saves VRAM. The default vision model receives three clay views. Use **Form → Compare with reference → Coach · Bottle → Match alpha profile** on the sample for a measured comparison. Transparent front views need clear margins. The two text models use measurements only.
3. **Select here** locates a measured issue or a suggested design region. **Compare in a new scene** builds independent meshes for shape trials or winding checks on closed shells. Scrub the right shape key and use **Back to source** when done. The comparison scene is retained. Selection is blocked after geometry changes. Check again to see changed counts.

On the bottle use **Closed**. Four edges border a reversed face. Select the target, hover the shell, press `L`, then `Shift+N` and check again. Expect **4 → 0**. No edits run automatically. Review uses local coordinates before modifiers and supports up to 250k elements of each type. It does not assess final materials or animated poses. Treat suggestions as hypotheses.

## Learn modeling and cel shading

Move a ring of vertices, smooth the form, then place a band of light. Eight editable exercises connect visual goals to modeling methods, topology, Blender controls and visual checks. The sidebar, lesson texts and CLI support English and Japanese.

![The editable hair cage with a highlighted ring, the smoothed silhouette and the final band of light](docs/hair-flow.png)

## First comparison

[Add-on ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/blender-modeling-coach-0.4.0-blender.zip) · [Cel workbook](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/cel-look-workshop.blend) · [Modeling basics](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/modeling-workshop.blend)

1. In **Edit → Preferences → Add-ons → Install from Disk**, select the ZIP and enable Modeling Coach. The workbook was built and tested in Blender 5.1.2.
2. Open the Cel workbook. In the viewport press `N`, open **Modeling Coach**, choose English and click **Restore comparison**. Use the top scene selector to switch studies.
3. Compare **Cheek** at 0.46 and 0.83 on the right. Watch where the shadow meets the eye and mouth. **Reset** restores that parameter. A on the left is the reference.
4. Expand **Method and topology**. Use **1 / 2 / 3** to see the tool, reason, actions and visual check. **Reference prompts** pairs each external source with an observation exercise.

![A light-driven face beside an editable cheek mask](docs/face.png)

| Goal | Study | Experiment |
| --- | --- | --- |
| Preserve the gaze | 01 Face | Rotate the sun. Compare diffuse shading with a position mask. |
| Connect locks | [02 Band](docs/band.png) | Bend a ring, then vary the height and width of the highlight. |
| Separate fabric and metal | [03 Metal](docs/metal.png) | Shrink the bright patch without losing the studs. |
| Read a small silhouette | [04 Outline](docs/outline.png) | Vary the inverted body shell while keeping ears and feet fixed. |
| Print-like tones | [05 Print](docs/print.png) | Change dot density, zoom out and test the projection at an angle. |

| Light bands | Materials |
| --- | --- |
| ![Locks](docs/band.png) | ![Hardware](docs/metal.png) |
| **Line weight** | **Halftone** |
| ![Contour](docs/outline.png) | ![Dots](docs/print.png) |

**In your own file** select a goal in Object Mode and click **Open comparison**. This creates or reopens a separate scene in the current file. Use the top scene selector to return to your original scene. The current viewport switches to a rendered camera view with overlays off. Use **Solid editing view** to restore overlays. **Create fresh copy** starts a separate study.

**Without the add-on** render with `F12`. In the Text Editor select `00 · Start` or the lesson's `en` text. Edit the turquoise Value nodes on B or the body's Ink modifier for Outline. The left face uses EEVEE's Shader to RGB. Facial inserts and dots are designed for frontal study. These original exercises illustrate visual decisions. The linked productions serve as observation references.

## Modeling basics

![Editable curve, shoulder cage and deforming mouth](docs/overview.png)

**Create practice object** adds a new collection at the cursor in your current scene. Adjust curve radius for hair, compare Solidify and Bevel on a shoulder shell, or vary the Open shape key on a mouth. Toggle wire to inspect the base mesh. Up to 50,000 faces the panel also counts boundaries and edges shared by more than two faces. Open boundaries can be intentional. Use `Shift+F5` to return from **Open full guide**.

## Python and checks

Lesson data and face inspection work without Blender. Use Blender for study generation and render tests.

```sh
python -m pip install -e ".[test]"
blender-modeling-coach band --language en
python -m pytest
python -m ruff check .
blender -b --factory-startup --python-exit-code 1 -P examples/cel_workshop.py -- build
blender -b --factory-startup build/cel-look-workshop.blend --python-exit-code 1 -P examples/verify_studies.py
blender -b --factory-startup --python-exit-code 1 -P examples/hair_breakdown.py -- build/hair-flow.png
```

[MIT License](LICENSE)
