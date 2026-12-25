"""Put the Sunny version together on the user's PC and check every file.

Usage: build.py OFFICIAL_ZIP OUTPUT_FOLDER
Runs with the Python that ships inside the official mypet v0.1.4 ZIP. No network. files.sha256 lists every file of the
tested build; each one comes from this repository or from the official ZIP, whichever matches the listed SHA-256.
"""
import hashlib
import os
from pathlib import Path
import shutil
import sys
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
LIST = Path(__file__).with_name('files.sha256')
NAME = '1-Sunny'
LONGEST = 240


class Stop(Exception):
    pass


def long(path):
    path = os.path.abspath(path)
    return path if os.name != 'nt' or path.startswith('\\\\') else '\\\\?\\' + path


def wanted():
    lines = (line.split('  ', 1) for line in LIST.read_text('utf-8').splitlines() if line)
    return {name: digest for digest, name in lines}


def put(name, digest, package, members, folder):
    local, source = ROOT/name, None
    if local.is_file():
        data = local.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest:
            source = data
    if source is None and name in members:
        data = package.read(members[name])
        if hashlib.sha256(data).hexdigest() == digest:
            source = data
    if source is None:
        raise Stop(f'这个文件和测试过的版本对不上：{name}\n请重新下载仓库再试一次。')
    target = Path(long(folder/name))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source)


def swap(fresh, target):
    """Put the new folder in place; the user's data moves along, and the old folder returns if anything fails."""
    old = target.with_name(target.name + '.old')
    if old.exists():
        if (old/'data').exists():
            raise Stop(f'上次更新没有做完，你的数据还在「{old}」里。请先把这个文件夹改个名字留好，再试一次。')
        shutil.rmtree(long(old))
    if not target.exists():
        os.rename(long(fresh), long(target))
        return
    try:
        os.rename(long(target), long(old))
    except OSError:
        raise Stop('旧的 1-Sunny 正在使用。请先右键 Sunny 点「退出」，关掉打开着的文件夹，再试一次。') from None
    try:
        if (old/'data').exists():
            os.rename(long(old/'data'), long(fresh/'data'))
        os.rename(long(fresh), long(target))
    except OSError:
        if (fresh/'data').exists():
            os.rename(long(fresh/'data'), long(old/'data'))
        os.rename(long(old), long(target))
        raise
    shutil.rmtree(long(old), ignore_errors=True)


def main(official, output):
    output = Path(output)
    files = wanted()
    deepest = len(str(output.absolute())) + len(NAME) + 2 + max(map(len, files))
    if os.name == 'nt' and deepest > LONGEST:
        raise Stop('这个文件夹的路径太长。请把整个仓库文件夹移到磁盘根目录，例如 D:\\sunny-pet，再试一次。')
    output.mkdir(parents=True, exist_ok=True)
    fresh = output/'new'
    if (fresh/'data').exists():
        raise Stop(f'上次更新没有做完，你的数据还在「{fresh}」里。请先把这个文件夹改个名字留好，再试一次。')
    shutil.rmtree(long(fresh), ignore_errors=True)
    fresh.mkdir()
    try:
        with ZipFile(official) as package:
            members = {name.partition('/')[2]: name for name in package.namelist() if not name.endswith('/')}
            for index, (name, digest) in enumerate(files.items(), 1):
                put(name, digest, package, members, fresh)
                if index % 700 == 0:
                    print(f'  {index*100//len(files)}%', flush=True)
        swap(fresh, output/NAME)
    finally:
        if not (fresh/'data').exists():
            shutil.rmtree(long(fresh), ignore_errors=True)
    shutil.copyfile(ROOT/'试用说明.txt', output/'试用说明.txt')
    print(f'  100%，{len(files)} 个文件都和测试过的版本一致。', flush=True)


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except Stop as reason:
        sys.exit(f'\n没有做好：{reason}')
    except (OSError, BadZipFile) as error:
        sys.exit(f'\n没有做好：{type(error).__name__}: {error}\n还不行就把这段文字截图发出来。')
