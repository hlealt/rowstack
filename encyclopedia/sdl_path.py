"""Make the handheld's bundled PySDL2 importable before importing ``sdl2``.

ArkOS carries the native SDL2 libraries system-wide, while PortMaster carries the
Python binding under ``/roms/tools/PortMaster/exlibs``. Row Stack uses that same
path; the Encyclopedia needs it too when launched as a separate program.
"""
import os
import sys


PM_EXLIBS = "/roms/tools/PortMaster/exlibs"


def ensure():
    if os.path.isdir(PM_EXLIBS) and PM_EXLIBS not in sys.path:
        sys.path.insert(0, PM_EXLIBS)
