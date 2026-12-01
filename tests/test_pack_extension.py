"""scripts/pack_extension.py：上架用的 zip 只含运行要的文件、带图标、不改 extension/。"""

from __future__ import annotations

import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_pack_extension(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("pack", ROOT / "scripts" / "pack_extension.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    before = (ROOT / "extension" / "manifest.json").read_bytes()
    target = module.pack(tmp_path)
    with zipfile.ZipFile(target) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
        icon = archive.read("icons/icon128.png")
    assert {"manifest.json", "background.js", "popup.html", "icons/icon16.png"} <= names
    assert not any(n.startswith("test/") or n in ("package.json", "CLAUDE.md") for n in names)
    assert manifest["icons"]["128"] == "icons/icon128.png"
    assert icon.startswith(b"\x89PNG") and icon[16:24] == (128).to_bytes(4, "big") * 2
    assert (ROOT / "extension" / "manifest.json").read_bytes() == before
    logo = (tmp_path / "store-logo-300.png").read_bytes()
    assert logo[16:24] == (300).to_bytes(4, "big") * 2  # Edge 商店页的 300×300 图标
