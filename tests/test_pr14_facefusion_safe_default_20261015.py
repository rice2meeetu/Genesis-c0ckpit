"""FaceFusion remains on its verified CPU provider until CUDA is tested."""
from PyQt6.QtCore import QCoreApplication
import qt_cockpit as c


def test_cpu_is_only_enabled_provider_until_cuda_is_verified():
    QCoreApplication.instance() or QCoreApplication([])
    bridge = c.GenerationBridge()
    assert bridge.faceFusionProvider == "cpu"
    for provider in ("migraphx", "cuda", "directml", "unknown"):
        bridge.setFaceFusionProvider(provider)
        assert bridge.faceFusionProvider == "cpu"
    bridge.setFaceFusionProvider("cpu")
    assert bridge.faceFusionProvider == "cpu"


def test_provider_cannot_change_during_busy_operation():
    QCoreApplication.instance() or QCoreApplication([])
    bridge = c.GenerationBridge()
    bridge._set_busy(True)
    bridge.setFaceFusionProvider("migraphx")
    assert bridge.faceFusionProvider == "cpu"
    bridge._set_busy(False)


def test_qml_displays_verified_cpu_provider_without_amd_controls():
    qml=(c.PROJECT_ROOT/"genesis/qt_ui/MainPremiumLinux.qml").read_text()
    assert "FaceFusion provider · CPU (verified)" in qml
    assert "MIGraphX" not in qml
    assert "AMD GPU" not in qml


if __name__ == "__main__":
    test_cpu_is_only_enabled_provider_until_cuda_is_verified()
    test_provider_cannot_change_during_busy_operation()
    test_qml_displays_verified_cpu_provider_without_amd_controls()
