#!/usr/bin/env python3
"""Validate structural invariants for story-outline-architect artifacts.

This script deliberately does not score literary quality. It checks files, fields,
IDs, hierarchy references, and unresolved placeholders so semantic review can focus
on story decisions rather than bookkeeping errors.
"""

from __future__ import annotations

import argparse
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


SCOPE_ORDER = {"dna": 0, "architecture": 1, "arc": 2, "sequence": 3, "chapter": 4}
FIELD_RE = re.compile(
    r"^\s*[-*]\s+(?:\*\*)?([^：:]+?)(?:\*\*)?\s*[：:]\s*(.*?)\s*$"
)
WORLD_ID_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:RULE|INST|FAC|HIST|CON|SEED|WS|REG|CHAR|WLOOP)-\d{3}(?![A-Za-z0-9_-])",
    re.IGNORECASE,
)
WORLD_SOURCE_ID = r"(?:RULE|INST|FAC|HIST|CON|SEED|WS|REG|CHAR|LOOP)-\d{3}"
WORLD_DEFINITION_RES = (
    re.compile(
        rf"^ {{0,3}}#{{1,6}}[ \t]+(?:\*\*|`)?({WORLD_SOURCE_ID})(?![\w-])(?:\*\*|`)?(?:[ \t：:]|$)",
        re.IGNORECASE,
    ),
    re.compile(
        rf"^\s*(?:[-+*]|\d+[.)])[ \t]+(?:\*\*|`)?({WORLD_SOURCE_ID})(?![\w-])(?:\*\*|`)?[ \t]*[：:]",
        re.IGNORECASE,
    ),
    re.compile(
        rf"^\s*\|[ \t]*(?:\*\*|`)?({WORLD_SOURCE_ID})(?:\*\*|`)?[ \t]*\|",
        re.IGNORECASE,
    ),
)
BARE_LOOP_RE = re.compile(r"(?<![A-Za-z0-9_])LOOP-\d{3}(?![A-Za-z0-9_-])", re.IGNORECASE)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CHAPTER_EQUIVALENTS = (
    ("阻碍与冲突", ("阻碍", "冲突")),
    ("决策与代价", ("决策", "代价")),
    ("后果与状态变化", ("后果", "状态变化")),
)
PLACEHOLDER_RE = re.compile(
    r"\[(?:待确认|待补充|待填|待试写确认后填入)[^\]\n]*\]|\b(?:TODO|TBD)\b|\{[^{}\n]{0,80}\}",
    re.IGNORECASE,
)
GENERATION_FIELDS = ("创作初衷", "期待场面", "核心追读问题", "主导驱动力")
EXCLUDED_WORLD_DIRS = {
    "阅读版",
    "研究",
    "模拟",
    "版本",
    "备份",
    "backup",
    "backups",
    "__pycache__",
}
EXCLUDED_WORLD_DEF_FILES = {"15_大纲接口.md"}
BREATHING_KEYWORDS = ("余波", "留白", "日常", "过渡", "缓冲", "休整")


@dataclass
class Issue:
    level: str
    code: str
    path: str
    message: str


def natural_sort_key(text: str) -> list[int | str]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", text)]


def safe_root(raw: str) -> Path:
    root = Path(raw).expanduser().resolve()
    if root.parent == root:
        raise ValueError("Refusing to validate a filesystem root.")
    return root


def read_text(path: Path, issues: list[Issue], root: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        issues.append(
            Issue("error", "read_error", relative(path, root), f"无法读取：{exc}")
        )
    return ""


def relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def normalize_label(label: str) -> str:
    return re.sub(r"[\s*`_]+", "", label).lower()


def canonical_lines(text: str) -> Iterable[tuple[int, str]]:
    """Ignore illustrative fenced code and HTML comments, retaining source line numbers."""
    text = re.sub(
        r"<!--.*?-->",
        lambda m: "".join("\n" if c == "\n" else " " for c in m.group()),
        text,
        flags=re.DOTALL,
    )
    fence_char = ""
    fence_size = 0
    for number, line in enumerate(text.splitlines(), 1):
        fence = FENCE_RE.match(line)
        if fence:
            marker, tail = fence.groups()
            if not fence_char:
                fence_char, fence_size = marker[0], len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_size and not tail.strip():
                fence_char, fence_size = "", 0
            continue
        if not fence_char:
            yield number, line


def fields(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for _, line in canonical_lines(text):
        match = FIELD_RE.match(line)
        if match:
            found[normalize_label(match.group(1))] = match.group(2).strip()
    return found


def add_missing_fields(
    path: Path,
    text: str,
    required: Iterable[str],
    issues: list[Issue],
    root: Path,
    level: str = "error",
) -> dict[str, str]:
    found = fields(text)
    for label in required:
        key = normalize_label(label)
        if key not in found:
            issues.append(
                Issue(
                    level,
                    "missing_field",
                    relative(path, root),
                    f"缺少字段：{label}",
                )
            )
    return found


def is_breathing_chapter(data: dict[str, str]) -> bool:
    for key, val in data.items():
        if key.startswith(("章节节奏", "节奏定位")):
            if any(tok in val for tok in BREATHING_KEYWORDS):
                return True
    return False


def check_chapter_equivalents(
    path: Path,
    data: dict[str, str],
    issues: list[Issue],
    root: Path,
    level: str,
    breathing: bool = False,
) -> None:
    for combined, separate in CHAPTER_EQUIVALENTS:
        if data.get(normalize_label(combined), "").strip():
            continue
        if all(data.get(normalize_label(label), "").strip() for label in separate):
            continue
        if breathing and combined == "决策与代价":
            issues.append(
                Issue(
                    "info",
                    "breathing_chapter_soft_cost",
                    relative(path, root),
                    "余波留白/日常章未强制填写「决策与代价」，已按留白呼吸规则放行。",
                )
            )
            continue
        issues.append(
            Issue(
                level,
                "missing_equivalent_fields",
                relative(path, root),
                f"填写非空的「{combined}」，或分别填写「{'」「'.join(separate)}」。",
            )
        )


def defined_world_ids(path: Path, text: str) -> set[str]:
    """An ID leads a heading (#..######), a colon-delimited list definition, or a table cell."""
    _ = path
    result: set[str] = set()
    for _, line in canonical_lines(text):
        for pattern in WORLD_DEFINITION_RES:
            match = pattern.match(line)
            if match:
                result.add(match.group(1).upper())
                break
    return result


def discover_scene_files(scene_dir: Path) -> list[Path]:
    if not scene_dir.is_dir():
        return []
    matched = set(scene_dir.glob("CH-*_SC-*.md")) | set(scene_dir.glob("CH-*-SC-*.md"))
    return sorted(
        (p for p in matched if p.is_file()),
        key=lambda p: natural_sort_key(p.name),
    )


def outline_files_for_scope(root: Path, scope: str) -> list[Path]:
    outline = root / "大纲"
    files: list[Path] = [outline / "世界观引用.md", outline / "00_故事DNA.md"]
    if SCOPE_ORDER[scope] >= SCOPE_ORDER["architecture"]:
        files.append(outline / "01_故事架构.md")
    for layer, folder, pattern in (
        ("arc", outline / "故事弧", "ARC-*.md"),
        ("sequence", outline / "剧情段", "SEQ-*.md"),
        ("chapter", outline, "细纲_第*.md"),
    ):
        if SCOPE_ORDER[scope] >= SCOPE_ORDER[layer] and folder.is_dir():
            files.extend(
                sorted(
                    (p for p in folder.glob(pattern) if p.is_file()),
                    key=lambda p: natural_sort_key(p.name),
                )
            )
    if SCOPE_ORDER[scope] >= SCOPE_ORDER["chapter"]:
        files.extend(discover_scene_files(outline / "场景"))
    return [path for path in files if path.is_file()]


def check_world_references(
    root: Path,
    scope: str,
    strict: bool,
    world_def_files: list[Path],
    issues: list[Issue],
) -> None:
    known: set[str] = set()
    for path in world_def_files:
        known.update(defined_world_ids(path, read_text(path, issues, root)))
    level = "error" if strict else "warning"
    for path in outline_files_for_scope(root, scope):
        text = read_text(path, issues, root)
        reported: set[tuple[str, str]] = set()
        sections: list[tuple[int, bool]] = []
        for line_number, line in canonical_lines(text):
            heading = re.match(r"^ {0,3}(#{1,6})[ \t]+(.+)$", line)
            if heading:
                depth = len(heading.group(1))
                while sections and sections[-1][0] >= depth:
                    sections.pop()
                title = normalize_label(heading.group(2))
                inherited = sections[-1][1] if sections else False
                sections.append(
                    (
                        depth,
                        inherited
                        or any(
                            token in title
                            for token in ("世界观", "世界规则", "规则漏洞", "套利路径", "worldref")
                        ),
                    )
                )
            field = FIELD_RE.match(line)
            label = normalize_label(field.group(1)) if field else ""
            world_context = (
                path.name == "世界观引用.md"
                or bool(sections and sections[-1][1])
                or any(
                    token in label
                    for token in ("世界观", "世界规则", "规则漏洞", "套利路径", "worldref")
                )
            )
            if world_context:
                for match in BARE_LOOP_RE.finditer(line):
                    object_id = match.group().upper()
                    key = ("bare_world_loop", object_id)
                    if key not in reported:
                        reported.add(key)
                        issues.append(
                            Issue(
                                level,
                                key[0],
                                relative(path, root),
                                f"第 {line_number} 行的世界观漏洞引用 {object_id} 应写为 W{object_id}；裸 LOOP 仅用于故事义务。",
                            )
                        )
            for match in WORLD_ID_RE.finditer(line):
                object_id = match.group().upper()
                source_id = object_id[1:] if object_id.startswith("WLOOP-") else object_id
                key = ("invalid_world_reference", object_id)
                if source_id not in known and key not in reported:
                    reported.add(key)
                    issues.append(
                        Issue(
                            level,
                            key[0],
                            relative(path, root),
                            f"第 {line_number} 行的世界观引用未找到定义：{object_id}（源 ID：{source_id}）。",
                        )
                    )


def file_id(path: Path, data: dict[str, str], prefix: str) -> str | None:
    value = data.get("id", "")
    match = re.search(rf"\b{prefix}-\d{{3}}\b", value, re.IGNORECASE)
    if match:
        return match.group(0).upper()
    match = re.search(rf"\b{prefix}-\d{{3}}\b", path.stem, re.IGNORECASE)
    return match.group(0).upper() if match else None


def field_ref(data: dict[str, str], label: str, prefix: str) -> str | None:
    value = data.get(normalize_label(label), "")
    match = re.search(rf"\b{prefix}-\d{{3}}\b", value, re.IGNORECASE)
    return match.group(0).upper() if match else None


def discover_scope(root: Path) -> str:
    outline = root / "大纲"
    chapters = list(outline.glob("细纲_第*.md")) if outline.exists() else []
    sequences = list((outline / "剧情段").glob("SEQ-*.md")) if (outline / "剧情段").exists() else []
    arcs = list((outline / "故事弧").glob("ARC-*.md")) if (outline / "故事弧").exists() else []
    if chapters:
        return "chapter"
    if sequences:
        return "sequence"
    if arcs:
        return "arc"
    if (outline / "01_故事架构.md").exists():
        return "architecture"
    return "dna"


def detect_mode(root: Path, requested: str) -> str:
    if requested != "auto":
        return requested
    status_path = root / "大纲" / "工作状态.md"
    if status_path.is_file():
        data = fields(status_path.read_text(encoding="utf-8-sig", errors="replace"))
        for key in ("深度", "模式"):
            val = data.get(normalize_label(key), "").strip().lower()
            token = val.split()[0] if val else ""
            if token in {"compact", "standard", "deep"}:
                return token
    return "standard"


def source_files_for_scope(root: Path, scope: str) -> list[Path]:
    files = [root / "大纲" / "工作状态.md", *outline_files_for_scope(root, scope)]
    tracker_names = (
        "大纲状态.md",
        "世界状态变化.md",
        "因果依赖.md",
        "未闭环.md",
        "伏笔.md",
        "信息与反转.md",
        "压力曲线.md",
        "时间线.md",
        "角色状态.md",
        "大纲变更.md",
    )
    files.extend(root / "追踪" / name for name in tracker_names)
    return [path for path in files if path.exists()]


def validate(
    root: Path,
    scope: str,
    strict: bool,
    generation_checks: bool = False,
    mode: str = "standard",
) -> tuple[list[Issue], dict[str, int | str]]:
    issues: list[Issue] = []
    outline = root / "大纲"
    dna_path = outline / "00_故事DNA.md"
    architecture_path = outline / "01_故事架构.md"
    world_reference_path = outline / "世界观引用.md"
    world_dir = root / "设定" / "世界观"
    all_world_files = (
        sorted(
            (
                path
                for path in world_dir.rglob("*.md")
                if not any(
                    part.startswith(".") or part in {"版本", "备份", "backup", "backups", "__pycache__"}
                    for part in path.relative_to(world_dir).parts[:-1]
                )
            ),
            key=lambda p: natural_sort_key(p.relative_to(world_dir).as_posix()),
        )
        if world_dir.exists()
        else []
    )
    world_def_files = [
        path
        for path in all_world_files
        if path.name not in EXCLUDED_WORLD_DEF_FILES
        and not any(
            part in EXCLUDED_WORLD_DIRS for part in path.relative_to(world_dir).parts[:-1]
        )
    ]
    world_input_exists = bool(all_world_files)

    if world_input_exists and not world_reference_path.exists():
        issues.append(
            Issue(
                "error" if strict else "warning",
                "missing_world_reference",
                "大纲/世界观引用.md",
                "检测到本地世界观输入，但尚未固定来源、版本和本书选用项。",
            )
        )

    if world_reference_path.exists():
        world_reference_text = read_text(world_reference_path, issues, root)
        world_reference_data = add_missing_fields(
            world_reference_path,
            world_reference_text,
            (
                "引用状态",
                "接口模式",
                "世界观来源",
                "世界观版本/状态",
                "接口文件",
                "正典基准时间",
                "锁定硬规则",
                "选用结构冲突",
                "选用剧情种子",
                "允许调整项",
                "禁止假设",
                "待确认",
                "最近兼容审计",
            ),
            issues,
            root,
        )
        if world_input_exists:
            interface = world_dir / "15_大纲接口.md"
            if interface.exists():
                interface_data = fields(read_text(interface, issues, root))
                current_tokens = interface_data.get(normalize_label("世界观版本"), "").split()
                current_version = current_tokens[0] if current_tokens else ""
                pinned_value = world_reference_data.get(normalize_label("世界观版本/状态"), "")
                pinned_tokens = (
                    pinned_value.split("/", 1)[0].strip().split() if pinned_value else []
                )
                pinned_version = pinned_tokens[0] if pinned_tokens else ""
                if current_version and pinned_version and current_version != pinned_version:
                    issues.append(
                        Issue(
                            "error" if strict else "warning",
                            "world_version_drift",
                            relative(world_reference_path, root),
                            f"引用版本 {pinned_version} 与当前接口版本 {current_version} 不一致。",
                        )
                    )

    check_world_references(root, scope, strict, world_def_files, issues)

    if not dna_path.exists():
        issues.append(Issue("error", "missing_file", "大纲/00_故事DNA.md", "缺少 L0 Story DNA。"))
    else:
        dna_text = read_text(dna_path, issues, root)
        dna_data = add_missing_fields(
            dna_path,
            dna_text,
            (
                "核心故事",
                "主角欲望",
                "深层需求",
                "核心阻力",
                "核心矛盾",
                "核心问题",
                "类型承诺",
                "核心体验",
                "终局状态",
                "独特机制",
                "持续引擎",
            ),
            issues,
            root,
        )
        if generation_checks:
            for label in GENERATION_FIELDS:
                key = normalize_label(label)
                if key not in dna_data:
                    issues.append(
                        Issue(
                            "warning",
                            "missing_generation_field",
                            relative(dna_path, root),
                            f"可补充体验字段：{label}；旧项目不要求迁移。",
                        )
                    )
                elif not dna_data[key]:
                    issues.append(
                        Issue(
                            "warning",
                            "empty_generation_field",
                            relative(dna_path, root),
                            f"体验字段为空：{label}；内容与效果需人工审查。",
                        )
                    )

    if SCOPE_ORDER[scope] >= SCOPE_ORDER["architecture"]:
        if not architecture_path.exists():
            issues.append(Issue("error", "missing_file", "大纲/01_故事架构.md", "缺少 L1 故事架构。"))
        else:
            architecture_text = read_text(architecture_path, issues, root)
            add_missing_fields(
                architecture_path,
                architecture_text,
                ("开篇状态", "终局状态", "书级主目标", "终局选择", "结构策略"),
                issues,
                root,
            )
            lowered = re.sub(r"\s+", "", architecture_text).lower()
            tracks = (
                ("Plot Track", "情节轨道"),
                ("Character Track", "人物轨道"),
                ("Conflict Track", "冲突轨道"),
                ("Information Track", "信息轨道"),
                ("Theme Track", "主题轨道"),
            )
            for english, chinese in tracks:
                if english.replace(" ", "").lower() not in lowered and chinese not in lowered:
                    issues.append(
                        Issue(
                            "error",
                            "missing_track",
                            relative(architecture_path, root),
                            f"缺少轨道：{english} / {chinese}",
                        )
                    )

    arc_files = (
        sorted(
            (outline / "故事弧").glob("ARC-*.md"),
            key=lambda p: natural_sort_key(p.name),
        )
        if SCOPE_ORDER[scope] >= SCOPE_ORDER["arc"] and (outline / "故事弧").is_dir()
        else []
    )
    sequence_files = (
        sorted(
            (outline / "剧情段").glob("SEQ-*.md"),
            key=lambda p: natural_sort_key(p.name),
        )
        if SCOPE_ORDER[scope] >= SCOPE_ORDER["sequence"] and (outline / "剧情段").is_dir()
        else []
    )
    chapter_files = (
        sorted(
            outline.glob("细纲_第*.md"),
            key=lambda p: natural_sort_key(p.name),
        )
        if SCOPE_ORDER[scope] >= SCOPE_ORDER["chapter"] and outline.is_dir()
        else []
    )
    scene_files = (
        discover_scene_files(outline / "场景")
        if SCOPE_ORDER[scope] >= SCOPE_ORDER["chapter"]
        else []
    )

    is_compact = mode == "compact"
    if SCOPE_ORDER[scope] >= SCOPE_ORDER["arc"] and not arc_files:
        issues.append(Issue("error", "missing_layer", "大纲/故事弧", "目标范围要求至少一个 ARC 文件。"))
    if SCOPE_ORDER[scope] >= SCOPE_ORDER["sequence"] and not is_compact and not sequence_files:
        issues.append(Issue("error", "missing_layer", "大纲/剧情段", "目标范围要求至少一个 SEQ 文件。"))
    if SCOPE_ORDER[scope] >= SCOPE_ORDER["chapter"] and not chapter_files:
        issues.append(Issue("error", "missing_layer", "大纲", "目标范围要求至少一个章纲文件。"))

    seen: dict[str, str] = {}
    arc_ids: set[str] = set()
    sequence_ids: set[str] = set()

    for path in arc_files:
        text = read_text(path, issues, root)
        data = add_missing_fields(
            path,
            text,
            (
                "ID",
                "故事功能",
                "起始状态",
                "目标",
                "主要阻力",
                "升级",
                "关键选择",
                "代价",
                "不可逆后果",
                "结束状态",
                "requires",
                "causes",
            ),
            issues,
            root,
        )
        object_id = file_id(path, data, "ARC")
        if not object_id:
            issues.append(Issue("error", "missing_id", relative(path, root), "无法确定 ARC ID。"))
            continue
        arc_ids.add(object_id)
        if object_id in seen:
            issues.append(
                Issue("error", "duplicate_id", relative(path, root), f"ID {object_id} 已在 {seen[object_id]} 使用。")
            )
        else:
            seen[object_id] = relative(path, root)
        if object_id not in path.stem.upper():
            issues.append(
                Issue("error", "id_filename_mismatch", relative(path, root), f"文件名与 ID {object_id} 不一致。")
            )

    hierarchy_level = "error" if strict else "warning"
    for path in sequence_files:
        text = read_text(path, issues, root)
        data = add_missing_fields(
            path,
            text,
            (
                "ID",
                "所属故事弧",
                "驱动问题",
                "进入状态",
                "局部目标",
                "主要阻碍",
                "关键选择",
                "代价",
                "意外后果",
                "状态变化",
                "requires",
                "causes",
                "下一段推动力",
            ),
            issues,
            root,
        )
        object_id = file_id(path, data, "SEQ")
        if not object_id:
            issues.append(Issue("error", "missing_id", relative(path, root), "无法确定 SEQ ID。"))
            continue
        sequence_ids.add(object_id)
        if object_id in seen:
            issues.append(
                Issue("error", "duplicate_id", relative(path, root), f"ID {object_id} 已在 {seen[object_id]} 使用。")
            )
        else:
            seen[object_id] = relative(path, root)
        if object_id not in path.stem.upper():
            issues.append(
                Issue("error", "id_filename_mismatch", relative(path, root), f"文件名与 ID {object_id} 不一致。")
            )
        parent = field_ref(data, "所属故事弧", "ARC")
        if not parent or parent not in arc_ids:
            issues.append(
                Issue(hierarchy_level, "invalid_parent", relative(path, root), f"所属故事弧无效：{parent or '未填写'}。")
            )

    chapter_numbers: dict[str, str] = {}
    for path in chapter_files:
        text = read_text(path, issues, root)
        raw_data = fields(text)
        breathing = is_breathing_chapter(raw_data)
        required_chapter_fields = [
            "ID",
            "所属故事弧",
            "核心事件",
            "章节功能",
            "POV",
            "进入状态",
            "人物目标",
            "新信息",
            "章尾问题",
        ]
        if not is_compact:
            required_chapter_fields.insert(2, "所属剧情段")
        if not breathing:
            required_chapter_fields.extend(("未闭环", "伏笔回收/新增"))
        else:
            for soft_key in ("未闭环", "伏笔回收/新增"):
                if not raw_data.get(normalize_label(soft_key), "").strip():
                    issues.append(
                        Issue(
                            "info",
                            "breathing_chapter_optional",
                            relative(path, root),
                            f"余波留白/日常章未强制要求「{soft_key}」，已放行。",
                        )
                    )

        data = add_missing_fields(
            path,
            text,
            required_chapter_fields,
            issues,
            root,
            level=hierarchy_level,
        )
        check_chapter_equivalents(path, data, issues, root, hierarchy_level, breathing=breathing)
        add_missing_fields(
            path,
            text,
            ("字数目标", "目标情绪", "章首钩子", "爽点/情绪回报"),
            issues,
            root,
            level="warning",
        )
        object_id = file_id(path, data, "CH")
        if object_id:
            if object_id in seen:
                issues.append(
                    Issue("error", "duplicate_id", relative(path, root), f"ID {object_id} 已在 {seen[object_id]} 使用。")
                )
            else:
                seen[object_id] = relative(path, root)
        else:
            issues.append(Issue(hierarchy_level, "missing_id", relative(path, root), "无法确定 Chapter ID。"))
        arc_parent = field_ref(data, "所属故事弧", "ARC")
        seq_parent = field_ref(data, "所属剧情段", "SEQ")
        if not arc_parent or arc_parent not in arc_ids:
            issues.append(
                Issue(hierarchy_level, "invalid_parent", relative(path, root), f"所属故事弧无效：{arc_parent or '未填写'}。")
            )
        if not is_compact:
            if not seq_parent or seq_parent not in sequence_ids:
                issues.append(
                    Issue(hierarchy_level, "invalid_parent", relative(path, root), f"所属剧情段无效：{seq_parent or '未填写'}。")
                )
        elif seq_parent and sequence_ids and seq_parent not in sequence_ids:
            issues.append(
                Issue(hierarchy_level, "invalid_parent", relative(path, root), f"所属剧情段无效：{seq_parent}。")
            )
        number = re.search(r"第(\d+)章", path.stem)
        if number:
            key = number.group(1).lstrip("0") or "0"
            if key in chapter_numbers:
                issues.append(
                    Issue("error", "duplicate_chapter", relative(path, root), f"章节号与 {chapter_numbers[key]} 重复。")
                )
            else:
                chapter_numbers[key] = relative(path, root)

    if SCOPE_ORDER[scope] >= SCOPE_ORDER["sequence"]:
        trackers = ["大纲状态.md", "因果依赖.md", "未闭环.md"]
        if world_reference_path.exists():
            trackers.append("世界状态变化.md")
        for tracker in trackers:
            path = root / "追踪" / tracker
            if not path.exists():
                issues.append(Issue("warning", "missing_tracker", relative(path, root), "建议补建核心台账。"))

    placeholder_files = source_files_for_scope(root, scope)
    placeholder_count = 0
    for path in placeholder_files:
        text = read_text(path, issues, root)
        found_tokens: list[str] = []
        for _, line in canonical_lines(text):
            found_tokens.extend(m.group(0) for m in PLACEHOLDER_RE.finditer(line))
        if not found_tokens:
            continue
        placeholder_count += len(found_tokens)
        sample = ", ".join(sorted(set(found_tokens))[:3])
        issues.append(
            Issue(
                "error" if strict else "warning",
                "placeholder",
                relative(path, root),
                f"存在 {len(found_tokens)} 个未决占位符：{sample}",
            )
        )

    counts: dict[str, int | str] = {
        "scope": scope,
        "mode": mode,
        "arc_files": len(arc_files),
        "sequence_files": len(sequence_files),
        "chapter_files": len(chapter_files),
        "scene_files": len(scene_files),
        "unique_ids": len(seen),
        "placeholders": placeholder_count,
        "errors": sum(issue.level == "error" for issue in issues),
        "warnings": sum(issue.level == "warning" for issue in issues),
    }
    return issues, counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate outline artifact structure.")
    parser.add_argument("--root", required=True, help="Fiction project root")
    parser.add_argument(
        "--scope",
        choices=("auto", "dna", "architecture", "arc", "sequence", "chapter"),
        default="auto",
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "compact", "standard", "deep"),
        default="auto",
        help="Outline depth mode (auto detects compact/standard/deep from 大纲/工作状态.md)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat hierarchy omissions and placeholders as errors",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON")
    parser.add_argument(
        "--generation-checks",
        action="store_true",
        help="Warn about missing/empty L0 experience fields; does not assess story quality",
    )
    args = parser.parse_args()

    try:
        root = safe_root(args.root)
    except ValueError as exc:
        parser.error(str(exc))

    scope = discover_scope(root) if args.scope == "auto" else args.scope
    mode = detect_mode(root, args.mode)
    issues, counts = validate(root, scope, args.strict, args.generation_checks, mode)

    if args.json:
        print(
            json.dumps(
                {"root": str(root), "counts": counts, "issues": [asdict(i) for i in issues]},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"root={root}")
        print(f"scope={scope} mode={mode} strict={str(args.strict).lower()}")
        for issue in issues:
            print(f"[{issue.level.upper()}] {issue.code} {issue.path}: {issue.message}")
        print(
            "summary "
            + " ".join(f"{key}={value}" for key, value in counts.items() if key != "scope")
        )

    return 1 if counts["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
