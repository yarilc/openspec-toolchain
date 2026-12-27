"""Tests for build.sh with the assembler's downloads served by a local fixture registry."""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import unittest

from kit_support import (CA_PEM, Registry, bundle, fixture_kit, mode, private_dir, registry_env,
                         require_reference, run_check)

# The Hull wrappers that the registration hint of both build scripts names.
WRAPPERS = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
HOST_ARCH = {'x86_64': 'x86_64', 'amd64': 'x86_64', 'aarch64': 'aarch64', 'arm64': 'aarch64'}.get(os.uname().machine)


class BuildShTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.addCleanup(self.registry.close)
        self.work, self.kit = fixture_kit(self, self.registry)
        self.home = self.work / 'home'
        self.home.mkdir(mode=0o700)
        self.recipe_dir = self.home / '.config' / 'openspec-toolchain'
        self.version, self.sha256 = self.kit_bundle()
        self.bundle_name = f'openspec-{self.version}-bundle-{self.sha256[:12]}.tar'

    def kit_bundle(self):
        recipe = json.loads((self.kit / 'recipes' / 'openspec.x86_64.json').read_text())
        return recipe['version'], recipe['sources'][1]['sha256']

    def build(self, *args, kit=None, ca=True, env=None):
        environment = registry_env(self.registry, HOME=str(self.home))
        environment.pop('XDG_CONFIG_HOME', None)
        environment.update(env or {})
        command = ['bash', str((kit or self.kit) / 'build.sh'), *args]
        if ca:
            command += ['--ca-bundle', str(CA_PEM)]
        return subprocess.run(command, env=environment, capture_output=True, text=True, cwd=str(self.work))

    def assert_refused(self, result, message):
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertNotIn('--hull-toolchain add', result.stdout)
        self.assertEqual(self.registry.requests, [])

    def test_default_build_installs_bundle_and_recipe(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mode(self.recipe_dir), 0o700)
        self.assertEqual(sorted(path.name for path in self.recipe_dir.iterdir()),
                         [self.bundle_name, 'openspec-2.4.1.json'])
        installed = self.recipe_dir / self.bundle_name
        self.assertEqual(bundle.file_sha256(installed), self.sha256)
        self.assertEqual(mode(installed), 0o644)
        recipe_path = self.recipe_dir / 'openspec-2.4.1.json'
        self.assertEqual(mode(recipe_path), 0o644)
        committed = (self.kit / 'recipes' / f'openspec.{HOST_ARCH}.json').read_text()
        self.assertEqual(recipe_path.read_text(),
                         committed.replace(bundle.BUNDLE_PLACEHOLDER, str(installed)))
        generated = json.loads(recipe_path.read_text())
        self.assertEqual(generated['sources'][1]['archive'], str(installed))
        # The kit's parent holds the recipe directory, so the command runs from tests/.
        self.assertIn(f"cd {shlex.quote(str(self.kit / 'tests'))} && hull-core --hull-toolchain add "
                      f'{shlex.quote(str(recipe_path))}', result.stdout)
        self.assertIn(f'any sandbox wrapper ({WRAPPERS})', result.stdout)
        self.assertIn('Keep the bundle where it is', result.stdout)
        self.assertIn(f'Bundle: {installed}', result.stdout)

    def test_generated_recipe_passes_the_hull_core_check(self):
        checkout = require_reference(self)
        for arch in ('x86_64', 'aarch64'):
            with self.subTest(arch=arch):
                self.assertEqual(self.build('--arch', arch).returncode, 0)
                recipe = (self.recipe_dir / 'openspec-2.4.1.json').read_bytes()
                self.assertIn(f'linux-{"x64" if arch == "x86_64" else "arm64"}'.encode(), recipe)
                result = run_check(self, checkout, recipe)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_kit_inside_home_registers_from_the_kit(self):
        kits = self.home / 'kits'
        kits.mkdir()
        kit = kits / 'openspec-toolchain'
        self.kit.rename(kit)
        result = self.build(kit=kit)
        self.assertEqual(result.returncode, 0, result.stderr)
        recipe_path = self.recipe_dir / 'openspec-2.4.1.json'
        self.assertIn(f'cd {shlex.quote(str(kit))} && hull-core --hull-toolchain add {shlex.quote(str(recipe_path))}',
                      result.stdout)

    def test_kit_in_home_without_tests_directory_is_refused(self):
        version = (Path(__file__).resolve().parents[1] / 'VERSION').read_text().strip()
        kit = self.home / f'openspec-toolchain-v{version}'
        self.kit.rename(kit)
        shutil.rmtree(kit / 'tests')
        result = self.build(kit=kit)
        self.assert_refused(result, f'the kit has no tests directory ({kit / "tests"}); move the kit into a '
                                    'subdirectory such as ~/kits/ and run the build again')
        self.assertEqual(sorted(path.name for path in self.home.iterdir()), [kit.name])

    def test_rebuild_reuses_the_bundle_without_downloads(self):
        self.assertEqual(self.build().returncode, 0)
        installed = self.recipe_dir / self.bundle_name
        recipe_path = self.recipe_dir / 'openspec-2.4.1.json'
        before = os.stat(installed)
        recipe_inode = os.stat(recipe_path).st_ino
        self.registry.requests.clear()
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.registry.requests, [])
        self.assertIn('reused', result.stdout)
        after = os.stat(installed)
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))
        self.assertNotEqual(os.stat(recipe_path).st_ino, recipe_inode)
        self.assertEqual(sorted(path.name for path in self.recipe_dir.iterdir()),
                         [self.bundle_name, 'openspec-2.4.1.json'])

    def test_corrupt_bundle_is_reported_and_kept(self):
        self.recipe_dir.mkdir(parents=True, mode=0o700)
        corrupt = self.recipe_dir / self.bundle_name
        corrupt.write_bytes(b'not the bundle')
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(corrupt), result.stderr)
        self.assertIn('delete it', result.stderr)
        self.assertEqual(corrupt.read_bytes(), b'not the bundle')
        self.assertEqual([path.name for path in self.recipe_dir.iterdir()], [self.bundle_name])
        self.assertNotIn('--hull-toolchain add', result.stdout)
        self.assertEqual(self.registry.requests, [])

    def test_download_failure_prints_no_hint(self):
        result = self.build(ca=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn('--ca-bundle', result.stderr)
        self.assertNotIn('--hull-toolchain add', result.stdout)
        self.assertEqual(sorted(self.recipe_dir.iterdir()), [])

    def test_other_architecture_and_no_hint(self):
        other = 'x86_64' if HOST_ARCH == 'aarch64' else 'aarch64'
        result = self.build('--arch', other, '--no-register-hint')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('--hull-toolchain add', result.stdout)
        recipe = json.loads((self.recipe_dir / 'openspec-2.4.1.json').read_text())
        self.assertIn('linux-x64' if other == 'x86_64' else 'linux-arm64', recipe['sources'][0]['url'])

    def test_explicit_recipe_dir(self):
        target = self.work / 'elsewhere' / 'recipes'
        result = self.build('--recipe-dir', str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mode(target), 0o700)
        self.assertTrue((target / 'openspec-2.4.1.json').is_file())
        self.assertFalse(self.recipe_dir.exists())

    def test_recipe_dir_inside_the_kit_is_refused(self):
        for target in (self.kit, self.kit / 'out'):
            with self.subTest(target=target.name):
                self.assert_refused(self.build('--recipe-dir', str(target)), 'inside the kit')
        self.assertFalse((self.kit / 'out').exists())

    def test_group_writable_ancestor_is_refused(self):
        shared = self.work / 'shared'
        shared.mkdir()
        shared.chmod(0o775)
        self.assert_refused(self.build('--recipe-dir', str(shared / 'recipes')), 'unsafe directory permissions')
        self.assertFalse((shared / 'recipes').exists())

    def test_unsupported_architecture_is_refused(self):
        self.assert_refused(self.build('--arch', 'riscv64'), "unsupported architecture 'riscv64'")
        self.assertFalse(self.recipe_dir.exists())

    def test_unreadable_ca_bundle_is_refused(self):
        result = self.build('--ca-bundle', str(self.work / 'missing.pem'), ca=False)
        self.assert_refused(result, 'is not a readable file')
        self.assertFalse(self.recipe_dir.exists())

    def test_unknown_argument_is_refused(self):
        self.assert_refused(self.build('--mirror-default'), 'unknown argument')
        self.assertFalse(self.recipe_dir.exists())

    def test_root_is_refused(self):
        fake = private_dir(self, executable=True) / 'bin'
        fake.mkdir()
        (fake / 'id').write_text('#!/bin/sh\necho 0\n')
        (fake / 'id').chmod(0o755)
        result = self.build(env={'PATH': f"{fake}:{os.environ['PATH']}"})
        self.assert_refused(result, 'run build.sh as your own user')
        self.assertFalse(self.recipe_dir.exists())

    def test_help(self):
        result = self.build('--help', ca=False)
        self.assertEqual(result.returncode, 0)
        for option in ('--arch', '--recipe-dir', '--ca-bundle', '--no-register-hint'):
            self.assertIn(option, result.stdout)


if __name__ == '__main__':
    unittest.main()
