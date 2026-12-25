"""Finish the Lily version on the user's PC: copy the program, unpack the voice engine, then add the two weights.

Runs with the Python of the neighbouring silent version. Changes only this version's own folder. No network, no autostart.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parents[1]
PROGRAM = HERE.parent/'1-Sunny'
PACK = HERE/'setup'/'lily-voice.tar.xz'
# Runtime libraries that build/lily.py fetched; laid out like the voice engine's folder.
LIBRARIES = HERE/'setup'/'libraries'
VOICE_ID = '7f6a0721aea91840c50dc021f6ca6392'
# What the program writes while running, plus this guide's own file; never copied between versions.
PRIVATE = {'data', '.runtime', '.webview2'}
NEEDED = 1_900_000_000


class Stop(Exception):
    pass


def long(path):
    path = str(Path(path).absolute())
    return path if os.name != 'nt' or path.startswith('\\\\') else '\\\\?\\' + path


def copy_program():
    if not (PROGRAM/'xfy-desktop.exe').is_file():
        raise Stop('旁边找不到「1-Sunny」文件夹。请先双击仓库里的 build-sunny.cmd，两个文件夹要放在一起。')
    for item in sorted(PROGRAM.iterdir(), key=lambda path: path.suffix == '.exe'):
        if item.name in PRIVATE:
            continue
        if item.is_dir():
            shutil.copytree(long(item), long(HERE/item.name), dirs_exist_ok=True, copy_function=shutil.copyfile,
                            ignore=shutil.ignore_patterns('__pycache__') if item.name == 'services' else None)
        elif item.suffix != '.exe':
            shutil.copyfile(item, HERE/item.name)
    choice = HERE/'resources/default-roles/voice.json'
    choice.write_text(json.dumps({'provider': 'gpt_sovits', 'custom_id': VOICE_ID}), 'utf-8')
    shutil.copyfile(PROGRAM/'xfy-desktop.exe', HERE/'xfy-desktop.part')
    os.replace(HERE/'xfy-desktop.part', HERE/'xfy-desktop.exe')


def engine():
    try:
        digest = json.loads((HERE/'data/tts/active.json').read_text('utf-8'))['sovits']
        root = HERE/'data/tts/bundles/sovits'/digest[:16]
        return root if (root/'.verified').is_file() and (root/'setup/install.py').is_file() else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def unpack():
    if not PACK.is_file() or not LIBRARIES.is_dir():
        raise Stop('语音包不完整。请退回仓库文件夹，双击 add-lily.cmd。')
    fresh, target = HERE/'data/new', HERE/'data/tts'
    shutil.rmtree(long(fresh), ignore_errors=True)
    fresh.mkdir(parents=True)
    try:
        with PACK.open('rb') as source, tarfile.open(fileobj=source, mode='r|xz') as pack:
            total, shown = PACK.stat().st_size, -1
            for member in pack:
                pack.extract(member, long(fresh), filter='data')
                done = source.tell()*100//total
                if done//10 > shown:
                    shown = done//10
                    print(f'  {done}%', flush=True)
        for root in (fresh/'tts/bundles/sovits').iterdir():
            shutil.copytree(long(LIBRARIES), long(root), dirs_exist_ok=True, copy_function=shutil.copyfile)
        target.mkdir(parents=True, exist_ok=True)
        for item in sorted((fresh/'tts').iterdir(), key=lambda path: path.is_file()):
            place = target/item.name
            if item.name == 'voices' and place.exists():
                continue
            if place.is_dir():
                shutil.rmtree(long(place))
            os.replace(long(item), long(place))
    finally:
        shutil.rmtree(long(fresh), ignore_errors=True)


def main(files):
    print('准备 Sunny 的 Lily 语音版\n', flush=True)
    root = engine()
    program = (HERE/'xfy-desktop.exe').is_file()
    if not (program and root) and shutil.disk_usage(HERE).free < NEEDED:
        raise Stop('这个磁盘的剩余空间不到 1.9 GB，请先腾出一些。')
    if not program:
        print('1/3 正在复制桌宠程序……', flush=True)
        copy_program()
    if root is None:
        print('2/3 正在解开语音包，要等一会儿……', flush=True)
        unpack()
        root = engine()
        if root is None:
            raise Stop('语音包没有解开。请删掉 2-Sunny-Lily 文件夹，再双击 add-lily.cmd。')
    print('3/3 放入 Lily 的两个权重文件\n', flush=True)
    return subprocess.run([str(root/'runtime/python.exe'), '-B', '-I', '-X', 'utf8', str(root/'setup/install.py'), *files]).returncode


if __name__ == '__main__':
    code = 1
    try:
        sys.exit(main(sys.argv[1:]))
    except Stop as reason:
        print(f'\n没有装好：{reason}')
    except (OSError, tarfile.TarError, EOFError) as error:
        print(f'\n没有装好：{type(error).__name__}: {error}\n请先完全退出桌宠再试一次。还不行就把这段文字截图发出来。')
    if '--quiet' not in sys.argv:
        input('\n按回车关闭：')
    sys.exit(code)
