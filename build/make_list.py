"""Rewrite files.sha256 after a source or front-end change. Usage: make_list.py OFFICIAL_ZIP"""
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
# The repository holds the whole interface; the original's own readme would only confuse.
SKIPPED = {'README.txt'}
REPLACED = ('services/', 'resources/', 'apps/desktop/dist/')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main(official):
    with ZipFile(official) as package:
        files = {name.partition('/')[2]: digest(package.read(name)) for name in package.namelist()
                 if not name.endswith('/') and name.partition('/')[2] not in SKIPPED
                 and not name.partition('/')[2].startswith('apps/desktop/dist/')}
    for folder in REPLACED:
        for path in (ROOT/folder).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                files[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    Path(__file__).with_name('files.sha256').write_text(
        ''.join(f'{value}  {name}\n' for name, value in sorted(files.items())), 'utf-8', newline='\n')
    print(f'{len(files)} files')


if __name__ == '__main__':
    main(sys.argv[1])
