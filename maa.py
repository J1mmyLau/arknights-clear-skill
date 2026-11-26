import argparse
from collections import deque
from datetime import datetime
from io import BytesIO
import signal
import subprocess
from PIL import Image, ImageChops, ImageStat
from control_lock import acquire, publish
import ctypes as c
import json
import os
from ledger import read_ledger
from pathlib import Path
import struct
import tempfile
import time

APP = Path(os.environ.get('MAA_APP', '/Applications/MAA.app')).expanduser().resolve() / 'Contents'
BASE = Path(__file__).resolve().parent


def focus_game():
    bundle = 'com.hypergryph.arknights'
    query = 'tell application "System Events" to get bundle identifier of first process whose frontmost is true'
    try:
        subprocess.run(['osascript', '-e',
                        f'tell application "System Events" to set frontmost of first application process whose bundle identifier is "{bundle}" to true'],
                       check=True, timeout=5)
        result = subprocess.run(['osascript', '-e', query], capture_output=True, text=True, timeout=3)
        if result.stdout.strip() == bundle:
            return
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        pass

    game = Path.home() / 'Library/Containers/io.playcover.PlayCover/Applications' / (bundle + '.app')
    if game.is_dir():
        frontmost = 'import AppKit; print(NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "")'
        try:
            subprocess.run(['open', '-a', str(game)], check=True, timeout=10)
            result = subprocess.run(['swift', '-e', frontmost], capture_output=True, text=True, timeout=15)
            if result.stdout.strip() == bundle:
                return
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            pass
    raise SystemExit('游戏没有取得前台，触控尚未发送')


def check_job(path, code, difficulty):
    job = json.loads(path.read_text())
    tile_dir = APP / 'Resources/resource/Arknights-Tile-Pos'
    stage = job['stage_name']
    matches = list(tile_dir.glob(f'{stage}-*.json'))
    if not matches or json.loads(matches[0].read_text())['code'] != code:
        raise SystemExit('作业关卡与指定关卡不符')
    if job.get('difficulty') in (1, 2) and job['difficulty'] != {'normal': 1, 'raid': 2}[difficulty]:
        raise SystemExit('作业标注难度不匹配')
    if not job.get('actions'):
        raise SystemExit('作业没有作战动作')
    return job


def validate_run(path, stage, difficulty, reference):
    label = stage + (' 突袭' if difficulty == 'raid' else ' 普通')
    stages = read_ledger()
    if not practice and stages.get(label, {}).get('reward', 0) > 0:
        raise SystemExit(f'{label} 首掉已登记，跳过实战')
    if reference:
        previous_job = reference.parent / 'job.json'
        if previous_job.exists() and json.loads(previous_job.read_text()) != json.loads(path.read_text()):
            raise SystemExit('编队参考图对应另一份作业，请重新核对当前作业')


def fourth_squad(data):
    # Bottom tab highlights the selected squad. The right action tile is red
    # on the raid formation screen and orange on normal formation screens.
    with Image.open(BytesIO(data)) as source:
        img = source.convert('RGB').resize((960, 540))
        def fraction(rect, predicate):
            region = img.crop(rect)
            pixels = list(region.get_flattened_data() if hasattr(region, 'get_flattened_data') else region.getdata())
            return sum(predicate(*rgb) for rgb in pixels) / len(pixels)
        cyan = lambda r, g, b: b > 120 and g > 85 and r < g * .65 and b > r * 1.6
        fourth = fraction((696, 508, 873, 535), cyan) > .55
        other = max(fraction((x, 508, x+95, 535), cyan) for x in (124, 329, 534))
        red = fraction((780, 290, 873, 475), lambda r,g,b: r > 65 and g < r * .27 and b < r * .25)
        orange = fraction((780, 290, 873, 475), lambda r,g,b: r > 65 and r * .27 <= g < r * .60 and b < r * .15)
        return fourth and other < .3, red, orange


def same_formation(data, reference):
    # Compare each card's portrait and skill icon. Cards may be reordered.
    def cards(source):
        img = source.convert('RGB').resize((960, 540))
        return [img.crop((x, y, x + 91, y + 178)).resize((46, 89))
                for y in (62, 279) for x in (82, 198, 314, 430, 546, 662)]
    with Image.open(BytesIO(data)) as current, Image.open(reference) as saved:
        # Support is selected separately and can clear between practice and live runs.
        support = (779, 90, 871, 240)
        def support_card(source):
            return source.convert('RGB').resize((960, 540)).crop(support)
        diff = ImageChops.difference(support_card(current), support_card(saved))
        if sum(ImageStat.Stat(diff).mean) / 3 > 8:
            return False
        expected = cards(saved)
        for card in cards(current):
            distances = [sum(ImageStat.Stat(ImageChops.difference(card, other)).mean) / 3
                         for other in expected]
            if min(distances) > 8:
                return False
            expected.pop(distances.index(min(distances)))
    return True


def sync_dialog(data, template):
    with Image.open(BytesIO(data)) as source:
        message = source.convert('L').resize((960, 540)).crop((361, 238, 600, 262))
    return ImageStat.Stat(ImageChops.difference(message, template)).rms[0] < 9


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--click', type=int, nargs=2)
    actions.add_argument('--click-series', type=int, nargs='+', metavar='N',
                         help='repeat x y wait_ms for a sequence of clicks')
    actions.add_argument('--swipe', type=int, nargs=4)
    actions.add_argument(
        '--deploy', type=int, nargs=6,
        metavar=('CARD_X', 'CARD_Y', 'TILE_X', 'TILE_Y', 'FACE_X', 'FACE_Y'),
        help='drag to the tile, let the direction panel settle, then swipe to face',
    )
    actions.add_argument('--copilot', type=Path, help='run once from visually verified fourth squad')
    parser.add_argument('--formation-reference', type=Path, help='compare squad cards with a verified formation PNG')
    parser.add_argument('--stage', help='expected stage code')
    parser.add_argument('--difficulty', choices=('raid','normal'))
    parser.add_argument('--mode', default='MacBGR')
    parser.add_argument('--port', type=int, default=1717, help='local PlayTools port from the game window title')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.copilot:
        if not args.stage or not args.difficulty:
            parser.error('specify --stage and --difficulty')
        check_job(args.copilot, args.stage, args.difficulty)
        validate_run(args.copilot, args.stage, args.difficulty, args.formation_reference)
    # Keep this file descriptor open until MaaCore has stopped and disconnected.
    owner = acquire()
    if args.click or args.click_series or args.swipe or args.deploy or args.copilot:
        focus_game()
    if args.click_series:
        values = args.click_series
        if len(values) % 3 or any(
            not (0 <= x < 1280 and 0 <= y < 720 and 0 <= delay <= 10000)
            for x, y, delay in zip(values[::3], values[1::3], values[2::3])
        ):
            parser.error('Click sequences require x y wait_ms triples in game bounds')
    core = c.CDLL(str(APP / 'Frameworks/libMaaCore.dylib'))

    def api(name, result, *params):
        function = getattr(core, name)
        function.restype = result
        function.argtypes = params
        return function

    boolean, handle, string = c.c_uint8, c.c_void_p, c.c_char_p
    integer, size = c.c_int32, c.c_uint64
    version = api('AsstGetVersion', string)
    set_dir = api('AsstSetUserDir', boolean, string)
    load_resource = api('AsstLoadResource', boolean, string)
    callback_type = c.CFUNCTYPE(None, c.c_int32, c.c_char_p, c.c_void_p)
    create = api('AsstCreateEx', handle, callback_type, c.c_void_p)
    destroy = api('AsstDestroy', None, handle)
    option = api('AsstSetInstanceOption', boolean, handle, integer, string)
    connect = api('AsstConnect', boolean, handle, string, string, string)
    capture = api('AsstAsyncScreencap', integer, handle, boolean)
    click = api('AsstAsyncClick', integer, handle, integer, integer, boolean)
    append = api('AsstAppendTask', integer, handle, string, string)
    start = api('AsstStart', boolean, handle)
    stop = api('AsstStop', boolean, handle)
    running = api('AsstRunning', boolean, handle)
    image = api('AsstGetImage', size, handle, c.c_void_p, size)

    print('MaaCore', version().decode(), flush=True)
    if not set_dir(bytes(BASE)) or not load_resource(bytes(APP / 'Resources')):
        raise SystemExit('Could not load MAA resources')
    if args.copilot:
        with tempfile.TemporaryDirectory(prefix='maa-deploy-') as directory:
            tasks = Path(directory) / 'resource' / 'tasks'
            tasks.mkdir(parents=True)
            installed = json.loads((APP / 'Resources/resource/tasks/tasks.json').read_text())
            touch_tasks = {name: installed[name] for name in ('BattleSwipeOper', 'BattleUseOper')}
            # PlayCover needs slower drags for the destination and facing to register.
            touch_tasks['BattleSwipeOper'].update(postDelay=760, specialParams=[205, 100, 10, 10, 760])
            touch_tasks['BattleUseOper'].update(preDelay=500, postDelay=650)
            (tasks / 'tasks.json').write_text(json.dumps(touch_tasks))
            if not load_resource(directory.encode()):
                raise SystemExit('未能加载 PlayCover 慢拖部署参数')
    chain_errors = []

    @callback_type
    def on_event(message, details, _):
        if message == 10000:  # AsstMsg::TaskChainError
            chain_errors.append((details or b'').decode(errors='replace'))

    assistant = create(on_event, None)
    if not assistant:
        raise SystemExit('Could not initialize MaaCore')
    try:
        if not option(assistant, 2, b'MacPlayTools'):
            raise SystemExit('Could not select MacPlayTools')
        if not connect(assistant, b'', f'127.0.0.1:{args.port}'.encode(), args.mode.encode()):
            raise SystemExit('Could not connect to PlayTools')
        if args.click or args.click_series:
            values = args.click_series or [*args.click, 1000]
            for x, y, delay in zip(values[::3], values[1::3], values[2::3]):
                if not click(assistant, x, y, 1):
                    raise SystemExit('Click request failed')
                time.sleep(delay / 1000)
        if args.swipe or args.deploy:
            coords = args.swipe or args.deploy
            points = list(zip(coords[::2], coords[1::2]))
            if any(not (0 <= x < 1280 and 0 <= y < 720) for x, y in points):
                parser.error('Swipe coordinates must be within the 1280×720 game view')
            with tempfile.TemporaryDirectory(prefix='maa-swipe-') as directory:
                tasks = Path(directory) / 'resource' / 'tasks'
                tasks.mkdir(parents=True)
                task_list = {}
                for i, ((x1, y1), (x2, y2)) in enumerate(zip(points, points[1:])):
                    task = {
                        'algorithm': 'JustReturn',
                        'action': 'Swipe',
                        'specificRect': [x1, y1, 1, 1],
                        'rectMove': [x2, y2, 1, 1],
                        'specialParams': [760, 0, 10, 10],
                    }
                    if i + 2 < len(points):
                        task['postDelay'] = 650
                        task['next'] = [f'LocalSwipe{i + 1}']
                    task_list[f'LocalSwipe{i}'] = task
                (tasks / 'tasks.json').write_text(json.dumps(task_list))
                if not load_resource(directory.encode()):
                    raise SystemExit('Could not load the MAA swipe task')
                params = json.dumps({'task_names': ['LocalSwipe0']}).encode()
                if not append(assistant, b'Custom', params) or not start(assistant):
                    raise SystemExit('Could not start the MAA swipe task')
                deadline = time.monotonic() + 6
                while running(assistant) and time.monotonic() < deadline:
                    time.sleep(.05)
                if running(assistant):
                    raise SystemExit('MAA swipe task timed out')
        buffer = c.create_string_buffer(24 * 1024 * 1024)
        def frame(fresh=False):
            if fresh:
                capture(assistant, 1)
            length = image(assistant, buffer, len(buffer))
            if not 24 <= length <= len(buffer):
                raise ValueError('没有有效的游戏截图')
            data = buffer.raw[:length]
            if data[:8] != b'\x89PNG\r\n\x1a\n':
                raise ValueError('截图格式异常')
            publish(BASE / 'screen.png', data)
            return data

        data = frame(True)
        if args.copilot:
            fourth, red, orange = fourth_squad(data)
            button_matches = (red if args.difficulty == 'raid' else orange) >= .40
            if not fourth or not button_matches:
                raise SystemExit('当前画面未确认第四队及相应难度的开始行动按钮；已停止')
            if args.formation_reference and not same_formation(data, args.formation_reference):
                raise SystemExit('编队与已核实截图不符。请重新核对干员和技能')
            folder = BASE / 'cache' / 'battles' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            folder.mkdir(parents=True)
            publish(folder / 'formation.png', data)
            params = dict(filename=str(args.copilot.resolve()), formation=False, formation_index=4,
                          use_sanity_potion=False, loop_times=1)
            publish(folder / 'job.json', args.copilot.read_bytes())
            manifest = dict(stage=args.stage, difficulty=args.difficulty, practice=False,
                            reference=str(args.formation_reference) if args.formation_reference else None)
            publish(folder / 'run.json', json.dumps(manifest, indent=2).encode())
            print(f'{args.stage} {args.difficulty} | {folder}', flush=True)
            if not append(assistant, b'Copilot', json.dumps(params).encode()) or not start(assistant):
                raise SystemExit('MAA 未启动作业')
            # Read MaaCore's existing frame. A second controller must not
            # send clicks or steal the connection while the job is running.
            template_path = BASE / 'cache/sync-message.png'
            sync_template = Image.open(template_path).convert('L') if template_path.is_file() else None
            history = deque()
            last_frame = None
            last_change = time.monotonic()
            while running(assistant):
                if time.monotonic() - last_change > 25:
                    if last_frame:
                        publish(folder / 'end.png', last_frame)
                    raise SystemExit('连续25秒没有画面更新，作业已中止。请查看最后一帧并核对前台。')
                try:
                    data = frame()
                except ValueError:
                    time.sleep(.5)
                    continue
                if data != last_frame:
                    last_change = time.monotonic()
                    last_frame = data
                if sync_template is not None and sync_dialog(data, sync_template):
                    publish(folder / 'end.png', data)
                    raise SystemExit('服务器同步中。返回关卡重新核对第四队干员及技能后再开战')
                target = folder / (datetime.now().strftime('%H%M%S-%f') + '.png')
                publish(target, data)
                history.append(target)
                if len(history) > 40:
                    history.popleft().unlink(missing_ok=True)
                time.sleep(2)
            data = frame(True)
            publish(folder / 'end.png', data)
            if chain_errors:
                raise SystemExit('MAA 作业失败，已保存最后画面：' + chain_errors[-1])
            if sync_template is not None and sync_dialog(data, sync_template):
                raise SystemExit('服务器同步打断作业。返回关卡重新核对第四队干员及技能后再开战')
            print('作业结束。核对结算、首掉和关号后记账。')
        width, height = struct.unpack_from('>II', data, 16)
        print(f'Connected and captured {width}×{height}', flush=True)
    finally:
        if running(assistant):
            stop(assistant)
        destroy(assistant)
        owner.close()


if __name__ == '__main__':
    def terminate(signum, _frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, terminate)
    main()
