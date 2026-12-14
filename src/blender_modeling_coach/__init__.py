from .lessons import LESSONS, MeshFacts, inspect_faces

__all__ = ["LESSONS", "MeshFacts", "inspect_faces"]

bl_info = {
    "name": "Modeling Coach",
    "author": "khrtz",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > Modeling Coach",
    "category": "Mesh",
}


def register():
    from .addon import register as enable

    enable()


def unregister():
    from .addon import unregister as disable

    disable()
