"""Exercise the public extension-health CLI with its permanent YAML runtime."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / 'extensions' / 'agentic-seo' / 'scripts' / 'validate_extension.py'
SPEC = importlib.util.spec_from_file_location('extension_health_contract', VALIDATOR)
CONTRACT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONTRACT)


class ValidationRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='validation-runtime-')
        self.addCleanup(self.temporary.cleanup)
        self.cwd = Path(self.temporary.name)
        self.root = self.cwd / 'project'
        self.extension = self.root / 'extensions' / 'agentic-seo'
        self.extension.mkdir(parents=True)
        self.yaml_file = self.extension / 'extension.yaml'
        self.yaml_file.write_text('name: smoke-fixture\n', encoding='utf-8')
        (self.root / 'config').mkdir()
        shutil.copy2(ROOT / 'config' / 'validation-runtime.json', self.root / 'config')
        shutil.copytree(
            ROOT / '.runtime' / 'validation-deps',
            self.root / '.runtime' / 'validation-deps',
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'),
        )
        for name in CONTRACT.SCHEMAS:
            schema = self.extension / 'schemas' / name
            schema.parent.mkdir(exist_ok=True)
            schema.write_text('{}\n', encoding='utf-8')
        (self.root / 'agents').mkdir()
        for name in CONTRACT.AGENTS:
            (self.root / 'agents' / name).write_text('Fixture\n', encoding='utf-8')
        for name in CONTRACT.SKILLS:
            for prefix in ('', '.agents', '.codex'):
                skill = self.root / prefix / 'skills' / name / 'SKILL.md'
                skill.parent.mkdir(parents=True)
                skill.write_text('Fixture\n', encoding='utf-8')

    def run_cli(self, root=None, isolated=False):
        environment = os.environ.copy()
        environment.pop('PYTHONPATH', None)
        environment['PYTHONNOUSERSITE'] = '1'
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        command = [sys.executable, '-B']
        if isolated:
            command.append('-I')
        command.extend([str(VALIDATOR), '--project-root', str(root or self.root)])
        return subprocess.run(
            command, cwd=self.cwd, env=environment,
            capture_output=True, text=True, encoding='utf-8', timeout=30,
        )

    def assert_pass(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS_STRUCTURAL', result.stdout)
        self.assertIn(
            'YAML_PARSE_PASS: PyYAML 6.0.3 (.runtime/validation-deps/yaml/__init__.py)',
            result.stdout,
        )
        self.assertNotIn('parse skipped', result.stdout.lower())

    def assert_blocked(self, result, reason):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('BLOCKED', result.stdout)
        self.assertIn(reason, result.stdout)
        self.assertNotIn('PASS_STRUCTURAL', result.stdout)
        self.assertNotIn('YAML_PARSE_PASS', result.stdout)
        self.assertNotIn('parse skipped', result.stdout.lower())
        self.assertNotIn('Traceback', result.stderr)

    def change_package(self, **changes):
        path = self.root / 'config' / 'validation-runtime.json'
        settings = json.loads(path.read_text(encoding='utf-8'))
        settings['packages']['PyYAML'].update(changes)
        path.write_text(json.dumps(settings), encoding='utf-8')

    def test_actual_project_without_pythonpath_from_another_directory(self):
        self.assert_pass(self.run_cli(root=ROOT))

    def test_actual_project_in_isolated_python(self):
        self.assert_pass(self.run_cli(root=ROOT, isolated=True))

    def test_missing_parser_blocks_instead_of_skipping(self):
        self.assert_pass(self.run_cli())
        self.change_package(path='.runtime/missing-validation-deps')
        self.assert_blocked(self.run_cli(), 'VALIDATION_DEPENDENCY_MISSING')

    def test_missing_configuration_blocks(self):
        self.assert_pass(self.run_cli())
        (self.root / 'config' / 'validation-runtime.json').unlink()
        self.assert_blocked(self.run_cli(), 'VALIDATION_RUNTIME_CONFIG_MISSING')

    def test_wrong_pinned_version_blocks(self):
        self.assert_pass(self.run_cli())
        self.change_package(version='0.0.0')
        self.assert_blocked(self.run_cli(), 'VALIDATION_DEPENDENCY_VERSION_MISMATCH')

    def test_invalid_yaml_blocks_without_echoing_source(self):
        self.assert_pass(self.run_cli())
        self.yaml_file.write_text('name: [PRIVATE_YAML_VALUE\n', encoding='utf-8')
        result = self.run_cli()
        self.assert_blocked(result, 'EXTENSION_YAML_PARSE_ERROR at line')
        self.assertNotIn('PRIVATE_YAML_VALUE', result.stdout + result.stderr)

    def test_empty_yaml_blocks(self):
        self.assert_pass(self.run_cli())
        self.yaml_file.write_text('', encoding='utf-8')
        self.assert_blocked(self.run_cli(), 'EXTENSION_YAML_NOT_MAPPING')

    def test_nonmapping_yaml_blocks(self):
        self.assert_pass(self.run_cli())
        self.yaml_file.write_text('- not-a-mapping\n', encoding='utf-8')
        self.assert_blocked(self.run_cli(), 'EXTENSION_YAML_NOT_MAPPING')

    def test_dependency_path_outside_project_blocks(self):
        self.assert_pass(self.run_cli())
        self.change_package(path='../outside-project')
        self.assert_blocked(self.run_cli(), 'VALIDATION_DEPENDENCY_PATH_OUTSIDE_PROJECT')

    def test_invalid_runtime_configuration_blocks(self):
        self.assert_pass(self.run_cli())
        (self.root / 'config' / 'validation-runtime.json').write_text('{', encoding='utf-8')
        self.assert_blocked(self.run_cli(), 'YAML_RUNTIME_ERROR')


if __name__ == '__main__':
    unittest.main()
