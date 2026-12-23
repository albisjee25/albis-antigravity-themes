#!/usr/bin/env python3
"""
Antigravity Lifecycle Hook (SessionStart / PreInvocation / PostInvocation / Stop)
for Dragon Ball Z Theme Plugin.
- Maps active model -> Daima Mini Goku form:
    carbon -> carbon (SSJ3), neon -> neon (SSJ2), helium -> helium (SSJ1), hydrogen/default -> hydrogen (Base)
- Supports Orchestrator & Auto modes:
    * Parses <USER_SETTINGS_CHANGE> inside USER_INPUT (e.g. "Orchestrator (Carbon)", "Orchestrator (Neon)", "Orchestrator", "None").
    * Captures the ground-truth runtime "model" written to transcript.jsonl on PostInvocation(0) and Stop
      so bare "orchestrator" / "auto" selectors trigger Goku transformations reliably.
    * Unlocks dynamic Planner <-> Executor transformations during exit_plan_mode / [plan review]
      whenever Orchestrator mode is active, while still preserving pinned single-model forms
      (e.g. standalone Gemini Carbon) against unintended mid-task downgrades.
- Protects active 3.2s transformation animations (>= 4.5s window) when same target form repeats.
- Enforces Foreground Ownership (focusConvId + focusUserTs from USER_EXPLICIT created_at) so
  background conversations, subagents, or swarm workers never hijack the active scene or Goku form.
- Picks a non-repeating random KOF-style live background scene per conversationId among:
    budokai (天下第一武道大会), namek (那美克星), cell (沙鲁游戏的擂台), kaioshin (界王神界)
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import random
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    import fcntl
except ImportError:  # Windows fallback
    fcntl = None  # type: ignore[assignment]

SCENES = ("budokai", "namek", "cell", "kaioshin")
FORMS = ("hydrogen", "helium", "neon", "carbon")
TRANSFORM_PROTECT_SEC = 4.5

SETTINGS_MODEL_RE = re.compile(r"Model Selection`?\s+from\s+.*?\s+to\s+([^\n.<]+)", re.IGNORECASE)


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


def is_orchestrator_selector(text: str) -> bool:
    low = (text or "").strip().lower()
    if not low:
        return False
    return ("orchestrator" in low) or (low in ("auto", "none"))


def parse_iso_ts(ts_str: Any) -> float:
    if not isinstance(ts_str, str) or not ts_str.strip():
        return 0.0
    s = ts_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return 0.0


def inspect_transcript_tail(
    transcript_path: str,
) -> Tuple[Optional[str], Optional[str], Optional[str], bool, Optional[bool], float]:
    """
    Inspect the tail of Antigravity's transcript.jsonl (< 10ms).
    Returns:
      (
        latest_model_after_phase,     # ground-truth "model" written after latest USER_INPUT / phase handoff
        setting_form_on_last_user,    # form parsed from <USER_SETTINGS_CHANGE> inside latest USER_INPUT
        latest_model_form,            # most recent "model" anywhere in tail (legacy fallback)
        is_internal_handoff,          # True if exit_plan_mode occurred after the latest USER_INPUT
        transcript_orchestrator_flag, # True/False if Model Selection change in tail explicitly set mode, else None
        last_explicit_user_ts,        # UTC epoch of the latest USER_EXPLICIT USER_INPUT (0.0 if none)
      )
    """
    if not transcript_path:
        return None, None, None, False, None, 0.0
    p = Path(transcript_path)
    if not p.exists():
        return None, None, None, False, None, 0.0

    try:
        raw = p.read_bytes()[-131072:].decode("utf-8", errors="ignore")
    except OSError:
        return None, None, None, False, None, 0.0

    lines = raw.splitlines()
    if len(lines) > 1 and not lines[0].lstrip().startswith("{"):
        lines = lines[1:]

    last_user_idx = -1
    last_exit_plan_idx = -1
    last_phase_boundary_idx = -1
    latest_model_form: Optional[str] = None
    latest_model_after_phase: Optional[str] = None
    setting_form_on_last_user: Optional[str] = None
    transcript_orchestrator_flag: Optional[bool] = None
    last_explicit_user_ts = 0.0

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
        content_str = str(obj.get("content") or "")

        if step_type == "USER_INPUT":
            last_user_idx = idx
            last_phase_boundary_idx = idx
            latest_model_after_phase = None
            setting_form_on_last_user = None

            source_val = str(obj.get("source") or "").upper()
            if source_val == "USER_EXPLICIT" and not content_str.lstrip().lower().startswith("[plan review"):
                ts_val = parse_iso_ts(obj.get("created_at"))
                if ts_val > last_explicit_user_ts:
                    last_explicit_user_ts = ts_val

            m = SETTINGS_MODEL_RE.search(content_str)
            if m:
                target_sel = m.group(1).strip()
                setting_form_on_last_user = detect_form_from_text(target_sel)
                if is_orchestrator_selector(target_sel):
                    transcript_orchestrator_flag = True
                elif setting_form_on_last_user is not None:
                    transcript_orchestrator_flag = False
            continue

        # Check for model field on this step BEFORE checking if this same step triggers a handoff
        model_val = obj.get("model")
        if isinstance(model_val, str) and model_val:
            found = detect_form_from_text(model_val)
            if found:
                latest_model_form = found
                if last_phase_boundary_idx != -1 and idx > last_phase_boundary_idx:
                    latest_model_after_phase = found

        # Detect Plan -> Execute / Execute -> Plan handoff boundaries
        triggered_handoff = False
        tcalls = obj.get("tool_calls")
        if isinstance(tcalls, list):
            for tc in tcalls:
                if isinstance(tc, dict):
                    name = str(tc.get("name") or tc.get("function", {}).get("name") or "")
                    if name in ("exit_plan_mode", "enter_plan_mode"):
                        triggered_handoff = True
                        break
        if (not triggered_handoff) and step_type == "SYSTEM":
            stripped = content_str.lstrip()
            if stripped.startswith("Plan mode is off") or stripped.lower().startswith("[plan review"):
                triggered_handoff = True

        if triggered_handoff:
            last_exit_plan_idx = idx
            last_phase_boundary_idx = idx
            latest_model_after_phase = None

    if latest_model_form is None:
        matches = re.findall(r"(?:Model Selection`? from .*? to |\"model\"\s*:\s*\")([^\n\"<]+)", raw)
        for m in reversed(matches):
            found = detect_form_from_text(m)
            if found:
                latest_model_form = found
                break

    is_internal_handoff = last_exit_plan_idx > last_user_idx and last_exit_plan_idx != -1
    return (
        latest_model_after_phase,
        setting_form_on_last_user,
        latest_model_form,
        is_internal_handoff,
        transcript_orchestrator_flag,
        last_explicit_user_ts,
    )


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


def process_event(
    payload: Dict[str, Any],
    plugin_root: Path,
    data_dir: Path,
    now_override: Optional[float] = None,
) -> Dict[str, Any]:
    event_name = str(payload.get("hookEventName") or "")
    inv_num = int(payload.get("invocationNum") or 0)
    # Skip mid-turn tool-loop re-invocations to keep multi-tool loops zero-overhead
    if event_name in ("PreInvocation", "PostInvocation") and inv_num > 0:
        return {"skipped": True, "reason": "mid-turn"}

    data_dir.mkdir(parents=True, exist_ok=True)
    if fcntl is not None:
        lock_path = data_dir / ".lock"
        try:
            with lock_path.open("a+", encoding="utf-8") as lock_fp:
                fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX)
                try:
                    return _process_event_locked(payload, plugin_root, data_dir, now_override)
                finally:
                    fcntl.flock(lock_fp.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
    return _process_event_locked(payload, plugin_root, data_dir, now_override)


def _process_event_locked(
    payload: Dict[str, Any],
    plugin_root: Path,
    data_dir: Path,
    now_override: Optional[float] = None,
) -> Dict[str, Any]:
    state_file = data_dir / "state.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    except (OSError, json.JSONDecodeError):
        state = {}

    now_ts = float(now_override if now_override is not None else time.time())
    conv_id = str(payload.get("conversationId") or "default")
    event_name = str(payload.get("hookEventName") or "")
    last_user_input = str(payload.get("lastUserInput") or "").lstrip()
    raw_model_name = str(payload.get("modelName") or "").strip()

    # 1. Inspect transcript for phase-local runtime model, settings change, Orchestrator state & foreground ownership
    (
        latest_model_after_phase,
        setting_form_on_last_user,
        latest_model_form,
        transcript_internal_handoff,
        transcript_orch_flag,
        last_explicit_user_ts,
    ) = inspect_transcript_tail(str(payload.get("transcriptPath") or ""))

    focus_conv_id: Optional[str] = state.get("focusConvId")
    focus_user_ts: float = float(state.get("focusUserTs") or 0.0)
    if (
        focus_conv_id
        and conv_id != focus_conv_id
        and focus_user_ts > 0.0
        and last_explicit_user_ts <= focus_user_ts
    ):
        return {
            "skipped": True,
            "reason": "background-conversation",
            "convId": conv_id,
            "focusConvId": focus_conv_id,
            "convUserTs": last_explicit_user_ts,
            "focusUserTs": focus_user_ts,
        }

    # 2. Resolve per-conversation random scene (avoiding immediate repeat across new conversations)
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

    is_internal_handoff = (
        event_name in ("PreInvocation", "PostInvocation", "Stop")
        and (
            last_user_input.lower().startswith("[plan review")
            or transcript_internal_handoff
        )
    )

    if transcript_orch_flag is not None:
        is_orch = transcript_orch_flag
    elif raw_model_name:
        if is_orchestrator_selector(raw_model_name):
            is_orch = True
        elif detect_form_from_text(raw_model_name) is not None and not is_internal_handoff:
            is_orch = False
        else:
            is_orch = bool(state.get("isOrchestrator", False))
    else:
        is_orch = bool(state.get("isOrchestrator", False))

    prev_form: Optional[str] = state.get("activeForm")
    prev_was_transform = bool(state.get("activeIsTransform", False))
    prev_transform_started = float(state.get("transformStartedAt") or 0.0)
    prev_scene: Optional[str] = state.get("activeScene")

    payload_form = detect_form_from_text(raw_model_name)

    if is_internal_handoff and (not is_orch) and prev_form in FORMS:
        # User explicitly pinned a standalone model (not Orchestrator): preserve form across internal handoff
        new_form = prev_form
    else:
        # Priority:
        # 1. Ground-truth runtime "model" written to transcript for the current turn/phase
        # 2. Explicit element name in hook payload modelName (e.g. "Orchestrator (Carbon)", "gemini-4-neon-high")
        # 3. Explicit <USER_SETTINGS_CHANGE> inside the latest USER_INPUT
        # 4. Bare "orchestrator" selector on a fresh user turn before first model call -> "carbon"
        # 5. Most recent transcript model / previous form / default "hydrogen"
        bare_orch_hint = (
            "carbon"
            if (raw_model_name.lower() == "orchestrator" and not is_internal_handoff)
            else None
        )
        if (not is_orch) and event_name == "PreInvocation" and not is_internal_handoff:
            new_form = (
                latest_model_after_phase
                or setting_form_on_last_user
                or payload_form
                or latest_model_form
                or prev_form
                or "hydrogen"
            )
        else:
            new_form = (
                latest_model_after_phase
                or payload_form
                or setting_form_on_last_user
                or bare_orch_hint
                or latest_model_form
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
    state["focusConvId"] = conv_id
    state["focusUserTs"] = (
        max(focus_user_ts, last_explicit_user_ts)
        if conv_id == focus_conv_id
        else last_explicit_user_ts
    )
    state["lastScene"] = scene
    state["activeScene"] = scene
    state["activeForm"] = new_form
    state["activeColKind"] = col_kind
    state["activeIsTransform"] = is_transform
    state["transformStartedAt"] = transform_started_at
    state["isOrchestrator"] = is_orch
    state["lastRawModelName"] = raw_model_name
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
        "isOrchestrator": is_orch,
        "internalHandoff": is_internal_handoff,
        "protectedTransform": within_transform_protect,
        "focusConvId": state["focusConvId"],
        "focusUserTs": state["focusUserTs"],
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
