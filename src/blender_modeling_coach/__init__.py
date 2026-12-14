from .lessons import LESSONS, MeshFacts, inspect_faces
from .look_lessons import CONTROLS, REFERENCES, SOURCES
from .review import Mesh, inspect_mesh

__all__ = [
    "Mesh",
    "inspect_mesh",
    "LESSONS",
    "CONTROLS",
    "REFERENCES",
    "SOURCES",
    "MeshFacts",
    "inspect_faces",
]

bl_info = {
    "name": "Modeling Coach",
    "author": "khrtz",
    "version": (0, 3, 0),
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
