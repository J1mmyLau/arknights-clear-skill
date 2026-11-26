"""Observe or click the game window using Open Computer Use."""

import argparse
import base64
from io import BytesIO
import json
import os
import subprocess

from PIL import Image

from control_lock import ROOT, acquire, publish

APP = "com.hypergryph.arknights"
SCREEN = ROOT / "cache" / "ocu.png"


def call(tool, args):
    binary = os.environ.get("OCU_BIN", "open-computer-use")
    try:
        result = subprocess.run(
            [binary, "call", tool, "--args", json.dumps({"app": APP, **args})],
            capture_output=True, text=True, timeout=30, check=True,
        )
        response = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise SystemExit(f"Open Computer Use: {error}") from error
    if response.get("isError"):
        messages = [item["text"] for item in response.get("content", []) if item["type"] == "text"]
        raise SystemExit("Open Computer Use: " + " ".join(messages))
    return response["content"]


def screenshot(content):
    for item in content:
        if item.get("type") == "image" and item.get("mimeType") == "image/png":
            return base64.b64decode(item["data"], validate=True)
    raise SystemExit("没有游戏窗口截图。检查窗口及屏幕录制权限。")


def refresh():
    data = screenshot(call("get_app_state", {}))
    publish(SCREEN, data)
    print(SCREEN)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("snapshot")
    click = actions.add_parser("click", help="click in pixels of the last OCU screenshot")
    click.add_argument("x", type=int)
    click.add_argument("y", type=int)
    args = parser.parse_args()

    with acquire():
        if args.action == "snapshot":
            refresh()
            return
        if not SCREEN.is_file():
            parser.error("run snapshot before click")
        with Image.open(SCREEN, formats=["PNG"]) as saved:
            width, height = saved.size
        current = screenshot(call("get_app_state", {}))
        with Image.open(BytesIO(current), formats=["PNG"]) as latest:
            if latest.size != (width, height):
                publish(SCREEN, current)
                raise SystemExit("游戏窗口尺寸已改变。请查看刷新后的 ocu.png 并重新取坐标。")
        if not (0 <= args.x < width and 0 <= args.y < height):
            parser.error("click coordinates must be inside the OCU screenshot")
        call("click", {"x": args.x, "y": args.y, "click_method": "app_post"})
        refresh()


if __name__ == "__main__":
    main()
