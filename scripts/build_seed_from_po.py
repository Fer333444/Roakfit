"""Build translations_seed.json from existing messages.po files."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def unescape_po(text):
    return text.replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')


def main():
    seed = {}
    for loc_dir in sorted((ROOT / 'translations').iterdir()):
        po_path = loc_dir / 'LC_MESSAGES' / 'messages.po'
        if not po_path.exists():
            continue
        catalog = {}
        for msgid, msgstr in re.findall(
            r'msgid "(.*?)"\nmsgstr "(.*?)"',
            po_path.read_text(encoding='utf-8'),
            re.S,
        ):
            if not msgid:
                continue
            catalog[unescape_po(msgid)] = unescape_po(msgstr)
        seed[loc_dir.name] = catalog

    out = ROOT / 'scripts' / 'translations_seed.json'
    out.write_text(json.dumps(seed, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Wrote {out} ({len(seed)} locales, {len(seed.get("en", {}))} strings)')


if __name__ == '__main__':
    main()
