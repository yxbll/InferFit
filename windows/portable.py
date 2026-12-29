"""Build and verify a one-file, Unicode Windows application in a clean directory."""
from pathlib import Path
from importlib import metadata
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import build
from inferfit import __version__


def write_icon(path):
    from inferfit.studio.app import application
    from inferfit.studio.design import icon
    app=application()
    if not icon("logo",size=128).pixmap(256,256).save(str(path),"ICO"):
        raise RuntimeError("ICO image encoder not available")


def notices(folder):
    folder.mkdir(parents=True)
    for file in (ROOT/"windows/licenses").glob("*.txt"):
        shutil.copyfile(file,folder/file.name)
    shutil.copyfile(Path(sys.base_prefix)/"LICENSE.txt",folder/"Python.txt")
    shutil.copyfile(ROOT/"THIRD_PARTY.md",folder/"THIRD_PARTY.md")
    for package in ("pyinstaller","psutil"):
        dist=metadata.distribution(package)
        f=next(f for f in dist.files if f.name in ("LICENSE","COPYING.txt"))
        shutil.copyfile(dist.locate_file(f),folder/(package+".txt"))
    ssh_packages=("paramiko","cryptography","cffi","pycparser","PyNaCl","bcrypt","invoke")
    for package in ssh_packages:
        dist=metadata.distribution(package)
        for src in dist.files:
            if src.name.lower().startswith(("license","copying")) and "dist-info" in str(src):
                shutil.copyfile(dist.locate_file(src),folder/(package+"-"+src.name))
    names=("PySide6-Essentials","shiboken6","psutil","PyInstaller",*ssh_packages)
    (folder/"NOTICE.txt").write_text(
        "InferFit "+__version__+" Beta | Apache-2.0\nPython "+platform.python_version()+"\n"+
        "\n".join(f"{p} {metadata.version(p)}" for p in names)+
        "\nQt for Python and Qt Core/Gui/Widgets/Network/SVG and image plugins are used as dynamically linked libraries under LGPL v3.\n"
        "Unmodified components are from the PySide6-Essentials and Shiboken6 wheels.\n"
        "Qt sources: https://download.qt.io/archive/qt/ and https://code.qt.io/cgit/qt/qtbase.git/\n"
        "Bindings: https://code.qt.io/cgit/pyside/pyside-setup.git/\n"
        "The source kit includes the build script. You can rebuild with replacement Qt libraries in a venv.\n"
        "Use matching source versions and see the included license texts.\n"
        "Other sources: https://www.python.org/downloads/ ; https://github.com/giampaolo/psutil ; https://pyinstaller.org/\n",
        encoding="utf-8")


def build_exe():
    if sys.platform!="win32" or platform.machine().lower() not in ("amd64","x86_64"):
        sys.exit("Run this build on Windows x64")
    os.chdir(ROOT)
    build.build()
    out=ROOT/"dist"
    pkg=out/build.NAME
    name=build.NAME+"-windows-x64"
    dest=out/name
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="inferfit-build-") as tmp:
        scratch=Path(tmp)
        ico=scratch/"InferFit.ico"
        write_icon(ico)
        license_dir=scratch/"licenses"
        notices(license_dir)
        version=scratch/"version.txt"
        nums=tuple(int(n) for n in __version__.split("."))+(0,)
        fields=dict(FileDescription="InferFit Studio Beta",InternalName="InferFit",OriginalFilename="InferFit.exe",
                    ProductName="InferFit",FileVersion=__version__,ProductVersion=__version__)
        entries=",".join(f"StringStruct({k!r},{v!r})" for k,v in fields.items())
        version.write_text(f"VSVersionInfo(ffi=FixedFileInfo(filevers={nums},prodvers={nums},mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040904B0',[{entries}])]),VarFileInfo([VarStruct('Translation',[1033,1200])])])")
        cmd=[sys.executable,"-m","PyInstaller","--onefile","--noconsole","--noupx",
             "--name","InferFit","--log-level","WARN","--icon",str(ico),"--version-file",str(version),
             "--workpath",str(scratch/"work"),"--specpath",str(scratch),"--distpath",str(scratch/"exe"),
             "--paths",str(ROOT),"--add-data",str(pkg/"InferFit-Auto.pyz")+":agent",
             "--add-data",str(license_dir)+":licenses","--add-data",str(ROOT/"LICENSE")+":.",
             "--add-data",str(ROOT/"inferfit/memory_kernel.c")+":inferfit",
             "--exclude-module","tkinter","--exclude-module","PySide6.QtNetwork",
             "--exclude-module","PySide6.QtQml","--exclude-module","PySide6.QtQuick",
             str(ROOT/"windows/entry.py")]
        subprocess.run(cmd,check=True)
        exe=scratch/"exe/InferFit.exe"
        result=scratch/"check.json"
        env=dict(os.environ)
        for k in ("PYTHONPATH","PYTHONHOME","INFERFIT_PROFILE","INFERFIT_LAB","INFERFIT_LANG","QT_PLUGIN_PATH"):
            env.pop(k,None)
        env["PATH"]=os.pathsep.join([os.environ["SystemRoot"],str(Path(os.environ["SystemRoot"])/"System32")])
        test=subprocess.run([exe,"--self-test",result],cwd=exe.parent,env=env,timeout=125)
        print(result.read_text(encoding="utf-8") if result.exists() else "No self-test output")
        test.check_returncode()
        if not json.loads(result.read_text())["ok"]:
            raise RuntimeError("Self-test failed")
        # Never glob the distribution directory: it can contain local user settings.
        shutil.copyfile(exe,dest/"InferFit.exe")
        with zipfile.ZipFile(out/f"{name}.zip","w",zipfile.ZIP_DEFLATED) as z:
            z.write(exe,"InferFit.exe")
            for item in ("LICENSE","README.zh-CN.txt","README.en.txt","profile.example.json","SECURITY.md"):
                z.write(pkg/item,item)
            for item in license_dir.iterdir():
                z.write(item,"licenses/"+item.name)
        print("SHA256 ",hashlib.sha256(exe.read_bytes()).hexdigest())
        print(dest/"InferFit.exe")


if __name__=="__main__":
    build_exe()
