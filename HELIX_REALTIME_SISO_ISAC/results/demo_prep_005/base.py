"""Imports for Joint V1: demo_prep_003's import order (002d/002c/002b, then 003), then this directory first.

003's modules import `base` for v23 and D; this module gives them the same objects (D stays the 003
directory, used there for its native paths). viewer.py and ota_live.py here load the 003 modules of the
same name by file path, so the 003 files run unchanged.
"""
from pathlib import Path
import importlib.util
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
D=R/'demo_prep_003'
for p in (R/'demo_prep_002d',R/'demo_prep_002c',R/'demo_prep_002b'):
    sys.path.append(str(p))
spec=importlib.util.spec_from_file_location('v23_mixed_demo',R/'demo_prep_002d/demo.py')
v23=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v23)
sys.path.insert(0,str(D))
sys.path.insert(0,str(HERE))


def load_003(name):
    """A demo_prep_003 module of the same file name as one here, under a separate module name."""
    key='p3_demo003_'+name
    if key in sys.modules:return sys.modules[key]
    spec=importlib.util.spec_from_file_location(key,D/(name+'.py'))
    module=importlib.util.module_from_spec(spec)
    sys.modules[key]=module
    spec.loader.exec_module(module)
    return module
