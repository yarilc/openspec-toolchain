"""Tests for tests/smoke-openspec.sh against a fake /toolchains root."""

import os
from pathlib import Path
import subprocess
import sys
import unittest

from kit_support import ROOT, private_dir

SMOKE = ROOT / 'tests' / 'smoke-openspec.sh'
# The smoke test reads the recipe version with python3, as the session image has it.
SYSTEM_PATH = f'{Path(sys.executable).parent}:/usr/bin:/bin'
FAKE_OPENSPEC = '''#!/bin/sh
case "$1" in
    --version) echo 2.3.0 ;;
    validate)
        [ "$2" = --all ] && [ -f openspec/specs/greeting/spec.md ] && [ -f openspec/config.yaml ] || exit 3
        pwd > "$SMOKE_LOG"
        echo 'Totals: 1 passed, 0 failed (1 items)' ;;
    *) exit 2 ;;
esac
'''


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.work = private_dir(self, executable=True)
        self.toolchains = self.work / 'toolchains'
        self.bin = self.toolchains / 'openspec' / 'bin'
        self.bin.mkdir(parents=True)
        (self.bin / 'openspec').write_text(FAKE_OPENSPEC)
        (self.bin / 'openspec').chmod(0o755)
        self.home = self.work / 'home'
        for state in ('.config/openspec', '.local/share/openspec'):
            (self.home / state).mkdir(parents=True)
        self.tmp = self.work / 'tmp'
        self.tmp.mkdir()
        self.log = self.work / 'validate.log'
        self.cwd = self.work / 'cwd'
        self.cwd.mkdir()

    def run_smoke(self, **overrides):
        env = {
            'PATH': f'{self.bin}:{SYSTEM_PATH}',
            'HOME': str(self.home),
            'TMPDIR': str(self.tmp),
            'HULL_TOOLCHAINS_MOUNT': str(self.toolchains),
            'OPENSPEC_NO_UPDATE_CHECK': '1',
            'OPENSPEC_TELEMETRY': '0',
            'OPENSPEC_SKILLS_SCOPE': 'project',
            'OPENSPEC_NO_COMPLETIONS': '1',
            'SMOKE_LOG': str(self.log),
        }
        env.update(overrides)
        env = {key: value for key, value in env.items() if value is not None}
        return subprocess.run(['bash', str(SMOKE)], env=env, capture_output=True, text=True, cwd=str(self.cwd))

    def assert_clean(self):
        self.assertEqual(list(self.tmp.iterdir()), [])
        self.assertEqual(list(self.cwd.iterdir()), [])
        for state in ('.config/openspec', '.local/share/openspec'):
            if (self.home / state).exists():
                self.assertEqual(list((self.home / state).iterdir()), [])

    def test_passing_session(self):
        result = self.run_smoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('OpenSpec smoke test passed (openspec 2.3.0)', result.stdout)
        self.assertTrue(self.log.read_text().startswith(str(self.tmp / 'openspec-smoke.')))
        self.assert_clean()

    def test_missing_toolchain(self):
        result = self.run_smoke(HULL_TOOLCHAINS_MOUNT=str(self.work / 'empty'))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('openspec toolchain', result.stderr)
        self.assertIn('README.md', result.stderr)
        self.assert_clean()

    def test_openspec_from_elsewhere_fails(self):
        other = self.work / 'other'
        other.mkdir()
        os.symlink(self.bin / 'openspec', other / 'openspec')
        result = self.run_smoke(PATH=f'{other}:{self.bin}:{SYSTEM_PATH}')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('expected openspec at', result.stderr)

    def test_settings_and_state_are_checked(self):
        cases = (
            ({'OPENSPEC_TELEMETRY': None}, 'OPENSPEC_TELEMETRY=0'),
            ({'OPENSPEC_NO_UPDATE_CHECK': '0'}, 'OPENSPEC_NO_UPDATE_CHECK=1'),
            ({'OPENSPEC_SKILLS_SCOPE': 'global'}, 'OPENSPEC_SKILLS_SCOPE=project'),
            ({'OPENSPEC_NO_COMPLETIONS': None}, 'OPENSPEC_NO_COMPLETIONS=1'),
        )
        for overrides, message in cases:
            with self.subTest(message=message):
                result = self.run_smoke(**overrides)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
        (self.home / '.local/share/openspec').rmdir()
        result = self.run_smoke()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('.local/share/openspec is not a directory', result.stderr)
        self.assert_clean()

    def test_failed_validation_cleans_up(self):
        (self.bin / 'openspec').write_text(FAKE_OPENSPEC.replace('pwd > "$SMOKE_LOG"', 'exit 1'))
        result = self.run_smoke()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('validate --all failed', result.stderr)
        self.assert_clean()


if __name__ == '__main__':
    unittest.main()
