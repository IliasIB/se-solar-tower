"""This mod's entry to the shared parts library (tools/blender_parts/), for the model scripts in art/.

Re-exports the library and keeps `save(name)` writing into art/models/, as the model scripts expect. Axes as
tools/mwm_build.py reads them: 1 unit = 1 m, Blender -Y = block Front, +X = Left, +Z = Up.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "models")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

from blender_parts import *  # noqa: E402,F401,F403
from blender_parts import core as _core  # noqa: E402
from blender_parts import decals, greebles, lights, panels, pipes, walkways  # noqa: E402,F401


def save(name):
    return _core.save(name, OUT)
