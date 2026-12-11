"""
_paths.py — MMS 项目路径解析（独立项目兼容）

本体定义与实例数据放在同一棵 ontology 目录下：

    <project>/ontology/schema/      本体定义（TBox，YAML）
    <project>/ontology/instances/   本体实例（ABox，记忆、索引、运行时状态）

旧布局仍可解析，避免已有项目和测试夹具立刻失效：

    <project>/assets/ontology_schema/
    <project>/docs/memory/

环境变量优先：MMS_PROJECT_ROOT、MMS_ONTOLOGY_SCHEMA、MMS_MEMORY_ROOT。
"""
from __future__ import annotations

import os
from pathlib import Path

_HERE = Path(__file__).resolve().parent

_SCHEMA_REL = Path("ontology") / "schema"
_INSTANCES_REL = Path("ontology") / "instances"
_LEGACY_SCHEMA_REL = Path("assets") / "ontology_schema"
_LEGACY_INSTANCES_REL = Path("docs") / "memory"


def _is_valid_project_root(path: Path) -> bool:
    """项目根含本体定义、实例库，或历史文档目录。"""
    return (
        (path / _SCHEMA_REL).is_dir()
        or (path / _INSTANCES_REL / "shared").is_dir()
        or (path / _LEGACY_SCHEMA_REL).is_dir()
        or (path / _LEGACY_INSTANCES_REL / "shared").is_dir()
        or (path / "docs" / "execution_plans").exists()
        or (path / "docs" / "specs").exists()
        or (path / "docs" / "models").exists()
    )


def get_project_root() -> Path:
    """获取 MMS 当前运行时的项目根目录。"""
    env_root = os.environ.get("MMS_PROJECT_ROOT")
    if env_root:
        p = Path(env_root)
        if p.exists():
            return p

    for candidate in (_HERE, _HERE.parent, _HERE.parent.parent, _HERE.parent.parent.parent):
        if _is_valid_project_root(candidate):
            return candidate

    return _HERE.parent.parent.parent


def _prefer(candidates: list[Path], default: Path) -> Path:
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return default


def ontology_schema_dir(project_root: Path | None = None) -> Path:
    """本体定义目录。优先 ontology/schema，其次 assets/ontology_schema。"""
    env = os.environ.get("MMS_ONTOLOGY_SCHEMA")
    if env and project_root is None:
        return Path(env)
    root = Path(project_root) if project_root is not None else get_project_root()
    return _prefer(
        [root / _SCHEMA_REL, root / _LEGACY_SCHEMA_REL],
        root / _SCHEMA_REL,
    )


def memory_root(project_root: Path | None = None) -> Path:
    """本体实例目录。优先 ontology/instances，其次 docs/memory。"""
    env = os.environ.get("MMS_MEMORY_ROOT")
    if env and project_root is None:
        return Path(env)
    root = Path(project_root) if project_root is not None else get_project_root()
    return _prefer(
        [root / _INSTANCES_REL, root / _LEGACY_INSTANCES_REL],
        root / _INSTANCES_REL,
    )


def memory_system_dir(project_root: Path | None = None) -> Path:
    return memory_root(project_root) / "_system"


def memory_shared_dir(project_root: Path | None = None) -> Path:
    return memory_root(project_root) / "shared"


def is_memory_instance_path(path: Path | str) -> bool:
    """路径是否落在本体实例库（含旧 docs/memory 布局）。"""
    text = str(path).replace("\\", "/")
    return "ontology/instances" in text or "docs/memory" in text


# 缓存，避免重复解析
_PROJECT_ROOT: Path = get_project_root()

MEMORY_ROOT = memory_root(_PROJECT_ROOT)
DOCS_MEMORY = MEMORY_ROOT
DOCS_MEMORY_SYSTEM = MEMORY_ROOT / "_system"
DOCS_MEMORY_SHARED = MEMORY_ROOT / "shared"
ONTOLOGY_SCHEMA = ontology_schema_dir(_PROJECT_ROOT)
DOCS_EXECUTION_PLANS = _PROJECT_ROOT / "docs" / "execution_plans"
MMS_ROOT = _HERE.parent.parent  # MMS 代码根目录（src/mms/）
