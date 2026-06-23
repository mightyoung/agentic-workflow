#!/usr/bin/env python3
"""
Lightweight metrics aggregation for skillreduce work.

Maintains a small `.omx/metrics.json` summary so skill routing/injection costs
are observable without depending on heavy telemetry infrastructure.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


METRICS_PATH = Path(".omx") / "metrics.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _default_metrics() -> dict[str, Any]:
    return {
        "total_turns": 0,
        "session_turns": 0,
        "last_activity": _now_iso(),
        "session_input_tokens": 0,
        "session_output_tokens": 0,
        "session_total_tokens": 0,
        "router_meta_only_count": 0,
        "router_body_read_count": 0,
        "router_close_call_fallback_count": 0,
        "skill_injection_events": 0,
        "skill_injection_tokens_total": 0,
        "reference_tier_loaded_count": 0,
        "last_skill_injection_phase": "",
        "last_skill_activation_level": 0,
        "last_estimated_skill_tokens": 0,
        "last_reference_selectors": [],
        "skill_injection_by_phase": {},
        "activation_level_counts": {},
        "reference_selector_counts": {},
        "reference_selector_counts_by_phase": {},
    }


def _metrics_path(workdir: str = ".") -> Path:
    return Path(workdir) / METRICS_PATH


def _load_metrics(workdir: str = ".") -> dict[str, Any]:
    path = _metrics_path(workdir)
    if not path.exists():
        return _default_metrics()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            merged = _default_metrics()
            merged.update(data)
            return merged
    except (OSError, json.JSONDecodeError):
        pass
    return _default_metrics()


def _save_metrics(workdir: str, data: dict[str, Any]) -> None:
    path = _metrics_path(workdir)
    path.parent.mkdir(parents=True, exist_ok=True)
    data["last_activity"] = _now_iso()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record_router_rerank(mode: str, workdir: str = ".") -> bool:
    data = _load_metrics(workdir)
    if mode == "meta_only":
        data["router_meta_only_count"] = int(data.get("router_meta_only_count", 0)) + 1
    elif mode == "body_read":
        data["router_body_read_count"] = int(data.get("router_body_read_count", 0)) + 1
        data["router_close_call_fallback_count"] = int(data.get("router_close_call_fallback_count", 0)) + 1
    else:
        return False
    _save_metrics(workdir, data)
    return True


def record_skill_injection(
    phase: str,
    activation_level: int,
    estimated_tokens: int,
    reference_loaded: bool,
    reference_selectors: list[str] | None = None,
    workdir: str = ".",
) -> bool:
    data = _load_metrics(workdir)
    phase_key = (phase or "").upper()
    activation_key = str(int(activation_level))
    selectors = [str(item).strip() for item in (reference_selectors or []) if str(item).strip()]

    data["skill_injection_events"] = int(data.get("skill_injection_events", 0)) + 1
    data["skill_injection_tokens_total"] = int(data.get("skill_injection_tokens_total", 0)) + int(estimated_tokens)
    data["last_skill_injection_phase"] = phase_key
    data["last_skill_activation_level"] = int(activation_level)
    data["last_estimated_skill_tokens"] = int(estimated_tokens)
    data["last_reference_selectors"] = selectors
    if reference_loaded:
        data["reference_tier_loaded_count"] = int(data.get("reference_tier_loaded_count", 0)) + 1

    by_phase = data.get("skill_injection_by_phase", {})
    if not isinstance(by_phase, dict):
        by_phase = {}
    by_phase[phase_key] = int(by_phase.get(phase_key, 0)) + 1
    data["skill_injection_by_phase"] = by_phase

    by_level = data.get("activation_level_counts", {})
    if not isinstance(by_level, dict):
        by_level = {}
    by_level[activation_key] = int(by_level.get(activation_key, 0)) + 1
    data["activation_level_counts"] = by_level

    selector_counts = data.get("reference_selector_counts", {})
    if not isinstance(selector_counts, dict):
        selector_counts = {}
    selector_counts_by_phase = data.get("reference_selector_counts_by_phase", {})
    if not isinstance(selector_counts_by_phase, dict):
        selector_counts_by_phase = {}
    phase_selector_counts = selector_counts_by_phase.get(phase_key, {})
    if not isinstance(phase_selector_counts, dict):
        phase_selector_counts = {}
    for selector in selectors:
        selector_counts[selector] = int(selector_counts.get(selector, 0)) + 1
        phase_selector_counts[selector] = int(phase_selector_counts.get(selector, 0)) + 1
    data["reference_selector_counts"] = selector_counts
    if selectors:
        selector_counts_by_phase[phase_key] = phase_selector_counts
    data["reference_selector_counts_by_phase"] = selector_counts_by_phase

    _save_metrics(workdir, data)
    return True
