"""Launch the premium Linux GENESIS c0ckpit UI.

This launcher reuses the established Linux generation/backend bridges from
``qt_cockpit.py`` while loading the premium task-first QML shell. It keeps the
full local pose index available, restores the local GENESIS AI workspace, and
exposes the same validated model, LoRA, workflow, media and service actions as
the existing cockpit backend.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# Keep embedded ComfyUI graph editing on software rendering.
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
    os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "") + " --disable-gpu --disable-gpu-compositing"
).strip()

# Ignore saved remote backend endpoints in this local-only GENESIS FINAL build.
for _key in ("GENESIS_RUNPOD_URL", "GENESIS_COMFY_URL", "GENESIS_RUNPOD_AUTOCONNECT"):
    os.environ.pop(_key, None)
from pathlib import Path

from PyQt6.QtCore import QObject, QLockFile, QTimer, QUrl
from PyQt6.QtGui import QIcon
from PyQt6.QtQml import QQmlApplicationEngine, QQmlExpression
from PyQt6.QtWidgets import QApplication

from genesis.media_bridge import MediaBridge
from genesis.canvas_bridge import CanvasBridge
from genesis.skeleton_editor import SkeletonEditorBridge
from genesis.workflow_graph_editor import WorkflowGraphBridge
from genesis.backend_bridge import BackendBridge
from qt_cockpit import (
    ASSET_ROOT,
    PROJECT_ROOT,
    UI_ROOT,
    GenerationBridge,
    LayoutSettingsBridge,
    ModuleBridge,
    load_curated_pose_presets,
    load_generation_profiles,
    load_grok_preset_items,
    load_pose_items,
    load_runtime_status,
)


PAGE_INDEXES = {
    "create": 0,
    "poses": 1,
    "workflow": 2,
    "media": 3,
    "photos": 4,
    "entertainment": 6,
    "system": 7,
    "edit": 8,
    "posemaker": 9,
    "settings": 10,
    "face-swap": 12,
    "home": 14,
    "characters": 15,
}

FACE_SWAP_STACK_MARKER = "\n                // GENESIS_FACE_SWAP_PAGE"
GROK_STACK_MARKER = "\n                // GENESIS_GROK_PAGE_INSERT"


def compose_premium_qml(source: str) -> str:
    """Keep reserved page slots stable while excluding Assistant, Camera and MUNGBEAN."""
    if source.count(FACE_SWAP_STACK_MARKER) != 1:
        raise ValueError("Premium Linux QML Face Swap page boundary changed.")
    if source.count(GROK_STACK_MARKER) != 1:
        raise ValueError("Premium Linux QML MUNGBEAN page boundary changed.")
    source = source.replace(
        FACE_SWAP_STACK_MARKER,
        '\n                Item { objectName: "disabledAssistantPage" }\n                // GENESIS_FACE_SWAP_PAGE',
        1,
    )
    source = source.replace(
        GROK_STACK_MARKER,
        '\n                Item { objectName: "disabledMungbeanPage" }\n                // GENESIS_GROK_PAGE_INSERT',
        1,
    )
    return source


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--screenshot")
    parser.add_argument("--review-image", help="Local image for CPU-only screenshot review")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--page", choices=tuple(PAGE_INDEXES), default="home")
    args, qt_args = parser.parse_known_args()

    runtime_dir = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
    runtime_dir.mkdir(parents=True, exist_ok=True)
    singleton_lock = QLockFile(str(runtime_dir / "genesis-cockpit-premium.lock"))
    singleton_lock.setStaleLockTime(0)
    if not singleton_lock.tryLock(0):
        return 0

    sys.argv = [sys.argv[0], *qt_args]
    app = QApplication(sys.argv)
    app.setApplicationName("GENESIS c0ckpit")
    app.setWindowIcon(QIcon(str(PROJECT_ROOT / "genesis/assets/genesis-cockpit-icon-balanced-final.png")))

    engine = QQmlApplicationEngine()
    context = engine.rootContext()
    context.setContextProperty("genesisAssetRoot", QUrl.fromLocalFile(str(ASSET_ROOT) + "/"))
    context.setContextProperty("genesisUiRoot", QUrl.fromLocalFile(str(UI_ROOT) + "/"))
    pose_rows = load_pose_items(limit=600)
    try:
        from genesis.g4_pose_library import load_g4_pose_items
        g4_pose_rows = load_g4_pose_items(limit=226)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        g4_pose_rows = []
        print(f"G4 keypoint pose library unavailable: {exc}", file=sys.stderr)
    pose_rows.extend(g4_pose_rows)
    context.setContextProperty("poseItems", pose_rows)
    context.setContextProperty("g4PoseItems", g4_pose_rows)
    try:
        from genesis.g4_pose_prompt_index import G4PosePromptIndex
        g4_prompt_index = G4PosePromptIndex.load()
        g4_prompt_rows = g4_prompt_index.ui_rows()
        g4_negative_presets = g4_prompt_index.negative_presets
        g4_camera_angles = g4_prompt_index.camera_angles
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        g4_prompt_rows, g4_negative_presets, g4_camera_angles = [], [], []
        print(f"G4 prompt catalogue unavailable: {exc}", file=sys.stderr)
    context.setContextProperty("g4PromptCatalogue", g4_prompt_rows)
    context.setContextProperty("g4NegativePresets", g4_negative_presets)
    context.setContextProperty("g4CameraAngles", g4_camera_angles)
    curated_rows = load_curated_pose_presets(pose_rows=pose_rows)
    for row in g4_prompt_rows:
        prompt_id = str(row.get("id") or "")
        positive = str(row.get("positive") or "").strip()
        if not prompt_id or not positive:
            continue
        curated_rows.append({
            "id": "g4-prompt:" + prompt_id,
            "sourcePromptId": prompt_id,
            "label": "G4 · " + str(row.get("name") or prompt_id),
            "name": str(row.get("name") or prompt_id),
            "category": str(row.get("category") or "General"),
            "collection": "G4 Prompt Library",
            "prompt": positive,
            "negativePrompt": str(row.get("negative") or ""),
            "promptSource": "G4_UNIFIED_PROMPT_CATALOGUE",
            "promptTemplateId": prompt_id,
            "sourceMetadata": {
                "attribution": "G4 prompt catalog · " + str(row.get("source_catalog") or row.get("source") or "historical source"),
                "historical_success": str(row.get("historical_success") or ""),
                "duplicate_source_ids": list(row.get("original_ids") or []),
            },
            "duplicateCount": int(row.get("duplicate_count") or 0),
            "historicalSuccess": str(row.get("historical_success") or ""),
            "requiresPoseSelection": False,
        })
    for row in g4_camera_angles:
        cue_id = str(row.get("id") or row.get("name") or "")
        cue = str(row.get("prompt") or "").strip()
        if not cue_id or not cue:
            continue
        curated_rows.append({
            "id": "g4-camera:" + cue_id,
            "label": "Camera · " + str(row.get("name") or cue_id),
            "name": str(row.get("name") or cue_id),
            "category": "Camera",
            "collection": "G4 Camera Cues",
            "prompt": cue,
            "negativePrompt": "",
            "promptSource": "G4_CAMERA_CUE",
            "sourceMetadata": {"attribution": "G4 camera-angle cue"},
            "requiresPoseSelection": False,
        })
    context.setContextProperty("curatedPosePresets", curated_rows)
    context.setContextProperty("grokPresetItems", load_grok_preset_items())
    context.setContextProperty("runtimeStatus", load_runtime_status(probe_remote=False))

    context.setContextProperty("generationProfiles", [])
    context.setContextProperty("runtimeStatus", load_runtime_status(probe_remote=False))

    generation_bridge = GenerationBridge(app)
    backend_bridge = BackendBridge(generation_bridge, app)
    generation_bridge.backend_router = backend_bridge
    context.setContextProperty("backendBridge", backend_bridge)
    layout_bridge = LayoutSettingsBridge(app)
    module_bridge = ModuleBridge(app)
    module_bridge.backend_router = backend_bridge
    media_bridge = MediaBridge(app)
    media_bridge.backend_router = backend_bridge
    canvas_bridge = CanvasBridge(app)
    canvas_media_bridge = MediaBridge(app)
    canvas_media_bridge.backend_router = backend_bridge
    canvas_bridge.attach_media_tools(canvas_media_bridge)
    context.setContextProperty("genesisBridge", generation_bridge)
    context.setContextProperty("genesisLayout", layout_bridge)
    context.setContextProperty("moduleBridge", module_bridge)
    context.setContextProperty("mediaBridge", media_bridge)
    context.setContextProperty("canvasBridge", canvas_bridge)
    skeleton_bridge = SkeletonEditorBridge(app)
    context.setContextProperty("skeletonBridge", skeleton_bridge)
    workflow_graph_bridge = WorkflowGraphBridge(app)
    context.setContextProperty("workflowGraphBridge", workflow_graph_bridge)

    qml_path = UI_ROOT / "MainPremiumLinux.qml"
    qml_source = compose_premium_qml(qml_path.read_text(encoding="utf-8"))
    engine.loadData(qml_source.encode("utf-8"), QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        return 1

    runtime_monitor = None
    if not args.screenshot:
        runtime_monitor = backend_bridge
        runtime_monitor.statusReady.connect(
            lambda status: context.setContextProperty("runtimeStatus", status)
        )
        runtime_monitor.profilesReady.connect(
            lambda profiles: context.setContextProperty("generationProfiles", profiles)
        )
        QTimer.singleShot(0, runtime_monitor.start)

    window = engine.rootObjects()[0]
    window.setProperty("pageIndex", PAGE_INDEXES[args.page])
    from genesis.pose_workbench import POSE_WORKBENCH_HANDOFF_FILE, consume_pose_workbench_handoff
    def accept_pose_handoff():
        if generation_bridge.busy or not POSE_WORKBENCH_HANDOFF_FILE.is_file():
            return
        try:
            source = window.property("generationSource").toLocalFile()
            pose = window.property("selectedPoseSource").toLocalFile()
            next_source, next_pose, _ = consume_pose_workbench_handoff(source, pose, "skeleton", POSE_WORKBENCH_HANDOFF_FILE)
            if next_source != source:
                window.setProperty("generationSource", QUrl.fromLocalFile(next_source))
            if next_source:
                # A source-bearing handoff is an explicit request to use it.
                window.setProperty("useSourceImageMode", True)
            if next_pose != pose:
                window.setProperty("selectedPoseSource", QUrl.fromLocalFile(next_pose))
                window.setProperty("selectedPoseThumbnail", QUrl.fromLocalFile(next_pose))
                window.setProperty("selectedPoseName", Path(next_pose).stem)
            window.setProperty("pageIndex", 1)
            generation_bridge._set_status("Pose handoff loaded · source and pose remain separate.")
        except ValueError as exc:
            generation_bridge._set_status(str(exc))
    if not args.screenshot:
        pose_handoff_timer = QTimer(app)
        pose_handoff_timer.timeout.connect(accept_pose_handoff)
        pose_handoff_timer.start(1000)
        accept_pose_handoff()
    if args.screenshot and args.review_image:
        review_image = Path(args.review_image).expanduser().resolve()
        if not review_image.is_file():
            raise ValueError("Review image must be an existing local file")
        review_url = QUrl.fromLocalFile(str(review_image))
        window.setProperty("viewerSource", review_url)
        window.setProperty("editSource", review_url)
    if args.width or args.height:
        window.resize(max(1120, args.width or window.width()), max(720, args.height or window.height()))

    if args.screenshot:
        window.show()
        target = Path(args.screenshot).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)

        def save_screenshot() -> None:
            # Capture our own scene graph. This also works when the distro has
            # Qt Quick QML plugins but no Python PyQt6.QtQuick bindings.
            capture_item = window.findChild(QObject, "genesisScene")
            if capture_item is None:
                app.exit(2)
                return
            expression = QQmlExpression(
                engine.rootContext(), capture_item,
                "grabToImage(function(result) { "
                "result.saveToFile(" + json.dumps(str(target)) + "); Qt.quit(); })",
            )
            expression.evaluate()
            if expression.hasError():
                print(expression.error().toString(), file=sys.stderr)
                app.exit(2)

        QTimer.singleShot(2500, save_screenshot)
        QTimer.singleShot(15000, lambda: app.exit(2))
    else:
        window.showMaximized()

    result = app.exec()
    if args.screenshot and not target.is_file():
        return 2
    return result


if __name__ == "__main__":
    raise SystemExit(main())
