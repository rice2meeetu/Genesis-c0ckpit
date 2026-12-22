"""G4 pose-keypoint library with locally generated, cache-only skeleton references.

The imported G4 catalog intentionally excludes its Windows-local image paths.
Each record retains its original ID, aliases, category, composition and 17
COCO body keypoints. Preview PNGs are generated locally from those keypoints;
they are not claimed to be the original source photographs.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from genesis.g4_pose_prompt_index import G4PosePromptIndex

DATA_PATH = (
    Path(__file__).resolve().parent
    / "reference"
    / "pose_maps"
    / "G4_POSE_KEYPOINT_LIBRARY_20261209.json"
)
DEFAULT_CACHE = Path.home() / ".cache" / "genesis" / "g4_pose_skeletons"
POSE_EDGES = (
    (15, 13), (13, 11), (16, 14), (14, 12), (11, 12),
    (5, 11), (6, 12), (5, 6), (5, 7), (7, 9),
    (6, 8), (8, 10), (0, 1), (0, 2), (1, 3), (2, 4),
    (3, 5), (4, 6),
)
POSE_COLOUR = (224, 185, 105)
JOINT_COLOUR = (255, 231, 179)
BACKGROUND = (7, 10, 15)
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def load_g4_pose_records(path: str | Path = DATA_PATH) -> list[dict[str, Any]]:
    """Load and strictly validate the source-keypoint records."""
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict) or payload.get("schema") != "g4-pose-keypoint-library-v1":
        raise ValueError("Unsupported G4 pose-keypoint library schema.")
    rows = payload.get("poses")
    if not isinstance(rows, list):
        raise ValueError("G4 pose-keypoint library is missing its poses list.")
    records = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("G4 pose-keypoint entry is not an object.")
        pose_id = str(row.get("id") or "")
        name = str(row.get("name") or "").strip()
        points = row.get("keypoints")
        if not _ID_RE.fullmatch(pose_id) or pose_id in seen:
            raise ValueError(f"Invalid or duplicate G4 pose ID: {pose_id!r}")
        if not name or not isinstance(points, list) or len(points) != 17:
            raise ValueError(f"G4 pose {pose_id!r} needs a name and exactly 17 body keypoints.")
        validated_points = []
        for point in points:
            if not isinstance(point, (list, tuple)) or len(point) < 3:
                raise ValueError(f"G4 pose {pose_id!r} contains a malformed keypoint.")
            x, y, visibility = (float(point[0]), float(point[1]), float(point[2]))
            if not all(math.isfinite(value) for value in (x, y, visibility)):
                raise ValueError(f"G4 pose {pose_id!r} contains non-finite coordinates.")
            # Original multi-person edge-clipped poses include small negative X.
            if not (-0.2 <= x <= 1.2 and -0.2 <= y <= 1.2):
                raise ValueError(f"G4 pose {pose_id!r} contains out-of-range coordinates.")
            validated_points.append([x, y, visibility])
        clean = dict(row)
        clean["id"] = pose_id
        clean["name"] = name
        clean["keypoints"] = validated_points
        seen.add(pose_id)
        records.append(clean)
    expected = int((payload.get("counts") or {}).get("poses", len(records)))
    if len(records) != expected:
        raise ValueError(f"G4 pose count mismatch: expected {expected}, received {len(records)}.")
    return records


def render_g4_skeleton(
    pose: dict[str, Any],
    destination: str | Path,
    size: tuple[int, int] = (256, 384),
) -> Path:
    """Render a normalized COCO-17 body skeleton into a local PNG preview."""
    width, height = (int(size[0]), int(size[1]))
    if width < 64 or height < 96 or width > 2048 or height > 3072:
        raise ValueError("Skeleton preview dimensions are outside the safe range.")
    points = pose.get("keypoints")
    if not isinstance(points, list) or len(points) != 17:
        raise ValueError("A G4 skeleton preview requires exactly 17 keypoints.")

    supersample = 2
    W, H = width * supersample, height * supersample
    margin = int(min(W, H) * 0.08)
    coords = []
    visible = []
    for raw in points:
        x, y, score = float(raw[0]), float(raw[1]), float(raw[2])
        coords.append((
            int(margin + min(1.0, max(0.0, x)) * (W - margin * 2)),
            int(margin + min(1.0, max(0.0, y)) * (H - margin * 2)),
        ))
        visible.append(score > 0)

    image = Image.new("RGB", (W, H), BACKGROUND)
    draw = ImageDraw.Draw(image)
    line_width = max(2, supersample * 2)
    joint_radius = max(3, supersample * 3)
    for left, right in POSE_EDGES:
        if visible[left] and visible[right]:
            draw.line((coords[left], coords[right]), fill=POSE_COLOUR, width=line_width)
    for index, (x, y) in enumerate(coords):
        if visible[index]:
            draw.ellipse(
                (x - joint_radius, y - joint_radius, x + joint_radius, y + joint_radius),
                fill=JOINT_COLOUR,
                outline=POSE_COLOUR,
                width=supersample,
            )
    draw.rounded_rectangle(
        (2 * supersample, 2 * supersample, W - 2 * supersample, H - 2 * supersample),
        radius=6 * supersample,
        outline=(55, 64, 76),
        width=supersample,
    )
    image = image.resize((width, height), Image.Resampling.LANCZOS)

    destination = Path(destination).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.stem + ".tmp.png")
    try:
        image.save(temporary, format="PNG", optimize=True)
        os.replace(temporary, destination)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
    return destination


def load_g4_pose_items(
    *,
    limit: int = 226,
    cache_dir: str | Path | None = None,
    data_path: str | Path = DATA_PATH,
    prompt_index: G4PosePromptIndex | None = None,
) -> list[dict[str, Any]]:
    """Return QML-compatible G4 skeleton poses plus exact prompt links.

    Fuzzy prompt candidates are counted separately and never become active
    prompts automatically. Recommended LoRAs remain descriptive hints only.
    """
    if int(limit) < 0:
        raise ValueError("Pose limit cannot be negative.")
    cache_root = Path(cache_dir).expanduser() if cache_dir is not None else DEFAULT_CACHE
    cache_root.mkdir(parents=True, exist_ok=True)
    cache_root = cache_root.resolve()
    records = load_g4_pose_records(data_path)
    if prompt_index is None:
        prompt_index = G4PosePromptIndex.load()
    results = []
    for pose in records[:int(limit)]:
        pose_id = pose["id"]
        fingerprint = hashlib.sha256(
            json.dumps(pose["keypoints"], separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:10]
        target = cache_root / f"{pose_id}_{fingerprint}.png"
        if not target.is_file() or target.stat().st_size == 0:
            render_g4_skeleton(pose, target)
        target = target.resolve()
        if not target.is_relative_to(cache_root):
            raise ValueError("Generated G4 skeleton escaped its configured cache directory.")

        exact = prompt_index.exact_matches_for_pose(pose_id)
        fuzzy = prompt_index.fuzzy_matches_for_pose(pose_id)
        exact_ids = [str(row["prompt"]["id"]) for row in exact]
        aliases = [str(value) for value in (pose.get("aliases") or []) if str(value).strip()]
        metadata = {
            "source": "G4_KEYPOINT_CATALOG",
            "sourceId": pose_id,
            "composition": str(pose.get("composition") or ""),
            "aliases": aliases,
            "recommendedLora": pose.get("recommended_lora"),
            "matchScore": pose.get("match_score"),
            "tags": pose.get("tags") or [],
            "previewKind": "SKELETON_RENDERED_FROM_KEYPOINTS",
        }
        url = target.as_uri()
        results.append({
            "name": pose["name"],
            "category": str(pose.get("category") or "Other"),
            "resolution": "256x384",
            "source": url,
            "thumbnail": url,
            "poseId": f"g4:{pose_id}",
            "prompt": "",
            "negativePrompt": "",
            "promptSource": "G4_KEYPOINTS",
            "promptTemplateId": "",
            "promptMapped": bool(exact_ids),
            "sourceMetadata": metadata,
            "sourceKind": "G4_KEYPOINTS",
            "exactPromptIds": exact_ids,
            "exactPromptCount": len(exact_ids),
            "fuzzyPromptCount": len(fuzzy),
            "recommendedLora": pose.get("recommended_lora"),
        })
    return results
