"""Find duplicate files without modifying them. Python 3.9+, standard library only."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def scan(root, min_size=1):
    """Return SHA-256 duplicate groups and recoverable scan errors.

    Symlinks and repeated hard-link identities are skipped. Scan a quiet directory:
    results describe files at scan time, not a transactional filesystem snapshot.
    """
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    if min_size < 0:
        raise ValueError("min_size must be non-negative")
    sizes = defaultdict(list)
    errors = []
    seen = set()

    def on_error(error):
        errors.append(str(error))

    for directory, dirs, names in os.walk(root, onerror=on_error, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not Path(directory, d).is_symlink())
        for name in sorted(names):
            path = Path(directory, name)
            try:
                info = path.lstat()
                identity = (info.st_dev, info.st_ino)
                if not stat.S_ISREG(info.st_mode) or info.st_size < min_size or identity in seen:
                    continue
                seen.add(identity)
                sizes[info.st_size].append((path, info))
            except OSError as error:
                on_error(error)
    groups = []
    for size, candidates in sorted(sizes.items()):
        if len(candidates) < 2:
            continue
        hashes = defaultdict(list)
        for path, before in candidates:
            try:
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    opened = os.fstat(stream.fileno())
                    if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
                        raise OSError(f"File replaced during scan: {path}")
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(chunk)
                    after = os.fstat(stream.fileno())
                if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                    raise OSError(f"File changed during scan: {path}")
                hashes[digest.hexdigest()].append(str(path.relative_to(root)))
            except OSError as error:
                on_error(error)
        for digest, paths in sorted(hashes.items()):
            if len(paths) > 1:
                groups.append({'sha256': digest, 'size_bytes': size, 'files': sorted(paths)})
    return {'root': str(root), 'groups': groups,
            'duplicate_bytes': sum(g['size_bytes'] * (len(g['files']) - 1) for g in groups),
            'errors': errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Find duplicate files by SHA-256. Never deletes files.')
    parser.add_argument('directory', nargs='?', default='.')
    parser.add_argument('--min-size', type=int, default=1, metavar='BYTES', help='minimum file size (default: 1; use 0 to include empty files)')
    parser.add_argument('--json', action='store_true', help='print a JSON report')
    args = parser.parse_args(argv)
    if args.min_size < 0:
        parser.error('--min-size must be non-negative')
    try:
        report = scan(args.directory, args.min_size)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        for index, group in enumerate(report['groups'], 1):
            print(f"Group {index}: {group['size_bytes']} bytes each")
            for path in group['files']:
                print('  ' + json.dumps(path, ensure_ascii=False))
        print(f"{len(report['groups'])} duplicate groups; {report['duplicate_bytes']} redundant bytes")
        for error in report['errors']:
            print(f'Warning: {error}', file=sys.stderr)
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
