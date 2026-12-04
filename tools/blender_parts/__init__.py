"""Parts library for Space Engineers block models made with Python in Blender (scripted, headless).

Runs inside Blender. Import it from a model script with:

    import sys, os
    sys.path.insert(0, "<repo>/tools")
    from blender_parts import *          # or: from blender_parts import pipes, panels, ...

Modules: core (materials, shading, primitives, placement), pipes, panels, greebles, walkways, lights, decals.
`showcase.py` builds a review sheet of every part and a test block. What makes vanilla models look the way they do,
and so why these parts exist: kb/model-pipeline/detailing.md.
"""
from .core import *  # noqa: F401,F403
from . import core, decals, greebles, lights, panels, pipes, walkways  # noqa: F401
