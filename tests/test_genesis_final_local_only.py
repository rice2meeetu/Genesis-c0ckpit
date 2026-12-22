from pathlib import Path

from PyQt6.QtCore import QCoreApplication, QObject, pyqtSignal

from genesis.backend_bridge import BackendBridge


class FakeGeneration(QObject):
    busyChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.busy = False


def test_backend_bridge_is_local_only_even_when_remote_methods_are_called():
    app = QCoreApplication.instance() or QCoreApplication([])
    bridge = BackendBridge(FakeGeneration())
    bridge.setMode("RUNPOD")
    bridge.setEndpoint("https://example.invalid")
    bridge.connectRemote()
    assert bridge.mode == "LOCAL"
    assert bridge.endpoint == ""
    assert bridge.connected is False
    assert "disabled" in bridge.message.casefold()



def test_retired_camera_assistant_and_mungbean_actions_are_not_callable():
    root = Path(__file__).resolve().parents[1]
    source = (root / "qt_cockpit.py").read_text(encoding="utf-8")
    module = source[source.index("class ModuleBridge(QObject):"):source.index("class GenerationBridge(QObject):")]
    assert "cameraStreams" not in module
    assert "refreshCameras" not in module
    assert "GO2RTC_URL" not in module
    assert "_open_grok_runpod" not in module
    assert "QWEN_SERVICE" not in module
    assert "This module is excluded from the GENESIS FINAL local cockpit." in module
