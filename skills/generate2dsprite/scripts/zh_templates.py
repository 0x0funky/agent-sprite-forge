#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""国风游戏中文提示词模板库：list / show / render / genres（仅标准库）。

读取本脚本上一级 skill 目录中的 references/zh-templates.json（UTF-8，可带 BOM），
把模板里的中文占位符填成可直接粘贴给中文图像/视频模型的提示词。本工具只产出
提示词文本：不联网、不调用任何生成服务、不读写资产目录；唯一的写操作是
render --output 写出的那个新文件。

子命令：
  list    [--genre G] [--use U] [--tag T] [--format table|json]
  show    <id> [--format text|json]
  render  <id> [--set NAME=VALUE ...] [--style ... --palette ... --seed N]
               [--format text|json|markdown] [--output PATH]
  genres  [--format table|json]

筛选与占位符约定：
  --genre 接受题材 id、完整中文名或别名（如 xianxia / 修仙/仙侠 / 修仙 / 仙侠）；
  --use 接受用途 id 或中文名（sheet / 帧表/序列图 / 帧表）。未知的题材或用途会
  报错退出 1；--tag 为精确标签匹配，没有命中时返回空列表（退出码 0）。
  --set 可覆盖模板声明的任意占位符（如 subject、action、background、aspect、
  negative）；--style / --palette / --camera / --lighting / --details / --subject /
  --action / --background / --negative 是常用占位符的快捷参数，同名时快捷参数
  覆盖 --set。占位符值不得包含花括号；除 negative 外不得为空。把 negative 设为
  空字符串会整段去掉提示词末尾的负面约束（{negative?} 可选占位符）。
  --seed 只影响未被覆盖、且带 variants 的占位符（style、palette、camera、
  lighting，部分模板还有 background）；选中的变体下标记录在 JSON 的
  variantIndex 中（0 = 模板默认，k = 第 k 个变体）。不传 --seed 时全部用默认值，
  因此不传 --seed 的渲染结果完全确定。

退出码：用法错误由 argparse 退出 2；其余错误（未知 id、未知占位符、非法 --set、
数据文件缺失或损坏、--output 目标已存在）向 stderr 打印一行 "error: ..." 并退出 1。
输出一律为 UTF-8（会重配当前 stdout/stderr 编码，不受 Windows 控制台代码页影响）；
--help 全为 ASCII，便于在任意编码下安全查看。

示例：
  python zh_templates.py list --genre 修仙 --use sheet
  python zh_templates.py show xianxia-yujian-flight
  python zh_templates.py render xianxia-yujian-flight --seed 7
  python zh_templates.py render wuxia-draw-sword --set "subject=一位独臂刀客" --format markdown
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Mapping, Sequence

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_DATA = SCRIPT_DIR.parent / "references" / "zh-templates.json"

SCHEMA_VERSION = "1.0"
TOKEN_RE = re.compile(r"\{([a-z][a-z0-9_]*)(\?)?\}")
BRACE_RE = re.compile(r"[{}]")
OPTIONAL_EMPTY_ALLOWED = frozenset({"negative"})
REQUIRED_TEXT_FIELDS = (
    "name", "genre", "use", "tier", "direction", "prompt", "negative",
    "negativeEn", "description", "paletteHint", "camera",
)
OVERRIDE_FLAGS = (
    "subject", "action", "style", "palette", "camera",
    "lighting", "details", "background", "negative",
)
DEFAULT_OUTPUT_NOTE = "（已省略）"


class TemplateError(Exception):
    """面向用户的错误：打印为一行 error: ... 并退出 1。"""


# --------------------------------------------------------------------- 数据加载与校验


def load_library(path: str | Path = DEFAULT_DATA) -> dict[str, Any]:
    """读取并做最小结构校验；任何问题都转成 TemplateError。"""
    source = Path(path).expanduser()
    if not source.is_file():
        raise TemplateError(f"template library not found: {source}")
    try:
        raw = source.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise TemplateError(f"cannot read template library {source}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise TemplateError(f"invalid JSON in {source}: {exc}") from exc
    validate_library(data)
    return data


def validate_library(data: Any) -> None:
    """校验 CLI 依赖的最小结构；完整 schema 与内容约束由 tests/test_zh_templates.py 把关。"""
    if not isinstance(data, dict):
        raise TemplateError("template library must be a JSON object")
    if data.get("schemaVersion") != SCHEMA_VERSION:
        raise TemplateError(
            f"unsupported schemaVersion: {data.get('schemaVersion')!r} (expected {SCHEMA_VERSION!r})"
        )
    templates = data.get("templates")
    if not isinstance(templates, list) or not templates:
        raise TemplateError("template library has no templates")
    seen: set[str] = set()
    for index, template in enumerate(templates):
        if not isinstance(template, dict):
            raise TemplateError(f"templates[{index}] must be an object")
        template_id = template.get("id")
        if not isinstance(template_id, str) or not template_id.strip():
            raise TemplateError(f"templates[{index}] has no id")
        if template_id in seen:
            raise TemplateError(f"duplicate template id: {template_id}")
        seen.add(template_id)
        for key in REQUIRED_TEXT_FIELDS:
            if not isinstance(template.get(key), str) or not template[key].strip():
                raise TemplateError(f"template {template_id}: missing or empty field '{key}'")
        placeholders = template.get("placeholders")
        defaults = template.get("defaults")
        variants = template.get("variants")
        if not isinstance(placeholders, list) or not placeholders or not all(isinstance(n, str) for n in placeholders):
            raise TemplateError(f"template {template_id}: placeholders must be a non-empty list of names")
        if not isinstance(defaults, dict):
            raise TemplateError(f"template {template_id}: defaults must be an object")
        if not isinstance(variants, dict):
            raise TemplateError(f"template {template_id}: variants must be an object")
        for name in placeholders:
            if not isinstance(defaults.get(name), str):
                raise TemplateError(f"template {template_id}: no default for placeholder '{name}'")
            if name in variants and (
                not isinstance(variants[name], list) or not all(isinstance(alt, str) for alt in variants[name])
            ):
                raise TemplateError(f"template {template_id}: variants for '{name}' must be a list of strings")
        tokens = {match.group(1) for match in TOKEN_RE.finditer(template["prompt"])}
        undeclared = sorted(tokens - set(placeholders))
        if undeclared:
            raise TemplateError(f"template {template_id}: undeclared placeholder(s): {', '.join(undeclared)}")


def find_template(library: Mapping[str, Any], template_id: str) -> dict[str, Any]:
    """按 id 取模板；未知 id 抛出带近似建议的 TemplateError。"""
    for template in library["templates"]:
        if template["id"] == template_id:
            return template
    ids = [template["id"] for template in library["templates"]]
    close = difflib.get_close_matches(template_id, ids, n=3, cutoff=0.6)
    hint = f"（你是不是要找：{', '.join(close)}？）" if close else ""
    raise TemplateError(f"unknown template id: {template_id}{hint}")


def _resolve_data(args: argparse.Namespace) -> Path:
    chosen = getattr(args, "data", None) or getattr(args, "data_global", None)
    return Path(chosen).expanduser() if chosen else DEFAULT_DATA


# --------------------------------------------------------------------- 筛选


def resolve_option(options: Sequence[Mapping[str, Any]], value: str, kind: str) -> Mapping[str, Any]:
    """把用户输入解析为题材/用途选项：id、中文名、别名或唯一子串。"""
    raw = value.strip()
    lowered = raw.lower()
    exact = [
        option for option in options
        if raw == option["id"] or raw == option["name"] or lowered == option["id"].lower()
        or raw in (option.get("aliases") or [])
    ]
    if exact:
        for option in exact:
            if option["id"] == raw or option["id"].lower() == lowered:
                return option
        for option in exact:
            if option["name"] == raw:
                return option
        return exact[0]
    partial = [
        option for option in options
        if raw and (
            raw in option["name"]
            or any(raw in alias for alias in (option.get("aliases") or []))
        )
    ]
    if len(partial) == 1:
        return partial[0]
    choices = " / ".join(f"{option['id']}（{option['name']}）" for option in options)
    raise TemplateError(f"unknown {kind}: {value}（可选：{choices}）")


def select_templates(
    library: Mapping[str, Any],
    genre: str | None = None,
    use: str | None = None,
    tag: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, str | None]]:
    """按题材/用途/标签过滤（AND），返回模板列表与回显用的规范化筛选条件。"""
    genre_option = resolve_option(library.get("genres", []), genre, "genre") if genre else None
    use_option = resolve_option(library.get("uses", []), use, "use") if use else None
    tag_value = tag.strip() if tag is not None else None
    if tag_value == "":
        tag_value = None
    result: list[dict[str, Any]] = []
    for template in library["templates"]:
        if genre_option is not None and template.get("genreId") != genre_option["id"]:
            continue
        if use_option is not None and template.get("use") != use_option["id"]:
            continue
        if tag_value is not None and tag_value.lower() not in {t.lower() for t in template.get("tags", [])}:
            continue
        result.append(template)
    filters: dict[str, str | None] = {
        "genre": genre_option["name"] if genre_option is not None else None,
        "use": use_option["id"] if use_option is not None else None,
        "tag": tag_value,
    }
    return result, filters


# --------------------------------------------------------------------- 渲染核心


def variant_index(template_id: str, placeholder: str, seed: int, option_count: int) -> int:
    """确定性变体下标：sha256(seed|template|placeholder) 取模；与运行次数/平台无关。"""
    if option_count <= 1:
        return 0
    material = f"{seed}|{template_id}|{placeholder}".encode("utf-8")
    digest = hashlib.sha256(material).digest()
    return int.from_bytes(digest[:8], "big") % option_count


def _fill(text: str, values: Mapping[str, str], template_id: str) -> str:
    def replace(match: re.Match[str]) -> str:
        name, optional = match.group(1), match.group(2)
        if name not in values:
            raise TemplateError(f"template {template_id}: undeclared placeholder '{{{name}}}'")
        value = values[name]
        if optional and value == "":
            return ""
        return value

    filled = TOKEN_RE.sub(replace, text)
    if BRACE_RE.search(filled):
        raise TemplateError(f"template {template_id}: unreplaced or stray brace in rendered prompt")
    return filled


def normalize_overrides(template: Mapping[str, Any], overrides: Mapping[str, str] | None) -> dict[str, str]:
    """校验覆盖值：必须已声明、无花括号、除 negative 外非空；返回去除首尾空白的副本。"""
    declared = list(template["placeholders"])
    clean: dict[str, str] = {}
    for name, value in (overrides or {}).items():
        if name not in declared:
            raise TemplateError(
                f"unknown placeholder '{name}' for template '{template['id']}'（可用：{', '.join(declared)}）"
            )
        if not isinstance(value, str):
            raise TemplateError(f"value for '{name}' must be text")
        text = value.strip()
        if BRACE_RE.search(text):
            raise TemplateError(f"value for '{name}' must not contain '{{' or '}}'")
        if text == "" and name not in OPTIONAL_EMPTY_ALLOWED:
            raise TemplateError(f"value for '{name}' must not be empty")
        clean[name] = text
    return clean


def render_template(
    template: Mapping[str, Any],
    overrides: Mapping[str, str] | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """填充占位符并返回渲染结果（prompt、negative、values、variantIndex 等）。

    - 未覆盖的占位符：不传 seed 用模板默认值；传 seed 则在 [默认] + variants 中确定性选择。
    - 已覆盖的占位符不参与 seed 选择，variantIndex 记为 None。
    - 模板的 negative 是可整段省略的可选占位符：值为空时 {negative?} 被整段移除。
    """
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise TemplateError("seed must be an integer")
    declared = list(template["placeholders"])
    clean_overrides = normalize_overrides(template, overrides)
    defaults: Mapping[str, str] = template["defaults"]
    variants: Mapping[str, list[str]] = template.get("variants") or {}
    values: dict[str, str] = {}
    chosen: dict[str, int | None] = {}
    for name in declared:
        if name in clean_overrides:
            values[name] = clean_overrides[name]
            chosen[name] = None
            continue
        options = [defaults[name]] + [alt for alt in variants.get(name, []) if alt != defaults[name]]
        index = 0 if seed is None else variant_index(template["id"], name, seed, len(options))
        values[name] = options[index]
        chosen[name] = index

    prompt = _fill(template["prompt"], values, template["id"]).rstrip()
    negative = values["negative"]
    size_hints = dict(template.get("sizeHints") or {})
    return {
        "schemaVersion": SCHEMA_VERSION,
        "id": template["id"],
        "name": template["name"],
        "genre": template["genre"],
        "genreId": template.get("genreId"),
        "use": template["use"],
        "tier": template["tier"],
        "direction": template["direction"],
        "seed": seed,
        "prompt": prompt,
        "negative": negative,
        "negativeEn": template["negativeEn"],
        "paletteHint": template["paletteHint"],
        "camera": template["camera"],
        "actionHints": list(template.get("actionHints", [])),
        "sizeHints": size_hints,
        "tags": list(template.get("tags", [])),
        "values": {name: values[name] for name in declared},
        "variantIndex": {name: chosen[name] for name in declared},
    }


# --------------------------------------------------------------------- 文本 / 表格格式化


def _display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in ("W", "F") else 1 for char in text)


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _display_width(text))


def _render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    widths = [
        max(_display_width(str(row[index])) for row in [headers, *rows])
        for index in range(len(headers))
    ]
    lines: list[str] = []
    for row_index, row in enumerate([headers, *rows]):
        cells = [_pad(str(cell), widths[i]) for i, cell in enumerate(row)]
        lines.append("  ".join(cells).rstrip())
        if row_index == 0:
            lines.append("  ".join("-" * widths[i] for i in range(len(headers))).rstrip())
    return lines


def _label_maps(data: Mapping[str, Any]) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    uses = {item["id"]: item["name"] for item in data.get("uses", [])}
    tiers = {item["id"]: item["name"] for item in data.get("tiers", [])}
    directions = {item["id"]: item["name"] for item in data.get("directions", [])}
    return uses, tiers, directions


def _filter_footer(count: int, filters: Mapping[str, str | None]) -> str:
    parts = []
    if filters.get("genre"):
        parts.append(f"题材={filters['genre']}")
    if filters.get("use"):
        parts.append(f"用途={filters['use']}")
    if filters.get("tag"):
        parts.append(f"标签={filters['tag']}")
    suffix = f"（筛选：{'；'.join(parts)}）" if parts else ""
    return f"共 {count} 个模板{suffix}"


def format_list_table(templates: Sequence[Mapping[str, Any]], filters: Mapping[str, str | None]) -> str:
    headers = ("ID", "题材", "用途", "方向", "档位", "名称")
    rows = [
        (t["id"], t["genre"], t["use"], t["direction"], t["tier"], t["name"])
        for t in templates
    ]
    lines = _render_table(headers, rows)
    lines.append("")
    lines.append(_filter_footer(len(templates), filters))
    return "\n".join(lines) + "\n"


def format_list_json(
    library: Mapping[str, Any],
    templates: Sequence[Mapping[str, Any]],
    filters: Mapping[str, str | None],
) -> str:
    fields = ("id", "name", "genre", "genreId", "use", "tier", "direction", "category", "description", "tags")
    payload = {
        "schemaVersion": library.get("schemaVersion", SCHEMA_VERSION),
        "count": len(templates),
        "filters": dict(filters),
        "templates": [{field: template.get(field) for field in fields} for template in templates],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def format_show_text(template: Mapping[str, Any], data: Mapping[str, Any]) -> str:
    uses, tiers, directions = _label_maps(data)
    docs = data.get("placeholderDocs", {})
    size = template.get("sizeHints") or {}
    lines: list[str] = [
        template["name"],
        f"ID：{template['id']}",
        (
            f"题材：{template['genre']}（{template.get('genreId', '')}）"
            f"｜用途：{uses.get(template['use'], '')}（{template['use']}）"
            f"｜方向：{directions.get(template['direction'], '')}（{template['direction']}）"
            f"｜档位：{tiers.get(template['tier'], '')}（{template['tier']}）"
        ),
        f"分类：{template.get('category', '')}",
        f"标签：{'、'.join(template.get('tags', []))}",
        f"描述：{template['description']}",
        "",
    ]
    aspect_line = f"画幅：{size.get('aspect', '')}（建议 {size.get('suggested', '')}）"
    if size.get("grid"):
        rows, cols = (int(part) for part in str(size["grid"]).split("x"))
        aspect_line += f"｜网格：{size['grid']}（{rows} 行 {cols} 列，共 {rows * cols} 格）"
    lines.append(aspect_line)
    if size.get("note"):
        lines.append(f"尺寸说明：{size['note']}")
    lines.append(f"配色提示：{template['paletteHint']}")
    lines.append(f"默认机位：{template['camera']}")
    hints = template.get("actionHints") or []
    lines.append(f"动作 / 阶段（{len(hints)}）：")
    lines.extend(f"  - {hint}" for hint in hints)
    lines.append("")
    lines.append(f"占位符（{len(template['placeholders'])}）：")
    variants = template.get("variants") or {}
    defaults = template["defaults"]
    for name in template["placeholders"]:
        doc = docs.get(name, {})
        tags = [doc.get("name", name)]
        tags.append("推荐覆盖" if doc.get("recommended") else "可选覆盖")
        alt_count = len(variants.get(name, []))
        tags.append(f"变体 {alt_count} 个" if alt_count else "无变体")
        lines.append(f"  {name:12s} {'｜'.join(tags)}")
        lines.append(f"               默认：{defaults[name]}")
    lines.append("")
    lines.append("提示词模板（占位符未渲染）：")
    lines.append(template["prompt"].rstrip())
    lines.append("")
    lines.append(f"负面提示词：{template['negative']}")
    lines.append(f"英文负面词（negativeEn）：{template['negativeEn']}")
    lines.append("")
    lines.append("渲染示例：")
    lines.append(f"  python zh_templates.py render {template['id']} --seed 7")
    lines.append(
        f"  python zh_templates.py render {template['id']} --set \"subject=…\" --set \"action=…\" --format markdown"
    )
    lines.append(f"  python zh_templates.py show {template['id']} --format json")
    return "\n".join(lines) + "\n"


def format_render_text(rendered: Mapping[str, Any]) -> str:
    size = rendered.get("sizeHints") or {}
    lines = [
        rendered["prompt"],
        "",
        "——",
        f"负面提示词：{rendered['negative'] or DEFAULT_OUTPUT_NOTE}",
        f"建议画幅：{size.get('aspect', '')}（建议尺寸 {size.get('suggested', '')}）",
    ]
    return "\n".join(lines) + "\n"


def format_render_markdown(template: Mapping[str, Any], rendered: Mapping[str, Any], data: Mapping[str, Any]) -> str:
    uses, tiers, directions = _label_maps(data)
    size = rendered.get("sizeHints") or {}
    seed_text = str(rendered["seed"]) if rendered.get("seed") is not None else "未指定（使用模板默认变体）"
    size_line = f"- 画幅：{size.get('aspect', '')}（建议尺寸 {size.get('suggested', '')}）"
    if size.get("grid"):
        size_line += f"｜网格：{size['grid']}"
    lines = [
        f"# {rendered['name']}",
        "",
        f"> {template['description']}",
        "",
        f"- 模板：`{rendered['id']}`",
        (
            f"- 题材：{rendered['genre']}｜用途：{rendered['use']}（{uses.get(rendered['use'], '')}）"
            f"｜方向：{rendered['direction']}（{directions.get(rendered['direction'], '')}）"
            f"｜档位：{rendered['tier']}（{tiers.get(rendered['tier'], '')}）"
        ),
        size_line,
        f"- Seed：{seed_text}",
        "",
        "## 提示词",
        "",
        "```text",
        rendered["prompt"],
        "```",
        "",
        "## 负面提示词",
        "",
        "```text",
        rendered["negative"] or DEFAULT_OUTPUT_NOTE,
        "```",
        "",
    ]
    if rendered.get("negativeEn"):
        lines.extend(["## 英文负面词（negativeEn）", "", "```text", rendered["negativeEn"], "```", ""])
    lines.extend(["## 动作 / 阶段", ""])
    lines.extend(f"- {hint}" for hint in rendered.get("actionHints", []))
    lines.extend(["", "## 配色提示", "", rendered["paletteHint"], ""])
    return "\n".join(lines) + "\n"


def format_genres_table(genres: Sequence[Mapping[str, Any]], template_total: int) -> str:
    headers = ("ID", "题材", "模板数", "可用别名", "说明")
    rows = [
        (
            genre["id"],
            genre["name"],
            str(genre["templateCount"]),
            "、".join(genre.get("aliases", [])),
            genre.get("description", ""),
        )
        for genre in genres
    ]
    lines = _render_table(headers, rows)
    lines.append("")
    lines.append(f"共 {len(genres)} 个题材，{template_total} 个模板")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- 子命令


def _write_output(path_text: str, text: str) -> None:
    target = Path(path_text).expanduser()
    if target.exists():
        raise TemplateError(f"output file already exists: {target}")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError as exc:
        raise TemplateError(f"output file already exists: {target}") from exc
    except OSError as exc:
        raise TemplateError(f"cannot write output file {target}: {exc}") from exc


def cmd_list(args: argparse.Namespace) -> str:
    data = load_library(_resolve_data(args))
    templates, filters = select_templates(data, genre=args.genre, use=args.use, tag=args.tag)
    if args.format == "json":
        return format_list_json(data, templates, filters)
    return format_list_table(templates, filters)


def cmd_show(args: argparse.Namespace) -> str:
    data = load_library(_resolve_data(args))
    template = find_template(data, args.template_id)
    if args.format == "json":
        return json.dumps(template, ensure_ascii=False, indent=2) + "\n"
    return format_show_text(template, data)


def cmd_render(args: argparse.Namespace) -> str:
    data = load_library(_resolve_data(args))
    template = find_template(data, args.template_id)
    overrides: dict[str, str] = {}
    for item in args.sets:
        if "=" not in item:
            raise TemplateError(f"invalid --set value (expected NAME=VALUE): {item}")
        name, value = item.split("=", 1)
        name = name.strip()
        if not name:
            raise TemplateError(f"invalid --set value (expected NAME=VALUE): {item}")
        overrides[name] = value
    for name in OVERRIDE_FLAGS:
        value = getattr(args, name, None)
        if value is not None:
            overrides[name] = value
    rendered = render_template(template, overrides=overrides, seed=args.seed)
    if args.format == "json":
        output = json.dumps(rendered, ensure_ascii=False, indent=2) + "\n"
    elif args.format == "markdown":
        output = format_render_markdown(template, rendered, data)
    else:
        output = format_render_text(rendered)
    if args.output:
        _write_output(args.output, output)
    return output


def cmd_genres(args: argparse.Namespace) -> str:
    data = load_library(_resolve_data(args))
    counts: dict[str, int] = {}
    for template in data["templates"]:
        counts[template.get("genreId")] = counts.get(template.get("genreId"), 0) + 1
    genres = [
        {
            "id": genre["id"],
            "name": genre["name"],
            "aliases": list(genre.get("aliases", [])),
            "description": genre.get("description", ""),
            "templateCount": counts.get(genre["id"], 0),
        }
        for genre in data.get("genres", [])
    ]
    if args.format == "json":
        payload = {"schemaVersion": data.get("schemaVersion", SCHEMA_VERSION), "count": len(genres), "genres": genres}
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    return format_genres_table(genres, len(data["templates"]))


# --------------------------------------------------------------------- argparse 与入口


def _add_data_option(parser: argparse.ArgumentParser, *, global_scope: bool) -> None:
    parser.add_argument(
        "--data",
        dest="data_global" if global_scope else "data",
        metavar="PATH",
        default=None,
        help="path to zh-templates.json (default: ../references/zh-templates.json next to this script)",
    )


def build_parser() -> argparse.ArgumentParser:
    """argparse 定义；所有 help/description/epilog 文本保持 ASCII（任意代码页安全）。"""
    parser = argparse.ArgumentParser(
        prog="zh_templates.py",
        description="Chinese game-art prompt templates: list, show, render and browse genres.",
        epilog=(
            "Examples: zh_templates.py list --genre xianxia --use sheet | "
            "zh_templates.py show xianxia-yujian-flight | "
            "zh_templates.py render xianxia-yujian-flight --seed 7 --format markdown"
        ),
    )
    _add_data_option(parser, global_scope=True)
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    list_parser = subparsers.add_parser(
        "list",
        help="list templates (filters combine with AND)",
        description="List templates with id, genre, use, direction, tier and name.",
    )
    list_parser.add_argument("--genre", metavar="G", help="genre id, full name or alias; ids: xianxia, wuxia, guofeng, sanguo, zhiguai, cyber, tianyuan, card")
    list_parser.add_argument("--use", metavar="U", help="use id or name; ids: sheet, still, map, portrait, video")
    list_parser.add_argument("--tag", metavar="T", help="exact tag match (e.g. an id-like tag from --format json)")
    list_parser.add_argument("--format", choices=("table", "json"), default="table", help="output format (default: table)")
    _add_data_option(list_parser, global_scope=False)
    list_parser.set_defaults(func=cmd_list)

    show_parser = subparsers.add_parser(
        "show",
        help="show one template in detail (placeholders not rendered)",
        description="Show a template: metadata, size hints, action hints, placeholder defaults and raw prompt.",
    )
    show_parser.add_argument("template_id", metavar="ID", help="template id, e.g. xianxia-yujian-flight")
    show_parser.add_argument("--format", choices=("text", "json"), default="text", help="output format (default: text)")
    _add_data_option(show_parser, global_scope=False)
    show_parser.set_defaults(func=cmd_show)

    render_parser = subparsers.add_parser(
        "render",
        help="fill placeholders and print the ready-to-paste prompt",
        description=(
            "Render one template. Unspecified placeholders use template defaults; --seed selects "
            "deterministic variants for style, palette, camera, lighting (and background where present) "
            "unless that placeholder is overridden."
        ),
    )
    render_parser.add_argument("template_id", metavar="ID", help="template id, e.g. wuxia-draw-sword")
    render_parser.add_argument("--set", dest="sets", action="append", default=[], metavar="NAME=VALUE", help="override any declared placeholder; repeatable")
    render_parser.add_argument("--subject", metavar="TEXT", help="override {subject}")
    render_parser.add_argument("--action", metavar="TEXT", help="override {action} (frame-by-frame text is not rewritten)")
    render_parser.add_argument("--style", metavar="TEXT", help="override {style}")
    render_parser.add_argument("--palette", metavar="TEXT", help="override {palette} (name colours in words, no hex lists)")
    render_parser.add_argument("--camera", metavar="TEXT", help="override {camera}")
    render_parser.add_argument("--lighting", metavar="TEXT", help="override {lighting}")
    render_parser.add_argument("--details", metavar="TEXT", help="override {details}")
    render_parser.add_argument("--background", metavar="TEXT", help="override {background} (e.g. switch key colour to pure green #00FF00)")
    render_parser.add_argument("--negative", metavar="TEXT", help="override the Chinese negative sentence; an empty string drops the trailing negative clause")
    render_parser.add_argument("--seed", type=int, default=None, metavar="N", help="integer seed for deterministic variant selection")
    render_parser.add_argument("--format", choices=("text", "json", "markdown"), default="text", help="output format (default: text)")
    render_parser.add_argument("--output", metavar="PATH", help="also write the rendered output (UTF-8, no BOM) to a NEW file; refuses to overwrite")
    _add_data_option(render_parser, global_scope=False)
    render_parser.set_defaults(func=cmd_render)

    genres_parser = subparsers.add_parser(
        "genres",
        help="list genres, aliases and template counts",
        description="List genres with aliases and template counts; use --format json for machine-readable output.",
    )
    genres_parser.add_argument("--format", choices=("table", "json"), default="table", help="output format (default: table)")
    _add_data_option(genres_parser, global_scope=False)
    genres_parser.set_defaults(func=cmd_genres)

    return parser


def _force_utf8_stdio() -> None:
    """把 stdout/stderr 重配为 UTF-8，避免 Windows 旧代码页下输出中文失败或乱码。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", newline="\n")
        except (ValueError, OSError, AttributeError):
            pass


def _print_error(message: str) -> None:
    try:
        sys.stderr.write(f"error: {message}\n")
        sys.stderr.flush()
    except (BrokenPipeError, OSError, ValueError):
        pass


def main(argv: Sequence[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        output = args.func(args)
    except TemplateError as exc:
        _print_error(str(exc))
        return 1
    if output:
        try:
            sys.stdout.write(output)
            sys.stdout.flush()
        except BrokenPipeError:
            return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
