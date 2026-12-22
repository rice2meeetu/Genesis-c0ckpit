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
