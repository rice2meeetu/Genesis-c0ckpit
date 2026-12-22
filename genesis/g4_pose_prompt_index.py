"""Validated reader for the imported G4 unified pose/prompt catalogue.

The bundled index contains 808 canonical exact prompt pairs. Source records
removed from the visible list are retained as duplicate_sources provenance,
so all 1,300 original source versions remain addressable by their IDs.
Fuzzy pose links are never promoted to automatic matches.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

INDEX_PATH = (
    Path(__file__).resolve().parent
    / "reference"
    / "prompt_maps"
    / "G4_UNIFIED_POSE_PROMPT_INDEX_20261209.json"
)
EXPECTED_SCHEMA = "g4-pose-prompt-index-v1"


class G4PosePromptIndex:
    def __init__(self, payload: dict[str, Any]):
        if not isinstance(payload, dict) or payload.get("schema") != EXPECTED_SCHEMA:
            raise ValueError("Unsupported G4 pose/prompt index schema.")
        prompts = payload.get("prompts")
        if not isinstance(prompts, list):
            raise ValueError("G4 prompt index is missing its prompts list.")
        self.payload = payload
        self.prompts = prompts
        self.negative_presets = payload.get("negative_presets") or []
        self.camera_angles = payload.get("camera_angles") or []
        self.pose_matches = payload.get("pose_matches") or {}
        self.review_candidates = payload.get("review_candidates") or {}
        self.counts = payload.get("counts") or {}
        if not isinstance(self.negative_presets, list) or not isinstance(self.camera_angles, list):
            raise ValueError("G4 prompt index camera/negative catalogue is invalid.")
        if not isinstance(self.pose_matches, dict) or not isinstance(self.review_candidates, dict):
            raise ValueError("G4 pose match catalogue is invalid.")

        self.by_id: dict[str, dict[str, Any]] = {}
        self.alias_to_canonical: dict[str, str] = {}
        exact_pairs: set[tuple[str, str]] = set()
        for prompt in self.prompts:
            if not isinstance(prompt, dict):
                raise ValueError("G4 prompt record is not an object.")
            prompt_id = str(prompt.get("id") or "")
            positive = str(prompt.get("positive") or "")
            negative = str(prompt.get("negative") or "")
            if not prompt_id or not positive:
                raise ValueError(f"G4 prompt record {prompt_id!r} is missing an ID or positive prompt.")
            if prompt_id in self.by_id or prompt_id in self.alias_to_canonical:
                raise ValueError(f"Duplicate G4 canonical prompt ID: {prompt_id}")
            pair = (positive, negative)
            if pair in exact_pairs:
                raise ValueError("G4 prompt index contains an exact duplicate positive/negative pair.")
            exact_pairs.add(pair)
            digest = prompt.get("prompt_sha256")
            if digest and digest != hashlib.sha256(positive.encode("utf-8")).hexdigest():
                raise ValueError(f"G4 prompt hash mismatch for {prompt_id}.")
            self.by_id[prompt_id] = prompt

        original_ids = set(self.by_id)
        duplicate_count = 0
        for canonical_id, prompt in self.by_id.items():
            duplicates = prompt.get("duplicate_sources") or []
            if not isinstance(duplicates, list):
                raise ValueError(f"G4 duplicate provenance is invalid for {canonical_id}.")
            for duplicate in duplicates:
                if not isinstance(duplicate, dict):
                    raise ValueError(f"G4 duplicate provenance entry is invalid for {canonical_id}.")
                source_id = str(duplicate.get("id") or duplicate.get("original_id") or "")
                if not source_id or source_id in original_ids or source_id in self.alias_to_canonical:
                    raise ValueError(f"Duplicate or missing G4 source prompt ID: {source_id!r}")
                self.alias_to_canonical[source_id] = canonical_id
                duplicate_count += 1

        source_total = len(self.by_id) + duplicate_count
        expected_total = int(self.counts.get("original_prompt_versions", source_total))
        expected_unique = int(self.counts.get("prompt_versions", len(self.by_id)))
        expected_duplicates = int(self.counts.get("removed_duplicate_records", duplicate_count))
        if source_total != expected_total or len(self.by_id) != expected_unique or duplicate_count != expected_duplicates:
            raise ValueError(
                "G4 prompt counts do not reconcile: "
                f"{source_total} source IDs / {len(self.by_id)} canonical / {duplicate_count} duplicate sources."
            )
        self.duplicate_source_count = duplicate_count

    @classmethod
    def load(cls, path: str | Path = INDEX_PATH) -> "G4PosePromptIndex":
        payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return cls(payload)

    @property
    def original_prompt_count(self) -> int:
        return len(self.by_id) + self.duplicate_source_count

    def resolve_prompt_id(self, prompt_id: str) -> str | None:
        """Resolve either a canonical ID or a retained duplicate-source ID."""
        prompt_id = str(prompt_id)
        if prompt_id in self.by_id:
            return prompt_id
        return self.alias_to_canonical.get(prompt_id)

    def prompt_for_id(self, prompt_id: str) -> dict[str, Any] | None:
        canonical = self.resolve_prompt_id(prompt_id)
        return self.by_id.get(canonical) if canonical else None

    def exact_matches_for_pose(self, pose_id: str) -> list[dict[str, Any]]:
        """Return only explicitly exact links; fuzzy candidates require review."""
        rows = []
        for match in self.pose_matches.get(str(pose_id), []):
            if not isinstance(match, dict) or match.get("match_type") != "exact":
                continue
            prompt = self.prompt_for_id(str(match.get("prompt_id") or ""))
            if prompt is not None:
                rows.append({"score": match.get("score", 100), "prompt": prompt})
        return rows

    def fuzzy_matches_for_pose(self, pose_id: str) -> list[dict[str, Any]]:
        """Return fuzzy proposals separately so UI callers can label them for review."""
        rows = []
        for match in self.pose_matches.get(str(pose_id), []):
            if isinstance(match, dict) and match.get("match_type") == "fuzzy_review":
                prompt = self.prompt_for_id(str(match.get("prompt_id") or ""))
                if prompt is not None:
                    rows.append({"score": match.get("score", 0), "prompt": prompt, "review_required": True})
        for match in self.review_candidates.get(str(pose_id), []):
            if isinstance(match, dict):
                prompt = self.prompt_for_id(str(match.get("prompt_id") or ""))
                if prompt is not None:
                    rows.append({"score": match.get("score", 0), "prompt": prompt, "review_required": True})
        return rows

    def ui_rows(self) -> list[dict[str, Any]]:
        """Return the canonical prompt catalogue with provenance counts for a UI."""
        rows = []
        for prompt in self.prompts:
            duplicates = prompt.get("duplicate_sources") or []
            rows.append({
                "id": str(prompt["id"]),
                "name": str(prompt.get("name") or prompt["id"]),
                "category": str(prompt.get("category") or ""),
                "camera": str(prompt.get("camera") or ""),
                "platform": str(prompt.get("platform") or ""),
                "positive": str(prompt.get("positive") or ""),
                "negative": str(prompt.get("negative") or ""),
                "source": str(prompt.get("source") or ""),
                "source_catalog": str(prompt.get("source_catalog") or ""),
                "historical_success": str(prompt.get("historical_success") or ""),
                "historical_success_rank": prompt.get("historical_success_rank"),
                "duplicate_count": len(duplicates),
                "original_ids": [str(item.get("id") or item.get("original_id") or "") for item in duplicates],
                "prompt_sha256": str(prompt.get("prompt_sha256") or ""),
            })
        return rows


def load_g4_prompt_catalogue(path: str | Path = INDEX_PATH) -> list[dict[str, Any]]:
    """Convenience loader for the premium QML prompt helper."""
    return G4PosePromptIndex.load(path).ui_rows()
