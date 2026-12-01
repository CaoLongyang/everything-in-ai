"""把 extension/ 打成上架 Edge 加载项商店（也能用于 Chrome 应用商店）的 zip（docs/specs/onboarding.md 第 5 节）。

用法：
    .venv\\Scripts\\python scripts\\pack_extension.py [--out build]

- 只打插件运行要的文件：不要测试、package.json、给 AI 助手的说明。
- 商店要求有图标：这里现画 16 / 48 / 128 像素的 PNG（橙色方块加一个白色对话框），
  写进 zip 里的 icons/ 和 manifest.json 的 icons，不改 extension/ 本身
  （extension/ 是 ai-chat-sync 的源头，改了要同步过去）。
- 另外画一张 300×300 的商店图标 `store-logo-300.png`（Edge 商店页要），和 zip 放在一起。
- 打完打印 zip 的路径和里面的文件，上架时在开发者后台上传这个 zip。
"""

from __future__ import annotations

import argparse
import json
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTENSION = ROOT / "extension"
LEAVE_OUT = {"test", "package.json", "CLAUDE.md", "node_modules"}
ORANGE = (0xFF, 0x4F, 0x00)
WHITE = (0xFF, 0xFF, 0xFF)
SIZES = (16, 48, 128)
STORE_LOGO = 300  # Edge 商店页的图标


def _png(size: int) -> bytes:
    """橙色圆角方块，中间一个白色对话框（带个小尾巴）。纯 Python 画，不用图像库。"""
    radius = size * 0.22
    rows = []
    for y in range(size):
        row = bytearray([0])  # 每行开头的过滤类型：不过滤
        for x in range(size):
            cx = min(max(x + 0.5, radius), size - radius)
            cy = min(max(y + 0.5, radius), size - radius)
            inside = (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= radius**2
            bubble = 0.22 * size <= x < 0.78 * size and 0.25 * size <= y < 0.62 * size
            tail = 0.3 * size <= x < 0.45 * size and 0.62 * size <= y < 0.62 * size + (
                0.45 * size - x
            )
            color = WHITE if (bubble or tail) else ORANGE
            row += bytes([*color, 255 if inside else 0])
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8 位 RGBA
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
        + chunk(b"IEND", b"")
    )


def pack(out_dir: Path, source: Path = EXTENSION) -> Path:
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    manifest["icons"] = {str(s): f"icons/icon{s}.png" for s in SIZES}
    manifest.setdefault("action", {})["default_icon"] = manifest["icons"]
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"ai-chat-sync-{manifest['version']}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            if path.is_dir() or relative.parts[0] in LEAVE_OUT or relative.name == "manifest.json":
                continue
            archive.write(path, relative.as_posix())
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for size in SIZES:
            archive.writestr(f"icons/icon{size}.png", _png(size))
    (out_dir / "store-logo-300.png").write_bytes(_png(STORE_LOGO))
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="把插件打成上架用的 zip")
    parser.add_argument("--out", default=str(ROOT / "build"), help="放在哪个文件夹，默认 build/")
    args = parser.parse_args()
    target = pack(Path(args.out))
    print(f"已打包  {target}")
    print(f"商店图标  {target.parent / 'store-logo-300.png'}")
    with zipfile.ZipFile(target) as archive:
        for name in archive.namelist():
            print(f"  {name}")


if __name__ == "__main__":
    main()
