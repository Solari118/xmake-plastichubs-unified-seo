"""Offline diagnostic for English Blog prose; not a stand-alone quality verdict."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from reference_engine.linguistics import analyze


def prose_only(markdown: str) -> str:
    text = re.sub(r'\A---\s*\n.*?\n---\s*\n', '', markdown, flags=re.S)
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(('#', '|', '- ', '* ')) or re.match(r'^\d+\.\s', stripped):
            continue
        line = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', line)
        lines.append(re.sub(r'[*_`]', '', line))
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('article', type=Path)
    args = parser.parse_args()
    result = analyze(prose_only(args.article.read_text(encoding='utf-8-sig')), 'en')
    print(json.dumps({'article': str(args.article), 'status': result.get('status'),
                      'readability': result.get('readability'),
                      'sentence_lengths': result.get('sentence_lengths'),
                      'note': 'Prose paragraphs only; headings, tables and list fragments are excluded. '
                              'Reviewers must judge comprehension and technical accuracy separately.'},
                     ensure_ascii=False, indent=2))
    return 0 if result.get('readability', {}).get('status') == 'AVAILABLE' else 2


if __name__ == '__main__':
    raise SystemExit(main())
