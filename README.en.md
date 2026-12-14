# Blender Modeling Coach

[日本語](README.md) · [CI](https://github.com/khrtz/blender-modeling-coach/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/blender-modeling-coach/releases)

![Three editable Blender studies for hair locks, a shoulder shell, and loop-based mouth deformation.](docs/overview.png)

An in-viewport coach for understanding modeling decisions. Each exercise links the intended form to alternative methods, specific Blender tools, topology, and visual checks. The three editable exercises cover hair locks, rigid armor shells, and a deforming mouth.

## Getting started

In Blender, use **Preferences → Add-ons → Install from Disk** with the [add-on ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.1.1/blender-modeling-coach-0.1.1-blender.zip), then enable it. Open the [practice .blend](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.1.1/modeling-workshop.blend) to start with the prepared scene. Tested with Blender 5.1.

1. In the 3D Viewport press `N`, open **Modeling Coach**, choose a language and part, then click **Create Practice Object**. This adds an editable object in a new collection.
2. Read the **Step** tool, reason, action, and visual check. **Open Full Guide** also explains the alternatives and topology. With the pointer over the text editor, `Shift+F5` returns you to the viewport.
3. Edit the guide points and radius for hair, compare **Solidify → Bevel** for the shell, or vary the **Open** shape key for the mouth. **Toggle Object Wire** shows the wire overlay. A selected base mesh reports faces, quads, boundary edges, and edges shared by three or more faces.

Boundary edges are intentional on open shells and mouth openings. Inspect the silhouette and deformation alongside topology counts.

## Demo and tests

```sh
python -m pip install -e ".[test]"
python examples/demo.py
python -m pytest
```

[MIT License](LICENSE)
