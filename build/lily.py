"""Join the Lily voice parts, check them, and start the Lily setup next to the finished 1-Sunny folder.

Usage: lily.py [lily-v2-e15.ckpt lily-v2_e12_s1176.pth] [--quiet]
The parts come from the lily-voice branch. Runs with the Python of 1-Sunny. Three runtime libraries whose licences don't
let this repository carry them (Microsoft's C++ runtime, Intel's OpenMP) are read out of the official wheels on PyPI.
"""
import hashlib
from http.client import HTTPException
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import Request, urlopen
import zlib

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'Sunny-Desktop'
TARGET = OUTPUT/'2-Sunny-Lily'
WHOLE = 'cc9a838a8cfef4ca9310425eac1c078c3e7145a96c408c2025beca55ba6cfe65'
HOSTS = ('https://files.pythonhosted.org/packages/', 'https://pypi.tuna.tsinghua.edu.cn/packages/')
MSVC = 'ce/92/5a10262c2a489d5854f96d69e287923d6f720c4935dd26634deb7a5426e9/msvc_runtime-14.44.35112-cp311-cp311-win_amd64.whl'
TORCH = '47/cc/7a2949e38dfe3244c4df21f0e1c27bce8aedd6c604a587dd44fc21017cb4/torch-2.9.1-cp311-cp311-win_amd64.whl'
# Place in the voice engine, wheel, first byte, length, SHA-256 once unpacked.
LIBRARIES = (
    ('runtime/msvcp140.dll', MSVC, 149453, 184601, '0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9'),
    ('runtime/msvcp140_1.dll', MSVC, 334133, 18211, 'bfad5aef4c63a669e3c140655cdfdf395b6c979b400a447bd5dcb65ed8826c3d'),
    ('runtime/Lib/site-packages/torch/lib/libiomp5md.dll', TORCH, 17938990, 687519,
     'd41a71c38f627a95748596820ab380135dcccc4ceecd6fe7d4e247d015bf55a4'),
)


class Stop(Exception):
    pass


def places():
    outside, name = ROOT.parent, 'sunny-pet-lily-voice'
    yield from (ROOT/'lily-voice', ROOT, ROOT/name, ROOT/name/name)
    yield from (outside/'lily-voice', outside/name, outside/name/name, outside.parent/name, outside.parent/name/name)
    if os.environ.get('USERPROFILE'):
        yield Path(os.environ['USERPROFILE'])/'Downloads'


def join(target):
    parts = [line.split() for line in Path(__file__).with_name('lily.sha256').read_text('ascii').splitlines() if line]
    whole, missing, damaged = hashlib.sha256(), [], []
    partial = target.with_suffix('.part')
    with partial.open('wb') as output:
        for digest, name in parts:
            data = None
            for place in places():
                if (place/name).is_file():
                    data = (place/name).read_bytes()
                    if hashlib.sha256(data).hexdigest() == digest:
                        break
                    data = b''
            if data is None:
                missing.append(name)
            elif not data:
                damaged.append(name)
            else:
                whole.update(data)
                output.write(data)
    if missing or damaged:
        partial.unlink()
        lines = [f'缺少：{name}' for name in missing] + [f'没下载完整：{name}' for name in damaged]
        raise Stop('\n'.join(['语音包还不齐。', *lines, f'请从 GitHub 的 lily-voice 分支补上，放进「{ROOT/"lily-voice"}」，再运行一次。']))
    if whole.hexdigest() != WHOLE:
        partial.unlink()
        raise Stop('语音包合并后对不上，请重新下载 lily-voice 分支。')
    os.replace(partial, target)


def library(wheel, start, length, digest):
    for host in HOSTS*2:
        try:
            request = Request(host + wheel, headers={'Range': f'bytes={start}-{start + length - 1}'})
            with urlopen(request, timeout=30) as answer:
                if answer.status != 206:
                    continue
                data = zlib.decompress(answer.read(length + 1), -15)
        except (OSError, HTTPException, zlib.error):
            continue
        if hashlib.sha256(data).hexdigest() == digest:
            return data
    raise Stop('没能从 PyPI 下载三个运行库（不到 1 MB）。请检查网络，再运行一次；已经合并好的语音包会留着。')


def fetch(folder):
    for name, wheel, start, length, digest in LIBRARIES:
        target = folder/name
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            continue
        data = library(wheel, start, length, digest)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def main(files):
    if not (OUTPUT/'1-Sunny/xfy-desktop.exe').is_file():
        raise Stop('请先双击 build-sunny.cmd，做好 1-Sunny。')
    setup = TARGET/'setup'
    setup.mkdir(parents=True, exist_ok=True)
    for source, place in ((ROOT/'packaging/lily/prepare.py', setup), (ROOT/'packaging/lily/安装Lily声音.cmd', TARGET)):
        shutil.copyfile(source, place/source.name)
    pack = setup/'lily-voice.tar.xz'
    if not (TARGET/'data/tts/active.json').is_file() and not pack.is_file():
        if shutil.disk_usage(TARGET).free < 2_400_000_000:
            raise Stop('这个磁盘的剩余空间不到 2.4 GB，请先腾出一些。')
        print('正在合并语音包，并核对每一块……', flush=True)
        join(pack)
    if not (TARGET/'data/tts/active.json').is_file():
        print('正在下载三个运行库（不到 1 MB）……', flush=True)
        fetch(setup/'libraries')
    return subprocess.run([sys.executable, '-B', '-I', '-X', 'utf8', str(setup/'prepare.py'), *files]).returncode


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except Stop as reason:
        print(f'\n没有做好：{reason}')
    except OSError as error:
        print(f'\n没有做好：{type(error).__name__}: {error}\n还不行就把这段文字截图发出来。')
    if '--quiet' not in sys.argv:
        input('\n按回车关闭：')
    sys.exit(1)
