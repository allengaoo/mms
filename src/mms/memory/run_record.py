"""一次单元执行的运行记录。

记录放在记忆根的 _system/runs/ 下，使用 JSON，不写入 shared/。
默认检索不读这个目录。过期由本模块按保留天数清理，不进入记忆淘汰。
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List

RETAIN_DAYS = 30


def runs_dir(memory_root: Path) -> Path:
    return Path(memory_root) / "_system" / "runs"


def write_run_record(
    memory_root: Path,
    *,
    ep_id: str,
    unit_id: str,
    injected_memory_ids: List[str],
    touched_files: List[str],
    verification: str,
    summary: str,
    status: str,
) -> Path:
    """写下或覆盖该单元的运行记录，并清掉已结束且过期的记录。"""
    cleanup_expired_runs(memory_root)
    target_dir = runs_dir(memory_root) / ep_id
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{unit_id}.json"
    payload = {
        "ep_id": ep_id,
        "unit_id": unit_id,
        "ended_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "injected_memory_ids": list(injected_memory_ids),
        "touched_files": list(touched_files),
        "verification": verification,
        "summary": summary,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def cleanup_expired_runs(
    memory_root: Path,
    *,
    retain_days: int = RETAIN_DAYS,
    now: datetime | None = None,
) -> List[Path]:
    """删除已结束且超过保留天数的运行记录。未结束的记录保留。"""
    root = runs_dir(memory_root)
    if not root.is_dir():
        return []
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    deleted: List[Path] = []
    for path in root.rglob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if payload.get("status") not in ("done", "failed"):
            continue
        ended = _parse_time(str(payload.get("ended_at") or ""))
        if ended is None:
            continue
        if moment - ended > timedelta(days=retain_days):
            path.unlink()
            deleted.append(path)
    return deleted


def _parse_time(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed
