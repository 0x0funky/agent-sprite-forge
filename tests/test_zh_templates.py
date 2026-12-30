"""Tests for the Chinese game-prompt template library (improvement #6).

Checks the data file ``skills/generate2dsprite/references/zh-templates.json``, its
stdlib-only CLI ``skills/generate2dsprite/scripts/zh_templates.py`` and the human
guide ``skills/generate2dsprite/references/zh-prompt-templates.md``.

Only the standard library and pytest are used, so these tests run on a bare
interpreter as well as in the bundled ``.asf-venv``. Everything is offline: the
CLI only reads the JSON and prints prompts; rendering never calls a generation
route.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "generate2dsprite"
REFERENCES_DIR = SKILL_DIR / "references"
JSON_PATH = REFERENCES_DIR / "zh-templates.json"
DOC_PATH = REFERENCES_DIR / "zh-prompt-templates.md"
SCRIPT_PATH = SKILL_DIR / "scripts" / "zh_templates.py"

LIBRARY = json.loads(JSON_PATH.read_text(encoding="utf-8"))
TEMPLATES = LIBRARY["templates"]
BY_ID = {template["id"]: template for template in TEMPLATES}
TEMPLATE_IDS = [template["id"] for template in TEMPLATES]

SCHEMA_VERSION = "1.0"
REQUIRED_TOP_KEYS = (
    "schemaVersion", "id", "title", "description", "updated", "placeholderDocs",
    "genres", "uses", "tiers", "directions", "templates",
)
REQUIRED_TEMPLATE_FIELDS = (
    "id", "name", "genre", "genreId", "use", "tier", "direction", "category",
    "description", "prompt", "negative", "negativeEn", "paletteHint", "actionHints",
    "camera", "sizeHints", "tags", "placeholders", "defaults", "variants",
)
REQUIRED_GENRES = (
    "修仙/仙侠", "国风/古风", "武侠/江湖", "三国/历史",
    "志怪/山海", "赛博国潮", "田园/经营", "放置卡牌",
)
REQUIRED_USES = ("sheet", "still", "map", "portrait", "video")
REQUIRED_TIERS = ("draft", "standard", "hero")
REQUIRED_DIRECTIONS = ("hd2d", "pixel", "chibi")
REQUIRED_PLACEHOLDERS = (
    "subject", "action", "style", "palette", "camera", "lighting",
    "details", "background", "aspect", "negative",
)
VARIED_PLACEHOLDERS = ("style", "palette", "camera", "lighting")
REQUIRED_ACTIONS = (
    ("xianxia", "修仙/仙侠", ("御剑飞行", "打坐吐纳", "结印施法", "渡劫", "炼丹", "御符")),
    ("wuxia", "武侠/江湖", ("拔剑", "收剑", "轻功", "出掌", "舞剑", "受伤")),
)
# The flat key colours are the only hex codes allowed inside a rendered prompt;
# colour lists, colour caps and palette hex tables belong in paletteHint instead.
ALLOWED_PROMPT_HEX = frozenset({"#FF00FF", "#00FF00", "#0000FF", "#000000", "#FFFFFF"})
BANNED_PROMPT_PHRASES = (
    "逻辑像素", "Midjourney", "Stable Diffusion", "DALL-E",
    "原神", "王者荣耀", "Genshin", "宫崎骏", "迪士尼",
)

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOKEN_RE = re.compile(r"\{([a-z][a-z0-9_]*)(\?)?\}")
STRAY_BRACE_RE = re.compile(r"[{}]")
HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}")
ASPECT_RE = re.compile(r"^(\d+):(\d+)$")
SIZE_RE = re.compile(r"^(\d+)x(\d+)$")
GRID_RE = re.compile(r"^([1-9])x([1-9])$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCE_RE = re.compile(r"```.*?```", re.S)


# --------------------------------------------------------------------------- helpers


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, path
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run_cli(argv, encoding: str = "utf-8", *, cwd=None, env=None, timeout: float = 300.0):
    """Run ``python <argv...>`` and decode stdout/stderr with ``encoding``.

    Mirrors the suite's helper: the child gets ``PYTHONIOENCODING`` and
    ``PYTHONDONTWRITEBYTECODE`` and raw bytes are decoded with that codec.
    """
    child_env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": encoding}
    if env:
        child_env.update(env)
    codec = encoding.split(":", 1)[0] or "utf-8"
    completed = subprocess.run(
        [sys.executable, *(str(part) for part in argv)],
        capture_output=True, cwd=cwd, env=child_env, timeout=timeout, check=False,
    )
    return subprocess.CompletedProcess(
        completed.args, completed.returncode,
        completed.stdout.decode(codec, errors="replace"),
        completed.stderr.decode(codec, errors="replace"),
    )


def _tokens(text: str) -> list[tuple[str, bool]]:
    return [(match.group(1), bool(match.group(2))) for match in TOKEN_RE.finditer(text)]


def _cells(grid: str) -> int:
    rows, cols = (int(part) for part in grid.split("x"))
    return rows * cols


@pytest.fixture(scope="module")
def mod():
    return _load_module(SCRIPT_PATH, "zh_templates_under_test")


# --------------------------------------------------------------------------- data contract


def test_library_top_level_contract():
    for key in REQUIRED_TOP_KEYS:
        assert key in LIBRARY, f"missing top-level key {key}"
    assert LIBRARY["schemaVersion"] == SCHEMA_VERSION
    assert LIBRARY["id"] == "zh-templates"
    assert isinstance(LIBRARY["title"], str) and LIBRARY["title"].strip()
    assert isinstance(LIBRARY["description"], str) and LIBRARY["description"].strip()
    assert DATE_RE.match(LIBRARY["updated"])
    assert isinstance(TEMPLATES, list) and 20 <= len(TEMPLATES) <= 30

    genres = LIBRARY["genres"]
    assert isinstance(genres, list) and len(genres) >= 8
    assert len({genre["id"] for genre in genres}) == len(genres)
    assert len({genre["name"] for genre in genres}) == len(genres)
    assert set(REQUIRED_GENRES) <= {genre["name"] for genre in genres}
    for genre in genres:
        assert SLUG_RE.match(genre["id"]), genre["id"]
        assert isinstance(genre["name"], str) and genre["name"].strip()
        assert isinstance(genre["description"], str) and genre["description"].strip()
        assert isinstance(genre["aliases"], list) and genre["aliases"]
        assert all(isinstance(alias, str) and alias.strip() for alias in genre["aliases"])
        assert any(part in genre["aliases"] for part in genre["name"].split("/")), genre["id"]

    uses = LIBRARY["uses"]
    assert isinstance(uses, list) and len(uses) >= 3
    assert len({use["id"] for use in uses}) == len(uses)
    assert set(REQUIRED_USES) <= {use["id"] for use in uses}
    for use in uses:
        assert SLUG_RE.match(use["id"]), use["id"]
        assert isinstance(use["name"], str) and use["name"].strip()
        assert isinstance(use["description"], str) and use["description"].strip()

    tiers = LIBRARY["tiers"]
    tier_ids = [tier["id"] for tier in tiers]
    assert len(tier_ids) == len(set(tier_ids))
    assert set(REQUIRED_TIERS) <= set(tier_ids)
    for tier in tiers:
        assert tier["name"].strip() and tier["description"].strip()

    directions = LIBRARY["directions"]
    direction_ids = [direction["id"] for direction in directions]
    assert len(direction_ids) == len(set(direction_ids))
    assert set(REQUIRED_DIRECTIONS) <= set(direction_ids)
    for direction in directions:
        assert direction["name"].strip() and direction["description"].strip()
        styles = direction["styles"]
        assert isinstance(styles, list) and len(styles) >= 2
        assert all(isinstance(style, str) and style.strip() for style in styles)
        assert len(set(styles)) == len(styles)

    docs = LIBRARY["placeholderDocs"]
    assert isinstance(docs, dict)
    assert set(REQUIRED_PLACEHOLDERS) <= set(docs)
    for name, doc in docs.items():
        assert SLUG_RE.match(name), name
        assert isinstance(doc["name"], str) and doc["name"].strip()
        assert isinstance(doc["description"], str) and doc["description"].strip()
        assert isinstance(doc["recommended"], bool)
        assert isinstance(doc["examples"], list) and doc["examples"]
        assert all(isinstance(example, str) and example.strip() for example in doc["examples"])


def test_template_schema_and_enums():
    genre_by_name = {genre["name"]: genre for genre in LIBRARY["genres"]}
    use_ids = {use["id"] for use in LIBRARY["uses"]}
    tier_ids = {tier["id"] for tier in LIBRARY["tiers"]}
    direction_ids = {direction["id"] for direction in LIBRARY["directions"]}
    required_uses = set(REQUIRED_USES)
    required_tiers = set(REQUIRED_TIERS)
    required_directions = set(REQUIRED_DIRECTIONS)
    assert 20 <= len(TEMPLATES) <= 30
    ids = [template["id"] for template in TEMPLATES]
    assert len(ids) == len(set(ids)), "template ids must be unique"
    names = [template["name"] for template in TEMPLATES]
    assert len(names) == len(set(names)), "template names must be unique"
    for template in TEMPLATES:
        tid = template["id"]
        assert SLUG_RE.match(tid), tid
        for field in REQUIRED_TEMPLATE_FIELDS:
            assert field in template, (tid, field)
        assert isinstance(template["name"], str) and template["name"].strip()
        assert template["genre"] in genre_by_name, (tid, template["genre"])
        assert template["genreId"] == genre_by_name[template["genre"]]["id"], tid
        assert template["use"] in use_ids, (tid, template["use"])
        assert template["tier"] in tier_ids, (tid, template["tier"])
        assert template["direction"] in direction_ids, (tid, template["direction"])
        for field in ("category", "description", "prompt", "negative", "negativeEn", "paletteHint", "camera"):
            assert isinstance(template[field], str) and template[field].strip(), (tid, field)
        assert len(template["description"]) >= 10, tid
        assert 280 <= len(template["prompt"]) <= 1600, (tid, len(template["prompt"]))
        assert isinstance(template["actionHints"], list) and template["actionHints"], tid
        assert all(isinstance(hint, str) and hint.strip() for hint in template["actionHints"]), tid
        assert isinstance(template["tags"], list) and template["tags"], tid
        assert all(isinstance(tag, str) and tag.strip() for tag in template["tags"]), tid
        assert len(set(template["tags"])) == len(template["tags"]), tid
        size = template["sizeHints"]
        assert isinstance(size, dict), tid
        aspect_match = ASPECT_RE.match(size["aspect"])
        size_match = SIZE_RE.match(size["suggested"])
        assert aspect_match and size_match, (tid, size)
        aspect_ratio = int(aspect_match.group(1)) / int(aspect_match.group(2))
        pixel_ratio = int(size_match.group(1)) / int(size_match.group(2))
        assert abs(aspect_ratio - pixel_ratio) <= 0.02, (tid, size["aspect"], size["suggested"])
        if "grid" in size:
            assert GRID_RE.match(size["grid"]), (tid, size["grid"])
        if "note" in size:
            assert isinstance(size["note"], str) and size["note"].strip(), tid

    assert required_uses <= {template["use"] for template in TEMPLATES}
    assert required_tiers <= {template["tier"] for template in TEMPLATES}
    assert required_directions <= {template["direction"] for template in TEMPLATES}
    assert set(REQUIRED_GENRES) <= {template["genre"] for template in TEMPLATES}


def test_declared_genres_uses_tiers_and_directions_are_all_used():
    genre_counts = Counter(template["genre"] for template in TEMPLATES)
    assert set(genre_counts) == {genre["name"] for genre in LIBRARY["genres"]}, "every declared genre needs a template"
    for genre in LIBRARY["genres"]:
        assert genre_counts[genre["name"]] >= 1, genre["name"]

    use_counts = Counter(template["use"] for template in TEMPLATES)
    assert set(use_counts) == {use["id"] for use in LIBRARY["uses"]}, "every declared use needs a template"
    for use in LIBRARY["uses"]:
        assert use_counts[use["id"]] >= 1, use["id"]

    tier_counts = Counter(template["tier"] for template in TEMPLATES)
    for tier in REQUIRED_TIERS:
        assert tier_counts[tier] >= 1, tier
    direction_counts = Counter(template["direction"] for template in TEMPLATES)
    for direction in REQUIRED_DIRECTIONS:
        assert direction_counts[direction] >= 1, direction


def test_required_action_sheet_templates():
    for genre_id, genre_name, actions in REQUIRED_ACTIONS:
        sheets = [template for template in TEMPLATES if template["genreId"] == genre_id and template["use"] == "sheet"]
        assert len(sheets) >= 6, f"{genre_name} needs at least 6 action/skill frame-sheet templates"
        for keyword in actions:
            matches = [template for template in sheets if keyword in template["name"]]
            assert len(matches) == 1, (genre_name, keyword, [template["id"] for template in matches])
            template = matches[0]
            tid = template["id"]
            assert keyword in template["defaults"]["action"], (tid, keyword)
            assert "{action}" in template["prompt"], tid
            grid = template["sizeHints"].get("grid")
            assert grid and GRID_RE.match(grid), (tid, "frame sheets need a rows x cols grid")
            rows, cols = (int(part) for part in grid.split("x"))
            assert len(template["actionHints"]) == rows * cols, tid
            for number in range(1, rows * cols + 1):
                assert f"第 {number} 格" in template["prompt"], (tid, f"frame {number}")
            for phrase in (f"{rows} 行 {cols} 列", "安全边距", "不画分隔线", "{background}"):
                assert phrase in template["prompt"], (tid, phrase)
            assert "透明通道" in template["defaults"]["background"], tid
            assert template["defaults"]["background"].startswith("纯洋红 #FF00FF"), tid


def test_placeholder_docs_match_declared_placeholders():
    docs = LIBRARY["placeholderDocs"]
    used: set[str] = set()
    for template in TEMPLATES:
        used.update(template["placeholders"])
    assert used == set(docs), f"placeholderDocs vs declared mismatch: {sorted(used ^ set(docs))}"


# --------------------------------------------------------------------------- placeholders and rendering


def test_placeholders_declared_and_renderable(mod):
    docs = LIBRARY["placeholderDocs"]
    directions = {direction["id"]: direction for direction in LIBRARY["directions"]}
    for template in TEMPLATES:
        tid = template["id"]
        prompt = template["prompt"]
        declared = template["placeholders"]
        assert isinstance(declared, list) and declared, tid
        assert len(declared) == len(set(declared)), tid
        assert all(name in docs for name in declared), (tid, declared)
        tokens = _tokens(prompt)
        token_names = [name for name, _ in tokens]
        assert set(token_names) == set(declared), (tid, sorted(set(token_names) ^ set(declared)))
        assert not STRAY_BRACE_RE.search(TOKEN_RE.sub("", prompt)), f"stray brace in {tid}"
        assert prompt.rstrip().endswith("{negative?}"), tid
        assert declared[-1] == "negative", tid
        optional = {name for name, is_optional in tokens if is_optional}
        assert optional <= {"negative"}, (tid, sorted(optional))
        assert "{aspect}" in prompt, tid

        defaults = template["defaults"]
        variants = template["variants"]
        assert isinstance(defaults, dict) and isinstance(variants, dict), tid
        assert set(defaults) == set(declared), (tid, sorted(set(defaults) ^ set(declared)))
        for name in declared:
            assert isinstance(defaults[name], str) and defaults[name].strip(), (tid, name)
        assert defaults["negative"] == template["negative"], tid
        assert defaults["camera"] == template["camera"], tid
        assert defaults["aspect"].startswith(template["sizeHints"]["aspect"]), tid
        assert defaults["style"] == directions[template["direction"]]["styles"][0], tid
        assert set(VARIED_PLACEHOLDERS) <= set(variants), (tid, sorted(set(VARIED_PLACEHOLDERS) - set(variants)))
        assert set(variants) <= set(declared), (tid, sorted(set(variants) - set(declared)))
        for name, alternatives in variants.items():
            assert isinstance(alternatives, list) and alternatives, (tid, name)
            assert all(isinstance(alt, str) and alt.strip() for alt in alternatives), (tid, name)
            assert len(set(alternatives)) == len(alternatives), (tid, name)
            assert defaults[name] not in alternatives, (tid, name)
            assert len(alternatives) >= 1, (tid, name)
            if name == "style":
                options = [defaults[name], *alternatives]
                assert set(options) <= set(directions[template["direction"]]["styles"]), tid

        # Default render: every placeholder falls back to the template default.
        rendered = mod.render_template(template)
        assert rendered["id"] == tid and rendered["name"] == template["name"], tid
        assert rendered["seed"] is None
        assert not STRAY_BRACE_RE.search(rendered["prompt"]), f"unreplaced placeholder in {tid}"
        assert 600 <= len(rendered["prompt"]) <= 1300, (tid, len(rendered["prompt"]))
        assert rendered["prompt"].endswith(template["negative"]), tid
        assert rendered["negative"] == template["negative"], tid
        assert rendered["negativeEn"] == template["negativeEn"], tid
        for name in declared:
            assert rendered["values"][name] == defaults[name], (tid, name)
            assert rendered["variantIndex"][name] == 0, (tid, name)
            assert defaults[name] in rendered["prompt"], (tid, name)

        # Overriding every declared placeholder must win over defaults and seed variants.
        custom = {name: f"自定义{index}号" for index, name in enumerate(declared, 1)}
        overridden = mod.render_template(template, overrides=custom)
        assert not STRAY_BRACE_RE.search(overridden["prompt"]), tid
        for name, value in custom.items():
            assert overridden["values"][name] == value, (tid, name)
            assert overridden["variantIndex"][name] is None, (tid, name)
            assert value in overridden["prompt"], (tid, name)


def test_negative_placeholder_is_optional(mod):
    for template in TEMPLATES:
        rendered = mod.render_template(template, overrides={"negative": ""})
        assert rendered["negative"] == "", template["id"]
        assert not STRAY_BRACE_RE.search(rendered["prompt"]), template["id"]
        assert template["negative"] not in rendered["prompt"], template["id"]
        assert rendered["prompt"].endswith("。"), template["id"]
        assert rendered["prompt"].endswith("。"), template["id"]
        text = mod.format_render_text(rendered)
        assert "负面提示词：（已省略）" in text, template["id"]
        assert rendered["prompt"] in text, template["id"]
    # Empty values are only allowed for negative.
    template = BY_ID["xianxia-yujian-flight"]
    with pytest.raises(mod.TemplateError):
        mod.render_template(template, overrides={"subject": "  "})
    with pytest.raises(mod.TemplateError):
        mod.render_template(template, overrides={"subject": "含{花括号}"})
    with pytest.raises(mod.TemplateError):
        mod.render_template(template, overrides={"not_a_placeholder": "x"})
    with pytest.raises(mod.TemplateError):
        mod.render_template(template, overrides={"subject": 3})  # type: ignore[dict-item]


def test_seed_variation_and_determinism(mod):
    for template in TEMPLATES:
        tid = template["id"]
        defaults = template["defaults"]
        variants = template["variants"]
        coverage: dict[str, set[int]] = {name: set() for name in variants}
        prompts: set[str] = set()
        for seed in range(40):
            rendered = mod.render_template(template, seed=seed)
            assert not STRAY_BRACE_RE.search(rendered["prompt"]), (tid, seed)
            assert rendered["seed"] == seed, (tid, seed)
            for name in template["placeholders"]:
                index = rendered["variantIndex"][name]
                options = [defaults[name], *variants.get(name, [])]
                assert isinstance(index, int) and 0 <= index < len(options), (tid, seed, name, index)
                assert rendered["values"][name] == options[index], (tid, seed, name)
                if name in coverage:
                    coverage[name].add(index)
            prompts.add(rendered["prompt"])
            if seed == 7:
                assert mod.render_template(template, seed=7) == rendered, (tid, "seed 7 must reproduce")
            if seed % 7 == 0:
                assert mod.render_template(template, seed=seed) == rendered, (tid, seed)
        assert len(prompts) >= 8, (tid, f"only {len(prompts)} distinct prompts over 40 seeds")
        for name, seen in coverage.items():
            assert seen == set(range(1 + len(variants[name]))), (tid, name, sorted(seen))

        # No seed means all defaults, regardless of earlier seeded renders.
        plain = mod.render_template(template)
        assert all(index == 0 for index in plain["variantIndex"].values()), tid
        # Pinning every placeholder removes all seed influence.
        pinned = {name: f"固定{index}" for index, name in enumerate(template["placeholders"])}
        first = mod.render_template(template, overrides=pinned, seed=0)
        for seed in (1, 7, 42, -5):
            later = mod.render_template(template, overrides=pinned, seed=seed)
            assert (later["prompt"], later["values"], later["variantIndex"]) == (
                first["prompt"],
                first["values"],
                first["variantIndex"],
            ), (tid, seed)
            assert all(index is None for index in first["variantIndex"].values()), tid

        # Partial override: pinned varied placeholders stay fixed while the rest may vary.
        partial = {name: f"固定{index}" for index, name in enumerate(template["placeholders"]) if name in ("style", "palette", "subject", "action", "details", "aspect", "negative", "background")}
        a = mod.render_template(template, overrides=partial, seed=3)
        b = mod.render_template(template, overrides=partial, seed=11)
        for name, value in partial.items():
            assert value in a["prompt"] and value in b["prompt"], (tid, name)
            assert a["variantIndex"][name] is None and b["variantIndex"][name] is None, (tid, name)


def test_seed_variation_is_visible_for_every_template(mod):
    # Every template varies style/palette/camera/lighting, so seed 0 vs seed 1 must differ.
    for template in TEMPLATES:
        seed0 = mod.render_template(template, seed=0)
        seed1 = mod.render_template(template, seed=1)
        assert seed0["prompt"] != seed1["prompt"], template["id"]
        assert seed0["variantIndex"] != seed1["variantIndex"], template["id"]


def test_prompt_rules_discipline(mod):
    for template in TEMPLATES:
        tid = template["id"]
        prompt = mod.render_template(template)["prompt"]
        hexes = {match.upper() for match in HEX_RE.findall(prompt)}
        assert hexes <= ALLOWED_PROMPT_HEX, (tid, sorted(hexes - ALLOWED_PROMPT_HEX))
        for phrase in BANNED_PROMPT_PHRASES:
            assert phrase not in prompt, (tid, phrase)
        for phrase in ("色以内", "最多 16 色", "最多 24 色", "色板不超过"):
            assert phrase not in prompt, (tid, phrase)

        for word in ("文字", "水印", "边框", "模糊"):
            assert word in template["negative"], (tid, word)
        assert template["negativeEn"].isascii(), tid
        assert "text" in template["negativeEn"].lower() and "watermark" in template["negativeEn"].lower(), tid

        use = template["use"]
        size = template["sizeHints"]
        if use == "map":
            assert "background" not in template["placeholders"], tid
            assert "铺满" in prompt and "透明区域" in prompt, tid
        else:
            assert "background" in template["placeholders"], tid
            assert template["defaults"]["background"] in prompt, tid
        if use in ("sheet", "still"):
            assert "透明通道" in prompt, tid
        if use == "video":
            assert "纯洋红" in prompt and "无地面" in prompt, tid
        if use == "portrait":
            assert "卡框" in prompt or "卡面" in prompt, tid
        if use == "sheet":
            grid = size["grid"]
            rows, cols = (int(part) for part in grid.split("x"))
            assert f"{rows} 行 {cols} 列" in prompt, tid
            assert "安全边距" in prompt and "不画分隔线" in prompt, tid
            assert len(template["actionHints"]) == rows * cols, tid


# --------------------------------------------------------------------------- CLI: help, list, genres, show


def test_cli_help_is_ascii_on_legacy_code_pages(tmp_path):
    for encoding in ("cp1252", "cp950"):
        result = run_cli(
            [SCRIPT_PATH, "--help"], encoding, cwd=tmp_path,
            env={"PYTHONUTF8": "0", "MPLBACKEND": "Agg"},
        )
        assert result.returncode == 0, f"--help exited {result.returncode} under {encoding}: {result.stderr[-500:]}"
        assert result.stderr == "", result.stderr
        assert result.stdout.strip(), "help printed nothing"
        assert result.stdout.isascii(), f"--help is not ASCII under {encoding}"
        # Explicit byte-level check: under cp1252 a non-ASCII byte decodes as non-ASCII text.
        result.stdout.encode("ascii")


def test_cli_list_table_and_json():
    result = run_cli([SCRIPT_PATH, "list"])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    assert "\r" not in result.stdout
    assert result.stdout.endswith("\n")
    lines = result.stdout.splitlines()
    for header in ("ID", "题材", "用途", "方向", "档位", "名称"):
        assert header in lines[0], header
    assert f"共 {len(TEMPLATES)} 个模板" in lines[-1], lines[-1]
    for template in TEMPLATES:
        row = [line for line in lines[1:] if line.strip() and line.split()[0] == template["id"]]
        assert len(row) == 1, template["id"]
        for value in (template["genre"], template["use"], template["direction"], template["tier"], template["name"]):
            assert value in row[0], (template["id"], value)

    data = json.loads(run_cli([SCRIPT_PATH, "list", "--format", "json"]).stdout)
    assert data["schemaVersion"] == SCHEMA_VERSION
    assert data["count"] == len(TEMPLATES)
    assert data["filters"] == {"genre": None, "use": None, "tag": None}
    assert [item["id"] for item in data["templates"]] == TEMPLATE_IDS
    expected_keys = {"id", "name", "genre", "genreId", "use", "tier", "direction", "category", "description", "tags"}
    for item in data["templates"]:
        assert set(item) == expected_keys
        assert "prompt" not in item, "list JSON should stay lightweight; use show for the full record"


def test_cli_list_filters():
    def list_json(extra: list[str]) -> dict:
        result = run_cli([SCRIPT_PATH, "list", *extra, "--format", "json"])
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    expected_xianxia_sheets = [
        template["id"] for template in TEMPLATES
        if template["genreId"] == "xianxia" and template["use"] == "sheet"
    ]
    assert len(expected_xianxia_sheets) == 6
    for genre_arg in ("修仙/仙侠", "修仙", "仙侠", "xianxia"):
        data = list_json(["--genre", genre_arg, "--use", "sheet"])
        assert [item["id"] for item in data["templates"]] == expected_xianxia_sheets, genre_arg
        assert data["filters"] == {"genre": "修仙/仙侠", "use": "sheet", "tag": None}
        assert data["count"] == len(expected_xianxia_sheets)

    expected_sheets = [template["id"] for template in TEMPLATES if template["use"] == "sheet"]
    for use_arg in ("sheet", "帧表/序列图", "帧表"):
        data = list_json(["--use", use_arg])
        assert data["filters"]["use"] == "sheet", use_arg
        assert [item["id"] for item in data["templates"]] == expected_sheets, use_arg

    data = list_json(["--genre", "赛博", "--use", "静帧"])
    assert data["filters"] == {"genre": "赛博国潮", "use": "still", "tag": None}
    assert [item["id"] for item in data["templates"]] == ["cyber-guochao-hero-still"]

    expected_action = [template["id"] for template in TEMPLATES if "动作" in template["tags"]]
    assert len(expected_action) >= 12
    data = list_json(["--tag", "动作"])
    assert [item["id"] for item in data["templates"]] == expected_action
    assert data["filters"] == {"genre": None, "use": None, "tag": "动作"}

    empty = list_json(["--tag", "不存在的标签"])
    assert empty["count"] == 0 and empty["templates"] == []
    assert empty["filters"]["tag"] == "不存在的标签"
    table = run_cli([SCRIPT_PATH, "list", "--tag", "不存在的标签"])
    assert table.returncode == 0 and "共 0 个模板" in table.stdout

    filtered_table = run_cli([SCRIPT_PATH, "list", "--genre", "赛博", "--use", "sheet"])
    assert filtered_table.returncode == 0
    assert "共 1 个模板（筛选：题材=赛博国潮；用途=sheet）" in filtered_table.stdout

    for extra, needle in ((["--genre", "不存在的题材"], "error: unknown genre: "), (["--use", "不存在的用途"], "error: unknown use: ")):
        result = run_cli([SCRIPT_PATH, "list", *extra])
        assert result.returncode == 1, extra
        assert result.stdout == ""
        assert result.stderr.startswith(needle), result.stderr


def test_cli_genres():
    result = run_cli([SCRIPT_PATH, "genres"])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    assert "\r" not in result.stdout
    for genre in LIBRARY["genres"]:
        assert genre["id"] in result.stdout and genre["name"] in result.stdout, genre["id"]
    assert f"共 {len(LIBRARY['genres'])} 个题材，{len(TEMPLATES)} 个模板" in result.stdout

    data = json.loads(run_cli([SCRIPT_PATH, "genres", "--format", "json"]).stdout)
    assert data["schemaVersion"] == SCHEMA_VERSION
    assert data["count"] == len(LIBRARY["genres"])
    assert [item["id"] for item in data["genres"]] == [genre["id"] for genre in LIBRARY["genres"]]
    for item, genre in zip(data["genres"], LIBRARY["genres"]):
        assert item["name"] == genre["name"]
        assert item["aliases"] == genre["aliases"]
        assert item["templateCount"] == sum(1 for template in TEMPLATES if template["genreId"] == genre["id"])
    assert sum(item["templateCount"] for item in data["genres"]) == len(TEMPLATES)


def test_cli_show_text_and_json():
    template = BY_ID["xianxia-yujian-flight"]
    result = run_cli([SCRIPT_PATH, "show", template["id"]])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    out = result.stdout
    needles = (
        template["name"],
        f"ID：{template['id']}",
        "题材：修仙/仙侠（xianxia）",
        "用途：帧表/序列图（sheet）",
        "方向：HD-2D 手绘（hd2d）",
        "档位：高光/主角资产（hero）",
        f"分类：{template['category']}",
        f"描述：{template['description']}",
        "画幅：3:2（建议 1536x1024）｜网格：2x3（2 行 3 列，共 6 格）",
        f"配色提示：{template['paletteHint']}",
        f"默认机位：{template['camera']}",
        "动作 / 阶段（6）：",
        "提示词模板（占位符未渲染）：",
        template["prompt"].rstrip(),
        f"负面提示词：{template['negative']}",
        f"英文负面词（negativeEn）：{template['negativeEn']}",
        "渲染示例：",
        f"python zh_templates.py render {template['id']} --seed 7",
        f"python zh_templates.py show {template['id']} --format json",
    )
    for needle in needles:
        assert needle in out, needle
    for hint in template["actionHints"]:
        assert f"  - {hint}" in out, hint
    for name in template["placeholders"]:
        assert f"默认：{template['defaults'][name]}" in out, name

    raw = run_cli([SCRIPT_PATH, "show", template["id"], "--format", "json"])
    assert raw.returncode == 0 and raw.stderr == ""
    assert json.loads(raw.stdout) == template
    for sample_id in ("guofeng-street-map", "card-hero-portrait", "card-chibi-idle-video"):
        sample = run_cli([SCRIPT_PATH, "show", sample_id, "--format", "json"])
        assert sample.returncode == 0, sample.stderr
        assert json.loads(sample.stdout) == BY_ID[sample_id]


def test_cli_unknown_ids_and_bad_input():
    for command in ("show", "render"):
        result = run_cli([SCRIPT_PATH, command, "no-such-template"])
        assert result.returncode == 1, command
        assert result.stdout == "", command
        assert result.stderr.startswith("error: unknown template id: no-such-template"), result.stderr

    typo = run_cli([SCRIPT_PATH, "render", "xianxia-yujian-fligh"])
    assert typo.returncode == 1 and typo.stdout == ""
    assert typo.stderr.startswith("error: unknown template id: xianxia-yujian-fligh")
    assert "xianxia-yujian-flight" in typo.stderr, "typo should get a close-match hint"

    base = [SCRIPT_PATH, "render", "xianxia-yujian-flight"]
    error_cases = (
        (["--set", "nope=1"], "unknown placeholder 'nope'"),
        (["--set", "subject"], "invalid --set value"),
        (["--set", "=value"], "invalid --set value"),
        (["--set", "subject="], "must not be empty"),
        (["--style", "  "], "must not be empty"),
        (["--set", "subject=含{action}的值"], "must not contain"),
        (["--background", "x"], None),  # allowed on sheets
    )
    for extra, needle in error_cases:
        result = run_cli([*base, *extra])
        if needle is None:
            assert result.returncode == 0, result.stderr
            continue
        assert result.returncode == 1, (extra, result.returncode, result.stderr)
        assert result.stdout == "", extra
        assert result.stderr.startswith("error: "), result.stderr
        assert needle in result.stderr, (extra, result.stderr)

    map_bg = run_cli([SCRIPT_PATH, "render", "guofeng-street-map", "--background", "纯绿 #00FF00"])
    assert map_bg.returncode == 1 and map_bg.stdout == ""
    assert "unknown placeholder 'background'" in map_bg.stderr

    # argparse usage errors exit 2 with empty stdout.
    for argv in (
        [SCRIPT_PATH, "frobnicate"],
        [SCRIPT_PATH, "render"],
        [SCRIPT_PATH, "render", "xianxia-yujian-flight", "--seed", "abc"],
        [SCRIPT_PATH, "render", "xianxia-yujian-flight", "--format", "xml"],
        [SCRIPT_PATH, "show", "xianxia-yujian-flight", "--format", "markdown"],
        [SCRIPT_PATH, "list", "--format", "yaml"],
    ):
        result = run_cli(argv)
        assert result.returncode == 2, (argv, result.returncode, result.stderr)
        assert result.stdout == "", argv
        assert "usage:" in result.stderr, argv


# --------------------------------------------------------------------------- CLI: render


def test_cli_render_default_text_matches_module(mod):
    for template_id in ("xianxia-yujian-flight", "wuxia-draw-sword", "guofeng-street-map", "card-hero-portrait", "card-chibi-idle-video"):
        template = BY_ID[template_id]
        expected = mod.format_render_text(mod.render_template(template))
        result = run_cli([SCRIPT_PATH, "render", template_id])
        assert result.returncode == 0 and result.stderr == "", (template_id, result.stderr)
        assert result.stdout == expected, template_id
        assert "\r" not in result.stdout
        assert "{" not in result.stdout and "}" not in result.stdout
        size = template["sizeHints"]
        assert f"负面提示词：{template['negative']}" in result.stdout, template_id
        assert f"建议画幅：{size['aspect']}（建议尺寸 {size['suggested']}）" in result.stdout, template_id
        assert mod.render_template(template)["prompt"] in result.stdout, template_id


def test_cli_render_json_and_seed(mod):
    template = BY_ID["xianxia-yujian-flight"]
    default = json.loads(run_cli([SCRIPT_PATH, "render", template["id"], "--format", "json"]).stdout)
    assert default == mod.render_template(template)
    assert default["seed"] is None
    assert all(index == 0 for index in default["variantIndex"].values())

    first = run_cli([SCRIPT_PATH, "render", template["id"], "--seed", "7", "--format", "json"])
    second = run_cli([SCRIPT_PATH, "render", template["id"], "--seed", "7", "--format", "json"])
    assert first.returncode == 0 and second.returncode == 0, first.stderr
    assert first.stdout == second.stdout, "same seed must reproduce byte-identical output"
    seeded = json.loads(first.stdout)
    assert seeded == mod.render_template(template, seed=7)
    assert seeded["seed"] == 7
    assert any(index for index in seeded["variantIndex"].values()), seeded["variantIndex"]
    assert seeded["prompt"] != default["prompt"]
    for name, value in seeded["values"].items():
        assert value in seeded["prompt"], name
    expected_keys = {
        "schemaVersion", "id", "name", "genre", "genreId", "use", "tier", "direction",
        "seed", "prompt", "negative", "negativeEn", "paletteHint", "camera",
        "actionHints", "sizeHints", "tags", "values", "variantIndex",
    }
    assert set(seeded) == expected_keys

    other = json.loads(run_cli([SCRIPT_PATH, "render", template["id"], "--seed", "8", "--format", "json"]).stdout)
    assert other["seed"] == 8
    assert other["prompt"] != seeded["prompt"], "seed 8 should select a different variant mix"

    # The same seed through the text format starts with the same seeded prompt.
    text = run_cli([SCRIPT_PATH, "render", template["id"], "--seed", "7"]).stdout
    assert text.startswith(seeded["prompt"] + "\n"), "text render must use the seeded prompt"


def test_cli_render_overrides(mod):
    template = BY_ID["wuxia-draw-sword"]
    overrides = {
        "subject": "一位独臂刀客",
        "action": "反手拔刀斩",
        "style": "水墨写意厚涂",
        "palette": "墨黑、霜白与一点朱红",
        "camera": "正面平视",
        "lighting": "冷月顶光",
        "details": "粗布短打、断臂缠布",
        "negative": "文字、水印、多余手指",
    }
    argv = [SCRIPT_PATH, "render", template["id"], "--format", "json"]
    for name, value in overrides.items():
        argv += ["--set", f"{name}={value}"]
    result = run_cli(argv)
    assert result.returncode == 0 and result.stderr == "", result.stderr
    data = json.loads(result.stdout)
    for name, value in overrides.items():
        assert data["values"][name] == value, name
        assert value in data["prompt"], name
        assert data["variantIndex"][name] is None, name
    for name in ("background", "aspect"):
        assert data["values"][name] == template["defaults"][name], name
        assert data["variantIndex"][name] == 0, name
    assert data["prompt"].endswith("文字、水印、多余手指")
    assert template["negative"] not in data["prompt"]

    # Shortcut flags override --set; the last --set wins.
    result = run_cli([
        SCRIPT_PATH, "render", template["id"], "--format", "json",
        "--set", "subject=甲", "--set", "subject=乙",
        "--set", "style=B", "--style", "A",
        "--camera", "C",
    ])
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["values"]["subject"] == "乙"
    assert data["values"]["style"] == "A"
    assert data["values"]["camera"] == "C"

    # background is overridable on keyed sprite sheets and changes the key colour.
    bg = run_cli([
        SCRIPT_PATH, "render", "xianxia-yujian-flight", "--format", "json",
        "--background", "纯绿 #00FF00 纯色背景（后期抠像为透明通道）",
    ])
    assert bg.returncode == 0, bg.stderr
    bg_data = json.loads(bg.stdout)
    assert bg_data["values"]["background"] == "纯绿 #00FF00 纯色背景（后期抠像为透明通道）"
    assert "#00FF00" in bg_data["prompt"] and "#FF00FF" not in bg_data["prompt"]

    # --set also accepts structural placeholders such as aspect.
    aspect = run_cli([SCRIPT_PATH, "render", template["id"], "--format", "json", "--set", "aspect=16:9 横版"])
    assert aspect.returncode == 0, aspect.stderr
    aspect_data = json.loads(aspect.stdout)
    assert aspect_data["values"]["aspect"] == "16:9 横版" and "16:9 横版" in aspect_data["prompt"]


def test_cli_render_empty_negative_and_formats(mod):
    template = BY_ID["xianxia-yujian-flight"]
    result = run_cli([SCRIPT_PATH, "render", template["id"], "--negative", ""])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    assert template["negative"] not in result.stdout
    assert "负面提示词：（已省略）" in result.stdout
    assert "画面中不得出现" not in result.stdout
    assert "{" not in result.stdout and "}" not in result.stdout

    template = BY_ID["card-hero-portrait"]
    result = run_cli([SCRIPT_PATH, "render", template["id"], "--format", "markdown", "--seed", "21"])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    md = result.stdout
    rendered = mod.render_template(template, seed=21)
    assert md.startswith(f"# {template['name']}\n"), md[:80]
    assert f"> {template['description']}" in md
    assert f"- 模板：`{template['id']}`" in md
    assert "Seed：21" in md
    for heading in ("## 提示词", "## 负面提示词", "## 英文负面词（negativeEn）", "## 动作 / 阶段", "## 配色提示"):
        assert heading in md, heading
    assert rendered["prompt"] in md and rendered["negative"] in md and rendered["negativeEn"] in md
    assert template["paletteHint"] in md
    for hint in template["actionHints"]:
        assert f"- {hint}" in md, hint
    assert md.count("```text") >= 3

    default_md = run_cli([SCRIPT_PATH, "render", template["id"], "--format", "markdown"]).stdout
    assert "Seed：未指定（使用模板默认变体）" in default_md
    assert default_md.startswith(f"# {template['name']}\n")


def test_cli_render_output_file(tmp_path, mod):
    out = tmp_path / "nested" / "yujian-prompt.txt"
    base = [SCRIPT_PATH, "render", "xianxia-yujian-flight", "--seed", "7"]
    result = run_cli([*base, "--output", str(out)])
    assert result.returncode == 0 and result.stderr == "", result.stderr
    assert out.is_file()
    raw = out.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "--output must be UTF-8 without BOM"
    assert raw.decode("utf-8") == result.stdout
    assert "\r" not in result.stdout

    before = raw
    again = run_cli([*base, "--output", str(out)])
    assert again.returncode == 1 and again.stdout == ""
    assert again.stderr.startswith("error: output file already exists: "), again.stderr
    assert out.read_bytes() == before, "an existing output file must never be overwritten"

    json_out = tmp_path / "render.json"
    jr = run_cli([SCRIPT_PATH, "render", "guofeng-street-map", "--seed", "3", "--format", "json", "--output", str(json_out)])
    assert jr.returncode == 0, jr.stderr
    assert json.loads(json_out.read_text(encoding="utf-8")) == mod.render_template(BY_ID["guofeng-street-map"], seed=3)
    assert json_out.read_text(encoding="utf-8") == jr.stdout

    md_out = tmp_path / "render.md"
    mr = run_cli([SCRIPT_PATH, "render", "card-hero-portrait", "--format", "markdown", "--output", str(md_out)])
    assert mr.returncode == 0, mr.stderr
    assert md_out.read_text(encoding="utf-8") == mr.stdout
    assert md_out.read_text(encoding="utf-8").startswith(f"# {BY_ID['card-hero-portrait']['name']}\n")


# --------------------------------------------------------------------------- CLI: --data and malformed libraries


def test_cli_data_option_and_bad_libraries(tmp_path):
    before = json.loads(run_cli([SCRIPT_PATH, "--data", str(JSON_PATH), "list", "--format", "json"]).stdout)
    assert before["count"] == len(TEMPLATES)
    after = json.loads(run_cli([SCRIPT_PATH, "list", "--data", str(JSON_PATH), "--format", "json"]).stdout)
    assert after["count"] == len(TEMPLATES)
    shown = json.loads(run_cli([SCRIPT_PATH, "show", "xianxia-yujian-flight", "--data", str(JSON_PATH), "--format", "json"]).stdout)
    assert shown == BY_ID["xianxia-yujian-flight"]

    missing = run_cli([SCRIPT_PATH, "--data", str(tmp_path / "missing.json"), "list"])
    assert missing.returncode == 1 and missing.stdout == ""
    assert missing.stderr.startswith("error: template library not found: "), missing.stderr
    assert "missing.json" in missing.stderr

    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    result = run_cli([SCRIPT_PATH, "--data", str(broken), "list"])
    assert result.returncode == 1 and result.stdout == ""
    assert result.stderr.startswith("error: invalid JSON in "), result.stderr

    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"schemaVersion": "1.0", "templates": []}), encoding="utf-8")
    result = run_cli([SCRIPT_PATH, "--data", str(empty), "list"])
    assert result.returncode == 1 and result.stdout == ""
    assert "no templates" in result.stderr, result.stderr

    wrong_version = tmp_path / "old.json"
    wrong_version.write_text(json.dumps({"schemaVersion": "0.9", "templates": [{"id": "x"}]}), encoding="utf-8")
    result = run_cli([SCRIPT_PATH, "--data", str(wrong_version), "list"])
    assert result.returncode == 1 and result.stdout == ""
    assert "unsupported schemaVersion" in result.stderr, result.stderr

    # A copy with a UTF-8 BOM is accepted (tolerates PowerShell 5.1 Out-File -Encoding utf8).
    bom_copy = tmp_path / "bom.json"
    bom_copy.write_bytes(b"\xef\xbb\xbf" + JSON_PATH.read_bytes())
    result = run_cli([SCRIPT_PATH, "--data", str(bom_copy), "list", "--format", "json"])
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["count"] == len(TEMPLATES)


# --------------------------------------------------------------------------- human guide


def test_guide_indexes_every_template_and_links_resolve():
    assert DOC_PATH.is_file(), DOC_PATH
    doc = DOC_PATH.read_text(encoding="utf-8")
    for template in TEMPLATES:
        assert f"`{template['id']}`" in doc, f"guide is missing template id {template['id']}"
        assert template["name"] in doc, f"guide is missing template name {template['name']}"
    for genre in LIBRARY["genres"]:
        assert genre["name"] in doc and genre["id"] in doc, genre["id"]
    for use in REQUIRED_USES:
        assert use in doc, use
    for tier in REQUIRED_TIERS:
        assert tier in doc, tier
    for direction in REQUIRED_DIRECTIONS:
        assert direction in doc, direction
    for name in LIBRARY["placeholderDocs"]:
        assert f"{{{name}}}" in doc or f"{{{name}?}}" in doc, f"guide is missing placeholder {name}"
    for keyword in (
        "render", "list", "show", "genres", "--genre", "--use", "--tag", "--seed",
        "--set", "--format", "--output", "--data", "negativeEn", "paletteHint",
    ):
        assert keyword in doc, f"guide never mentions {keyword}"
    for action in (
        "御剑飞行", "打坐吐纳", "结印施法", "渡劫", "炼丹", "御符",
        "拔剑", "收剑", "轻功", "出掌", "舞剑", "受伤",
    ):
        assert action in doc, action
    # The guide must state the honest boundaries: manual copy, no auto-hookup,
    # Chinese-capable models or translation, known limitations, how to add a template.
    for phrase in ("不自动", "中文", "翻译", "限制", "新增模板"):
        assert phrase in doc, phrase
    assert "```" in doc

    check_links = _load_module(ROOT / "tools" / "check_links.py", "zh_check_links_under_test")
    broken = check_links.check(ROOT, files=[DOC_PATH])
    assert broken == [], f"broken links in {DOC_PATH.name}: {broken}"
