"""Capture Studio from an existing recording without exposing its source metadata.

Use only a recording you are authorized to publish in anonymized form. Inspect
all rendered images manually before publishing. No live host is contacted.
"""
import argparse
from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
for var in ("INFERFIT_PROFILE", "INFERFIT_LAB", "INFERFIT_LANG"):
    os.environ.pop(var, None)
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import Qt
from inferfit.studio.app import application, Studio
from inferfit.studio.dashboard import HistoryView
from inferfit.studio.dialogs import ProviderEditor
from inferfit.studio.history import read_points
from inferfit.studio.store import Store


def anonymize(path):
    points = read_points(path)
    start = datetime.fromisoformat(points[0]["at"])
    fields = ("cpu_pct", "gpu_pct", "ram_pct", "vram_pct", "memory_active_pct",
              "temp_c", "power_w", "sm_mhz", "rx_mb_s", "tx_mb_s",
              "rx_mb_s_invalid", "tx_mb_s_invalid")
    result = []
    for point in points:
        seconds = int((datetime.fromisoformat(point["at"]) - start).total_seconds())
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        row = {k: point[k] for k in fields if k in point}
        row["time"] = f"{hours:02}:{minutes:02}:{seconds:02}"
        result.append(row)
    return result


def render(app, store, lang, points):
    def capture(widget, name):
        app.processEvents()
        shot = widget.grab()
        if shot.isNull() or not shot.save(str(OUT / f"{name}-{lang}.png")):
            raise RuntimeError("Capture failed")

    hidden = "已脱敏" if lang=="zh-CN" else "Redacted"
    store.update(servers=[dict(id="recording",name=hidden)],active="recording")
    window = Studio(store,lang)
    window.resize(1220,806)
    window.setAttribute(Qt.WA_DontShowOnScreen)
    window.show()
    window.timeline.add({"hardware":dict(cpu=None, threads=None, ram_gib=None,
        platform=None, gpu_index=None, gpus=[],
        source=window.t("实测记录 · 相对时间 · 设备信息已隐藏",
                        "Recorded telemetry · elapsed time · hardware identifiers hidden"))})
    for sample in points:
        window.timeline.add({"sample":sample})
    window.badges()
    window.page.refresh()
    for i in (0,2,3):
        window.page.stats[i].note.setText(hidden)
    capture(window,"monitor")

    history = HistoryView(window,Path("recording.zip"),points)
    history.setAttribute(Qt.WA_DontShowOnScreen)
    history.show()
    capture(history,"history")
    history.close()

    window.select_host("local")
    window.go("test")
    page=window.page
    page.mode.setCurrentIndex(page.mode.findData("custom"))
    page.settings.inputs.setText("2K, 4K, 8K")
    page.begin(True)
    capture(window,"custom")

    dialog=ProviderEditor(window)
    dialog.setAttribute(Qt.WA_DontShowOnScreen)
    dialog.show()
    dialog.save.setFocus()
    capture(dialog,"provider")
    dialog.reject()
    window.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording",type=Path)
    args=parser.parse_args()
    sanitized=anonymize(args.recording)
    OUT.mkdir(parents=True,exist_ok=True)
    app=application()
    with patch("platform.node",return_value="—"), patch("subprocess.Popen",side_effect=AssertionError), \
         patch("socket.create_connection",side_effect=AssertionError):
        for lang in ("en","zh-CN"):
            with tempfile.TemporaryDirectory() as tmp:
                render(app,Store(tmp),lang,sanitized)
