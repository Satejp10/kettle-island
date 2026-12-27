"""Where everything lives, worked out from this file's own place, so the scripts run from any folder."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLENDER = os.path.join(ROOT, 'blender')            # the scripts that build the scene
SITE = os.path.join(ROOT, 'docs')                  # the finished website
WORK = os.path.join(HERE, 'work')                  # everything in between; not kept in git
SHOTS = os.path.join(WORK, 'shots')                # pictures drawn by the tests
os.makedirs(SHOTS, exist_ok=True)
if BLENDER not in sys.path: sys.path.insert(0, BLENDER)
def work(name): return os.path.join(WORK, name)
def site(name): return os.path.join(SITE, *name.split('/'))
