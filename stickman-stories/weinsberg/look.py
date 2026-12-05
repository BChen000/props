"""This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that
imports the kit's stage."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "myth-kit"))
import myth_look  # noqa: E402,F401
