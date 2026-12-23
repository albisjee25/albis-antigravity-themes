#!/usr/bin/env python3
"""
Antigravity Lifecycle Hook (SessionStart / PreInvocation) for Dragon Ball Z Theme Plugin.
- Maps active model -> Daima Mini Goku form:
    carbon -> carbon (SSJ3), neon -> neon (SSJ2), helium -> helium (SSJ1), hydrogen/default -> hydrogen (Base)
- Protects against spurious model-downshifts during internal Plan/Execute handoffs
  (when exit_plan_mode appears after the latest USER_INPUT, or lastUserInput starts with "[plan review]").
- Protects active 3.2s transformation animations (>= 4.5s window) so rapid follow-up hooks
  never cut off the transformation mid-flight.
- Picks a non-repeating random KOF-style live background scene per conversationId among:
    budokai (天下第一武道大会), namek (那美克星), cell (沙鲁游戏的擂台), kaioshin (界王神界)
"""

from __future__ import annotations

import json
import os
import random
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

SCENES = ("budokai", "namek", "cell", "kaioshin")
FORMS = ("hydrogen", "helium", "neon", "carbon")
TRANSFORM_PROTECT_SEC = 4.5


def detect_form_from_text(text: str) -> Optional[str]:
    low = (text or "").lower()
    if "carbon" in low:
        return "carbon"
    if "neon" in low:
        return "neon"
    if "helium" in low:
        return "helium"
    if "hydrogen" in low:
        return "hydrogen"
    return None


def inspect_transcript_tail(transcript_path: str) -> Tuple[Optional[str], bool]:
    """
    Inspect the tail of Antigravity's transcript.jsonl (< 10ms).
    Returns:
      (detected_form, is_internal_plan_handoff)
    where is_internal_plan_handoff is True if an exit_plan_mode tool call occurred
    after the most recent USER_INPUT step (meaning the next invocation is an automatic
    execution-model handoff rather than the user switching models in the UI).
    """
    if not transcript_path:
        return None, False
    p = Path(transcript_path)
    if not p.exists():
        return None, False

    try:
        raw = p.read_bytes()[-65536:].decode("utf-8", errors="ignore")
    except OSError:
        return None, False

    lines = raw.splitlines()
    # Drop potentially truncated first line if we sliced mid-file
    if len(lines) > 1 and not lines[0].lstrip().startswith("{"):
        lines = lines[1:]

    last_user_idx = -1
    last_exit_plan_idx = -1
    latest_model_form: Optional[str] = None
    first_model_after_user: Optional[str] = None

    parsed_entries = []
    for idx, line in enumerate(lines):
        line_s = line.strip()
        if not line_s.startswith("{"):
            continue
        try:
            obj = json.loads(line_s)
        except json.JSONDecodeError:
            continue
        parsed_entries.append((idx, obj))

    for idx, obj in parsed_entries:
        step_type = str(obj.get("type") or "")
        if step_type == "USER_INPUT":
            last_user_idx = idx
            first_model_after_user = None
            continue

        # Check for exit_plan_mode tool calls inside PLANNER_RESPONSE or tool_calls
        tcalls = obj.get("tool_calls")
        if isinstance(tcalls, list):
            for tc in tcalls:
                if isinstance(tc, dict):
                    name = str(tc.get("name") or tc.get("function", {}).get("name") or "")
                    if name == "exit_plan_mode":
                        last_exit_plan_idx = idx
        elif "exit_plan_mode" in str(obj.get("content") or "") and step_type in ("GENERIC", "PLANNER_RESPONSE"):
            if "Plan mode is off" in str(obj.get("content") or ""):
                last_exit_plan_idx = idx

        model_val = obj.get("model")
        if isinstance(model_val, str) and model_val:
            found = detect_form_from_text(model_val)
            if found:
                latest_model_form = found
                if last_user_idx != -1 and idx > last_user_idx and first_model_after_user is None:
                    first_model_after_user = found

    # Fallback regex for explicit model-selection notices or JSON model fields
    if latest_model_form is None:
        matches = re.findall(r"(?:Model Selection`? from .*? to |\"model\"\s*:\s*\")([^\n\"<]+)", raw)
        for m in reversed(matches):
            found = detect_form_from_text(m)
            if found:
                latest_model_form = found
                break

    is_internal_handoff = last_exit_plan_idx > last_user_idx and last_exit_plan_idx != -1
    detected = first_model_after_user or latest_model_form
    return detected, is_internal_handoff


def atomic_copy(src: Path, dst: Path) -> None:
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def atomic_copy_svg_with_nonce(src: Path, dst: Path, nonce: str) -> None:
    """Copy an SVG with a unique XML comment before </svg> so data:image/svg+xml resets CSS timelines to t=0."""
    text = src.read_text(encoding="utf-8")
    tag = f"<!-- ts:{nonce} -->"
    if "</svg>" in text:
        text = text.replace("</svg>", f"{tag}</svg>", 1)
    else:
        text = text + tag
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, dst)


def touch_theme_jsons(plugin_root: Path, tag: str) -> None:
    themes_dir = plugin_root / "themes"
    if not themes_dir.exists():
        return
    for jf in themes_dir.glob("*.json"):
        try:
            lines = jf.read_text(encoding="utf-8").splitlines()
            header = f"// state: {tag}"
            if lines and lines[0].startswith("// state: "):
                lines[0] = header
            else:
                lines.insert(0, header)
            tmp = jf.with_suffix(".json.tmp")
            tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            os.replace(tmp, jf)
        except OSError:
            pass


def process_event(payload: Dict[str, Any], plugin_root: Path, data_dir: Path, now_override: Optional[float] = None) -> Dict[str, Any]:
    data_dir.mkdir(parents=True, exist_ok=True)
    state_file = data_dir / "state.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    except (OSError, json.JSONDecodeError):
        state = {}

    now_ts = float(now_override if now_override is not None else time.time())
    conv_id = str(payload.get("conversationId") or "default")
    inv_num = int(payload.get("invocationNum") or 0)
    event_name = str(payload.get("hookEventName") or "")
    last_user_input = str(payload.get("lastUserInput") or "").lstrip()

    # Skip mid-turn tool-loop re-invocations to keep tool loops zero-overhead
    if event_name == "PreInvocation" and inv_num > 0:
        return {"skipped": True, "reason": "mid-turn"}

    # 1. Resolve per-conversation random scene (avoiding immediate repeat across new conversations)
    conv_scenes: Dict[str, str] = state.get("convScenes", {})
    last_scene: Optional[str] = state.get("lastScene")
    if conv_id in conv_scenes and conv_scenes[conv_id] in SCENES:
        scene = conv_scenes[conv_id]
    else:
        pool = [s for s in SCENES if s != last_scene] or list(SCENES)
        scene = random.choice(pool)
        conv_scenes[conv_id] = scene
        if len(conv_scenes) > 120:
            for old_k in list(conv_scenes.keys())[:-80]:
                conv_scenes.pop(old_k, None)

    # 2. Inspect transcript for Plan/Execute internal handoff & fallback model detection
    transcript_form, transcript_internal_handoff = inspect_transcript_tail(
        str(payload.get("transcriptPath") or "")
    )
    is_internal_handoff = (
        event_name == "PreInvocation"
        and (
            last_user_input.startswith("[plan review")
            or transcript_internal_handoff
        )
    )

    prev_form: Optional[str] = state.get("activeForm")
    prev_was_transform = bool(state.get("activeIsTransform", False))
    prev_transform_started = float(state.get("transformStartedAt") or 0.0)
    prev_scene: Optional[str] = state.get("activeScene")

    if is_internal_handoff and prev_form in FORMS:
        # Preserve the user's chosen model form during automatic Plan -> Execute handoff
        new_form = prev_form
    else:
        new_form = (
            detect_form_from_text(str(payload.get("modelName") or ""))
            or transcript_form
            or prev_form
            or "hydrogen"
        )
    if new_form not in FORMS:
        new_form = "hydrogen"

    # Decide steady vs one-shot transformation asset, protecting active transformations for >= 4.5s
    within_transform_protect = (
        prev_was_transform
        and prev_form == new_form
        and (now_ts - prev_transform_started) < TRANSFORM_PROTECT_SEC
    )

    if prev_form and prev_form in FORMS and prev_form != new_form:
        col_kind = f"goku-transform-{prev_form}-to-{new_form}"
        is_transform = True
        should_update_col = True
        transform_started_at = now_ts
    elif within_transform_protect:
        # Keep the currently playing transformation SVG untouched
        col_kind = str(state.get("activeColKind") or f"goku-{new_form}")
        is_transform = True
        should_update_col = False
        transform_started_at = prev_transform_started
    else:
        col_kind = f"goku-{new_form}"
        is_transform = False
        should_update_col = (
            new_form != prev_form
            or prev_was_transform
            or not (plugin_root / "assets" / "active-chat-column-dark.svg").exists()
        )
        transform_started_at = 0.0

    assets_dir = plugin_root / "assets"
    changed = False

    if scene != prev_scene or not (assets_dir / "active-chat-dark.svg").exists():
        for mode in ("dark", "light"):
            src = assets_dir / f"scene-{scene}-{mode}.svg"
            dst = assets_dir / f"active-chat-{mode}.svg"
            if src.exists():
                atomic_copy(src, dst)
        changed = True

    seq = int(state.get("switchSeq") or 0) + 1
    nonce = f"{int(now_ts)}-{seq}"

    if should_update_col:
        for mode in ("dark", "light"):
            src = assets_dir / f"{col_kind}-{mode}.svg"
            if not src.exists():
                src = assets_dir / f"goku-{new_form}-{mode}.svg"
            dst = assets_dir / f"active-chat-column-{mode}.svg"
            if src.exists():
                atomic_copy_svg_with_nonce(src, dst, nonce)
        changed = True

    state["convScenes"] = conv_scenes
    state["lastScene"] = scene
    state["activeScene"] = scene
    state["activeForm"] = new_form
    state["activeColKind"] = col_kind
    state["activeIsTransform"] = is_transform
    state["transformStartedAt"] = transform_started_at
    state["switchSeq"] = seq
    state["updatedAt"] = int(now_ts)

    tmp_state = state_file.with_suffix(".json.tmp")
    tmp_state.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_state, state_file)

    if changed:
        touch_theme_jsons(plugin_root, f"{scene}/{col_kind}/{nonce}")

    return {
        "scene": scene,
        "prevForm": prev_form,
        "newForm": new_form,
        "colAsset": col_kind,
        "isTransform": is_transform,
        "internalHandoff": is_internal_handoff,
        "protectedTransform": within_transform_protect,
        "changed": changed,
    }


def main() -> None:
    raw = sys.stdin.read().strip()
    payload = json.loads(raw) if raw else {}
    plugin_root = Path(os.environ.get("PLUGIN_ROOT", Path(__file__).resolve().parent.parent))
    data_dir = Path(os.environ.get("PLUGIN_DATA", plugin_root / ".state"))
    try:
        process_event(payload, plugin_root, data_dir)
    except Exception:
        pass
    # Strict empty protojson response so Antigravity hook loop never fails or injects noise
    sys.stdout.write("{}\n")


if __name__ == "__main__":
    main()
