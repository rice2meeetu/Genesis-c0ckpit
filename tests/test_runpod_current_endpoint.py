from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_primary_launcher_forces_local_backend_and_ignores_saved_remote_endpoint():
    text = (ROOT / "launch-qt-cockpit.sh").read_text(encoding="utf-8")
    assert "unset GENESIS_BACKEND_MODE GENESIS_RUNPOD_URL GENESIS_COMFY_URL" in text
    assert "unset GENESIS_RUNPOD_AUTOCONNECT GENESIS_RUNPOD_SSH_HOST" in text
    assert ".genesis-runpod-current" not in text
    assert "ensure-runpod-8189-tunnel.sh" not in text
    assert "qt_cockpit_linux_premium.py" in text


def test_legacy_runpod_launcher_is_a_disabled_stub():
    text = (ROOT / "launch-qt-cockpit-runpod.sh").read_text(encoding="utf-8")
    assert "Remote backend support is disabled" in text
    assert "ensure-runpod-8189-tunnel.sh" not in text
    assert "qt_cockpit_linux_premium.py" not in text
    assert "exit 2" in text


def test_saved_endpoint_file_remains_ignored_but_is_not_loaded():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".genesis-runpod-current" in text
