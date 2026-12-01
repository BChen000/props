"""Puts ../conspiracy-kit (and through it ../hooded-man, ../lowpoly-sets, ../../shared/lowpoly-gl and the Story Time with
Kenji kit, music and narrator) on sys.path."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.normpath(os.path.join(HERE, '..', 'conspiracy-kit'))
if KIT not in sys.path:
    sys.path.insert(0, KIT)
import kitpaths  # noqa: E402,F401
if HERE in sys.path:
    sys.path.remove(HERE)
sys.path.insert(0, HERE)
