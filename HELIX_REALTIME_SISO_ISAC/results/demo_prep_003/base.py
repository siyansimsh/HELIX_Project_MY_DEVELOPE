"""Imports for the released V2.3 capture, camera and product contracts."""
from pathlib import Path
import importlib.util
import sys

D=Path(__file__).resolve().parent
R=D.parent
for p in (R/'demo_prep_002d',R/'demo_prep_002c',R/'demo_prep_002b'):
    sys.path.append(str(p))
spec=importlib.util.spec_from_file_location('v23_mixed_demo',R/'demo_prep_002d/demo.py')
v23=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v23)
# V2's dynamic imports prepend several directories. V3 entry modules take precedence.
sys.path.insert(0,str(D))
