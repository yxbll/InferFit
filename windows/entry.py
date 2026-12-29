"""Windowed entry point. The same application can host an isolated benchmark worker."""
import os
from pathlib import Path
import sys
import json
import tempfile
import traceback
import zipfile
import io


def check(out):
    """Offline, reproducible startup check for the actual frozen distribution."""
    from inferfit import __version__,remote,password_ssh
    ssh_version=password_ssh.backend().__version__
    from inferfit.studio.app import application,Studio,PAGES
    from inferfit.studio.store import Store
    from inferfit.studio.jobs import launch
    from PySide6.QtCore import Qt
    payload=remote.program_bytes()
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if z.testzip() or "inferfit/observer.py" not in z.namelist():
            raise ValueError("Missing receiver")
    app=application()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        store=Store(root)
        # No sampling, service or API calls. Exercise the real desktop and child path.
        window=Studio(store,"zh-CN")
        window.setAttribute(Qt.WA_DontShowOnScreen)
        window.show()
        rendered=[]
        for index in (0,1):
            window.language.setCurrentIndex(index)
            for page in PAGES:
                window.go(page)
                app.processEvents()
                if window.grab().isNull():
                    raise ValueError("Qt render failed")
                rendered.append([window.lang,page])
        window.go("test")
        page=window.page
        page.mode.setCurrentIndex(page.mode.findData("custom"))
        page.settings.inputs.setText("512, 2K")
        page.begin(True)
        if "6 runs" not in window.output or window.job:
            raise RuntimeError("Custom preview failed")
        from inferfit.studio.dialogs import ServerEditor
        editor=ServerEditor(window)
        editor.setAttribute(Qt.WA_DontShowOnScreen)
        editor.show()
        app.processEvents()
        if not editor.password.isVisible() or editor.hostname.isVisible() or not editor.password_tab.isChecked():
            raise RuntimeError("Login editor failed")
        editor.key_tab.click()
        if not editor.identity.isVisible() or editor.password.isVisible():
            raise RuntimeError("Key editor failed")
        editor.reject()
        window.close()
        child,log=launch(root,"preview",["local","auto","--dry-run"],"en")
        if child.wait(timeout=60)!=0 or "Preview only" not in log.read_text(encoding="utf-8"):
            raise ValueError("Worker preview failed")
        out.write_text(json.dumps(dict(ok=True,version=__version__,frozen=bool(getattr(sys,"frozen",False)),
                                     screens=rendered,ssh=ssh_version,agent_bytes=len(payload)),indent=2),encoding="utf-8")
    return 0


def main():
    if sys.argv[1:2]==["--_job"]:
        from inferfit import cli
        log=Path(sys.argv[2])
        if log.suffix!=".log" or log.parent.name!="logs":
            return 2
        with log.open("x",encoding="utf-8",buffering=1) as stream:
            sys.stdout=sys.stderr=stream
            try:
                return cli.main(sys.argv[3:])
            except Exception:
                traceback.print_exc()
                return 2
    if sys.argv[1:2]==["--self-test"]:
        dest=Path(sys.argv[2])
        if dest.suffix!=".json" or dest.exists():
            return 2
        try:
            return check(dest)
        except Exception:
            dest.write_text(json.dumps(dict(ok=False,error=traceback.format_exc())),encoding="utf-8")
            return 2
    from inferfit.studio.app import main as start
    return start(sys.argv[1:])


if __name__=="__main__":
    raise SystemExit(main())
