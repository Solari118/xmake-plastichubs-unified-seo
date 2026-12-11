#!/usr/bin/env python3
import argparse
import importlib
import json
import sys
from pathlib import Path


def load_yaml(root: Path):
    """Load the required pinned parser from permanent project configuration."""
    config = root / 'config' / 'validation-runtime.json'
    if not config.is_file():
        raise RuntimeError('VALIDATION_RUNTIME_CONFIG_MISSING: config/validation-runtime.json')
    settings = json.loads(config.read_text(encoding='utf-8-sig'))
    if settings.get('schema_version') != 1:
        raise RuntimeError('VALIDATION_RUNTIME_CONFIG_VERSION_INVALID')
    package = settings['packages']['PyYAML']
    if package.get('module') != 'yaml' or not package.get('version'):
        raise RuntimeError('VALIDATION_RUNTIME_CONFIG_INVALID: PyYAML')
    relative = Path(package['path'])
    dependency = (root / relative).resolve()
    if relative.is_absolute() or not dependency.is_relative_to(root.resolve()):
        raise RuntimeError('VALIDATION_DEPENDENCY_PATH_OUTSIDE_PROJECT')
    expected_module = dependency / 'yaml' / '__init__.py'
    if not expected_module.is_file():
        raise RuntimeError('VALIDATION_DEPENDENCY_MISSING: project-local PyYAML')
    if str(dependency) not in sys.path:
        sys.path.insert(0, str(dependency))
    yaml = importlib.import_module('yaml')
    if Path(yaml.__file__).resolve() != expected_module.resolve():
        raise RuntimeError('VALIDATION_DEPENDENCY_ORIGIN_MISMATCH: PyYAML')
    if yaml.__version__ != package['version']:
        raise RuntimeError('VALIDATION_DEPENDENCY_VERSION_MISMATCH: PyYAML')
    return yaml, relative.as_posix()

SKILLS = [
    "seo-data-foundation",
    "seo-opportunity-orchestrator",
    "seo-technical-preflight",
    "seo-run-health-check",
    "seo-learning-governor",
]
AGENTS = [
    "seo-data-agent.md",
    "seo-opportunity-orchestrator.md",
    "seo-technical-preflight-agent.md",
    "seo-health-check-agent.md",
    "seo-learning-governor-agent.md",
]
SCHEMAS = [
    "source-manifest.schema.json",
    "proposal.schema.json",
    "action-queue.schema.json",
    "run-receipt.schema.json",
    "learning-change-proposal.schema.json",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True)
    args = parser.parse_args()
    root = Path(args.project_root).resolve()
    extension = root / "extensions" / "agentic-seo"
    errors = []
    yaml_runtime = None

    config = extension / "extension.yaml"
    if not config.is_file():
        errors.append(f"missing {config}")
    else:
        try:
            yaml, runtime_path = load_yaml(root)
        except (ImportError, OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            errors.append('YAML_RUNTIME_ERROR: ' + str(exc))
        else:
            try:
                parsed = yaml.safe_load(config.read_text(encoding="utf-8"))
                if not isinstance(parsed, dict):
                    errors.append('EXTENSION_YAML_NOT_MAPPING')
                else:
                    yaml_runtime = (yaml.__version__, runtime_path)
            except yaml.YAMLError as exc:
                mark = getattr(exc, 'problem_mark', None)
                location = f' at line {mark.line + 1}, column {mark.column + 1}' if mark else ''
                errors.append('EXTENSION_YAML_PARSE_ERROR' + location)

    for schema_name in SCHEMAS:
        schema_path = extension / "schemas" / schema_name
        if not schema_path.is_file():
            errors.append(f"missing {schema_path}")
        else:
            json.loads(schema_path.read_text(encoding="utf-8"))

    for agent in AGENTS:
        if not (root / "agents" / agent).is_file():
            errors.append(f"missing agent {agent}")

    for skill in SKILLS:
        canonical = root / "skills" / skill
        if not (canonical / "SKILL.md").is_file():
            errors.append(f"missing skill {skill}")
            continue
        canonical_files = {
            path.relative_to(canonical): path.read_bytes()
            for path in canonical.rglob("*") if path.is_file()
        }
        for mirror_name in (".agents", ".codex"):
            mirror = root / mirror_name / "skills" / skill
            if not mirror.is_dir():
                errors.append(f"missing mirror {mirror}")
                continue
            mirror_files = {
                path.relative_to(mirror): path.read_bytes()
                for path in mirror.rglob("*") if path.is_file()
            }
            if canonical_files != mirror_files:
                errors.append(f"mirror mismatch {mirror}")

    if errors:
        print("BLOCKED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("PASS_STRUCTURAL")
    print(f'YAML_PARSE_PASS: PyYAML {yaml_runtime[0]} ({yaml_runtime[1]}/yaml/__init__.py)')
    print("LIVE_RUNTIME_NOT_TESTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
