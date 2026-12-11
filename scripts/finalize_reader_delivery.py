"""Validate the actual Blog reader package before emitting its download link."""
import argparse
import json
import zipfile
from pathlib import Path
from reference_engine.core import child, load
from reference_engine.reader_delivery import ReaderWordCountError, validate_reader_handoff
from blog_stage_notices import BlogStageNotices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--handoff', required=True, help='Run-relative reader handoff JSON')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--plan', help='Run-relative accepted Plan; required for a retained image-count exception')
    args = parser.parse_args()
    try:
        result = validate_reader_handoff(args.run_dir, load(child(args.run_dir, args.handoff)),
            plan=load(child(args.run_dir, args.plan)) if args.plan else None)
    except ReaderWordCountError as exc:
        result = {'status': 'BLOCKED', 'error': str(exc), 'completion_allowed': False,
                  'counted_artifact': exc.artifact, 'word_count': exc.word_count}
    except (ValueError, KeyError, TypeError, OSError, AttributeError, zipfile.BadZipFile) as exc:
        result = {'status': 'BLOCKED', 'error': str(exc), 'completion_allowed': False}
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    notices = BlogStageNotices.for_reader_package(args.run_dir, args.receipt)
    if notices is not None:
        notices.reader_package_result(result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['status'] != 'PASS':
        return 1
    print('\n[下载 WordPress 文件包 / Download WordPress files](' + Path(result['archive']).as_posix() + ')')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
