"""Build a relocatable Windows folder using the installed CPython distribution."""
import os
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pip._vendor.packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

def copy_dependencies(dest):
    queue = ["flask","httpx","pydantic-settings"]
    seen = set()
    while queue:
        name = queue.pop().casefold().replace("_","-")
        if name in seen:
            continue
        seen.add(name)
        dist = distribution(name)
        for raw in dist.requires or []:
            dep = Requirement(raw)
            if not dep.marker or dep.marker.evaluate({"extra":""}):
                queue.append(dep.name)
        for f in dist.files or []:
            if ".." in f.parts or "__pycache__" in f.parts or f.suffix == ".pyc":
                continue
            src = Path(dist.locate_file(f))
            if src.is_file():
                target = dest / f
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(src,target)

def build(stage):
    runtime = stage/"runtime"
    runtime.mkdir(parents=True)
    base = Path(sys.base_prefix)
    version = f"python{sys.version_info.major}{sys.version_info.minor}"
    for f in [base/"pythonw.exe",base/"python.exe",base/"LICENSE.txt",*base.glob("*.dll")]:
        shutil.copy2(f,runtime)
    shutil.copytree(base/"DLLs",runtime/"DLLs",ignore=shutil.ignore_patterns("_test*","*.pdb","*.lib","_tkinter*","tcl*","tk86*"))
    omit = {"site-packages","__pycache__","test","tests","idlelib","ensurepip","tkinter","turtledemo"}
    with zipfile.ZipFile(runtime/(version+".zip"),"w",zipfile.ZIP_DEFLATED) as z:
        for root,dirs,files in os.walk(base/"Lib"):
            dirs[:]=[d for d in dirs if d not in omit]
            for name in files:
                p=Path(root)/name
                if p.suffix in {".py",".txt",".pem",".cfg"}: z.write(p,p.relative_to(base/"Lib"))
    (runtime/(version+"._pth")).write_text(f"{version}.zip\n.\nDLLs\npackages\n../backend\n",encoding="ascii")
    copy_dependencies(runtime/"packages")
    backend = stage/"backend"
    backend.mkdir()
    for name in ("main.py","launch_lab.py","desktop_app.py"):
        shutil.copy2(ROOT/"backend"/name,backend)
    shutil.copytree(ROOT/"backend/resolveai",backend/"resolveai",ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT/"frontend/dist",stage/"frontend/dist")
    csc=Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([csc,"/nologo","/target:winexe","/reference:System.Windows.Forms.dll",
                    "/out:"+str(stage/"ResolveAI.exe"),ROOT/"desktop/Launcher.cs"],check=True)
    subprocess.run([runtime/"python.exe","-c","from main import app; from resolveai.desktop_api import enable; assert app.test_client().get('/').status_code==200"],cwd=stage,check=True)

if __name__=="__main__":
    subprocess.run(["npm.cmd","run","build"],cwd=ROOT/"frontend",check=True)
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIST) as tmp:
        stage=Path(tmp)/"ResolveAI"
        build(stage)
        # Replace only the previously generated package.
        out=DIST/"ResolveAI"
        if out.exists():
            if not (out/"ResolveAI.exe").is_file():
                raise RuntimeError("Unexpected content in the package output folder.")
            previous=Path(tmp)/"previous"
            out.rename(previous)
            try: stage.rename(out)
            except OSError:
                previous.rename(out)
                raise
        else: stage.rename(out)
        shutil.copy2(out/"ResolveAI.exe",ROOT/"ResolveAI.exe")
        shutil.make_archive(str(DIST/"ResolveAI-Windows"),"zip",DIST,"ResolveAI")
        print(out/"ResolveAI.exe")
