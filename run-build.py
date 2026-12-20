"""Use an isolated Python interpreter on the static build host."""
import shutil
import subprocess as sp
import os
from pathlib import Path

if shutil.which('uv'):
    sp.run(['uv','venv','--python','3.12','.build-env'],check=True)
    sp.run(['uv','pip','install','--python','.build-env/bin/python','-r','requirements.txt'],check=True)
    py = '.build-env/bin/python'
else:
    py = shutil.which('python3.12') or shutil.which('python3.13') or 'python3'
    sp.run([py,'-m','pip','install','-q','--target','.build-deps','-r','requirements.txt'],check=True)
    os.environ['PYTHONPATH']=str(Path('.build-deps').resolve())
sp.run([py,'build.py'],check=True)
