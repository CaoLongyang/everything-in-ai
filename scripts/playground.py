r"""开发时用：等于 `eia app`（docs/specs/onboarding.md 第 4 节）。

用法：
    .venv\Scripts\python scripts\playground.py [--vault <路径>] [--port 8765] [--no-browser]
"""

import sys

from eia.cli import main

if __name__ == "__main__":
    main(["app", *sys.argv[1:]])
