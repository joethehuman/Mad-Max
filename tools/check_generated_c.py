"""Fail closed if a leftover generated C unit could change a ROM."""
from pathlib import Path
import re


def validate(directory, manifest):
    expected = manifest.read_text().splitlines()
    if (not expected or expected != sorted(set(expected))
            or not all(re.fullmatch(r'[a-z0-9_]+\.c', name) for name in expected)):
        raise ValueError('generated-c.list must contain unique sorted C filenames')
    generated = {p.name: p for p in directory.glob('*.c')}
    missing = sorted(set(expected) - generated.keys())
    unexpected = sorted(generated.keys() - set(expected))
    nonregular = sorted(p.name for p in generated.values() if p.is_symlink() or not p.is_file())
    problems = []
    for label, names in (('Unexpected', unexpected), ('Missing', missing),
                         ('Not a regular generated file', nonregular)):
        if names:
            problems.append(f'{label}: {", ".join(names)}')
    if problems:
        problems.append('No ROM was linked. Move build/gen aside (do not delete your saves) '
                        'and rerun ./build.sh. If a generator intentionally changed file names, '
                        'review the difference against tools/generated-c.list in a fresh build.')
        raise ValueError('\n'.join(problems))


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    try:
        validate(root / 'build/gen', root / 'tools/generated-c.list')
    except (OSError, ValueError) as error:
        raise SystemExit(f'Generated C input check failed: {error}') from None
