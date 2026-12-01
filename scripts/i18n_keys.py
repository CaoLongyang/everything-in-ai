"""收集界面上要翻译的中文（docs/specs/i18n.md 3.2），测试 tests/test_i18n.py 也用它。

用法：
    .venv\\Scripts\\python scripts\\i18n_keys.py         # 列出 en.json 里缺的、多余的钥匙
    .venv\\Scripts\\python scripts\\i18n_keys.py --stub  # 缺的钥匙打印成 {"中文": ""}，
                                                     # 填好英文后并进 en.json

钥匙从这些地方来：
- Python：`tr("…")`、`mark("…")` 的第一个参数（字面量，隐式拼接的也算）；
- 网页 `src/eia/app/page.html`：脚本里的 `tr("…")`、`trRe("…")`、`trKey("…")`，
  和 HTML 里的文字、placeholder / title 属性（按网页的做法：去掉两头空白、连续空白算一个空格）；
- 推荐新闻源目录 `headlines/catalog.yaml` 里每组的名字和说明（网页上显示，运行时 `tr(组名)`）。
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "eia"
PAGE = SRC / "app" / "page.html"
CATALOG = SRC / "headlines" / "catalog.yaml"
EN = SRC / "i18n" / "en.json"
CJK = re.compile(r"[一-鿿]")
# 中文标点（、，：。（）「」……）也算：英文界面里不该出现
CHINESE = re.compile(r"[一-鿿　-〿＀-￯]")
CALLS = {"tr", "mark"}
JS_CALL = re.compile(r"\b(?:tr|trRe|trKey)\(\s*(\"(?:[^\"\\]|\\.)*\")")
PLACEHOLDER = re.compile(r"\{(\w*)(?:[:!][^{}]*)?\}")


def python_keys(src: Path = SRC) -> dict[str, list[str]]:
    keys: dict[str, list[str]] = {}
    for path in sorted(src.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in CALLS
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                where = f"{path.relative_to(ROOT).as_posix()}:{node.lineno}"
                keys.setdefault(node.args[0].value, []).append(where)
    return keys


def _script(html: str) -> str:
    start = html.index("<script>") + len("<script>")
    return html[start : html.index("</script>", start)]


def script_keys(html: str) -> dict[str, list[str]]:
    keys: dict[str, list[str]] = {}
    offset = html.index("<script>")
    for match in JS_CALL.finditer(_script(html)):
        line = html.count("\n", 0, offset + match.start()) + 1
        keys.setdefault(json.loads(match.group(1)), []).append(f"page.html:{line}")
    return keys


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class _Texts(HTMLParser):
    ATTRS = ("placeholder", "title", "aria-label")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[str, int]] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        for name, value in attrs:
            if name in self.ATTRS and value and CJK.search(value):
                self.found.append((normalize(value), self.getpos()[0]))

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip and CJK.search(data):
            self.found.append((normalize(data), self.getpos()[0]))


def html_keys(html: str) -> dict[str, list[str]]:
    parser = _Texts()
    parser.feed(html)
    keys: dict[str, list[str]] = {}
    for text, line in parser.found:
        keys.setdefault(text, []).append(f"page.html:{line}")
    return keys


def catalog_keys(path: Path = CATALOG) -> dict[str, list[str]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    keys: dict[str, list[str]] = {}
    for group in data.get("groups") or []:
        for field in ("name", "note"):
            value = str(group.get(field) or "")
            if CJK.search(value):
                keys.setdefault(value, []).append(f"catalog.yaml:{group.get('name')}")
    return keys


def all_keys() -> dict[str, list[str]]:
    html = PAGE.read_text(encoding="utf-8")
    merged: dict[str, list[str]] = {}
    for part in (python_keys(), script_keys(html), html_keys(html), catalog_keys()):
        for key, where in part.items():
            merged.setdefault(key, []).extend(where)
    return merged


def placeholders(text: str) -> list[str]:
    return sorted(PLACEHOLDER.findall(text))


def script_leaks(html: str, allowed: set[str]) -> Iterator[str]:
    """网页脚本里没包进 tr() 的中文。

    去掉注释、tr/trRe/trKey 的钥匙和允许的数据字面量以后，还剩中文的行。
    """
    script = re.sub(r"/\*.*?\*/", "", _script(html), flags=re.DOTALL)
    script = JS_CALL.sub("tr()", script)
    for line in script.splitlines():
        line = re.sub(r"(^|[\s;,{}()])//.*$", r"\1", line)
        for literal in allowed:
            line = line.replace(literal, "")
        if CHINESE.search(line):
            yield line.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="界面翻译的钥匙：缺的、多余的")
    parser.add_argument("--stub", action="store_true", help="把缺的钥匙打印成 JSON")
    args = parser.parse_args()
    keys = all_keys()
    en = json.loads(EN.read_text(encoding="utf-8")) if EN.exists() else {}
    missing = {k: "" for k in keys if k not in en}
    extra = [k for k in en if k not in keys]
    if args.stub:
        sys.stdout.write(json.dumps(missing, ensure_ascii=False, indent=1) + "\n")
        return
    for key in missing:
        print(f"缺  {key!r}  ({keys[key][0]})")
    for key in extra:
        print(f"多  {key!r}")
    print(f"共 {len(keys)} 条，缺 {len(missing)} 条，多 {len(extra)} 条")


if __name__ == "__main__":
    main()
