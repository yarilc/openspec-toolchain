"""Tests for the committed schema 3 recipes (openspec-toolchain)."""

import json
from pathlib import Path
import unittest

import kit_support
from kit_support import ROOT, bundle, private_dir, reference_checkout, require_reference, run_check

NODE = {
    'x86_64': ('https://nodejs.org/dist/v24.23.0/node-v24.23.0-linux-x64.tar.xz',
               '2fc22187ff0f84142061112bb34fa8e1f5161172f0735b8aa98ba45917fa2369'),
    'aarch64': ('https://nodejs.org/dist/v24.23.0/node-v24.23.0-linux-arm64.tar.xz',
                '2887a787e600588c0bac69748f8544b5627aff1e6957634225e6f59940297d7b'),
}
RECIPES = {arch: ROOT / 'recipes' / f'openspec.{arch}.json' for arch in NODE}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


class RecipeContentTests(unittest.TestCase):
    def test_recipes_pin_node_and_the_bundle(self):
        bundle_sha256 = set()
        for arch, (url, sha256) in NODE.items():
            with self.subTest(arch=arch):
                recipe = load(RECIPES[arch])
                self.assertEqual((recipe['schema'], recipe['name'], recipe['version']), (3, 'openspec', '2.3.0'))
                node, bundled = recipe['sources']
                self.assertEqual(node, {'url': url, 'sha256': sha256, 'strip_components': 1, 'target': 'node'})
                self.assertEqual(set(bundled), {'archive', 'sha256'})
                self.assertEqual(bundled['archive'], bundle.BUNDLE_PLACEHOLDER)
                self.assertRegex(bundled['sha256'], r'^[0-9a-f]{64}$')
                bundle_sha256.add(bundled['sha256'])
        self.assertEqual(len(bundle_sha256), 1)
        self.assertEqual(bundle.committed_bundle(), ('2.3.0', bundle_sha256.pop()))

    def test_session_settings(self):
        for arch, path in RECIPES.items():
            with self.subTest(arch=arch):
                recipe = load(path)
                self.assertEqual(recipe['path'], ['bin'])
                self.assertEqual(recipe['env'], {'OPENSPEC_NO_COMPLETIONS': {'value': '1'},
                                                 'OPENSPEC_NO_UPDATE_CHECK': {'value': '1'},
                                                 'OPENSPEC_SKILLS_SCOPE': {'value': 'project'},
                                                 'OPENSPEC_TELEMETRY': {'value': '0'}})
                self.assertEqual(recipe['state'], ['.config/openspec', '.local/share/openspec'])
                self.assertEqual(recipe['check'], ['openspec', '--version'])
                self.assertIs(recipe['default'], True)
                self.assertNotIn('registries', recipe)
                self.assertNotIn('requires', recipe)
                self.assertTrue(all(0 < len(note) <= 300 for note in recipe.get('notes', [])))

    def test_recipes_differ_only_in_the_node_archive(self):
        x64, arm64 = load(RECIPES['x86_64']), load(RECIPES['aarch64'])
        x64['sources'][0] = arm64['sources'][0] = None
        self.assertEqual(x64, arm64)

    def test_repo_text_files_use_lf_and_no_bom(self):
        patterns = ('.gitignore', '.gitattributes', 'build.sh', 'build.ps1', 'README.md', 'bundle/openspec',
                    'bundle/*.json', 'recipes/*.json', 'tools/*', 'tests/*.py', 'tests/*.sh', 'tests/*.ps1',
                    'docs/*.md')
        checked = 0
        for pattern in patterns:
            for path in sorted(ROOT.glob(pattern)):
                if path.is_file():
                    checked += 1
                    raw = path.read_bytes()
                    self.assertNotIn(b'\r', raw, f'CRLF in {path.relative_to(ROOT)}')
                    self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), f'BOM in {path.relative_to(ROOT)}')
        self.assertGreaterEqual(checked, 12)


class ReferenceCheckTests(unittest.TestCase):
    def test_committed_recipes_pass_the_hull_core_check(self):
        checkout = require_reference(self)
        for arch, path in RECIPES.items():
            with self.subTest(arch=arch):
                result = run_check(self, checkout, path.read_bytes())
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('openspec 2.3.0 passes the check', result.stdout)
                self.assertIn('/.config/openspec <- ', result.stdout)
                self.assertIn('/.local/share/openspec <- ', result.stdout)

    def test_check_refuses_a_reserved_state_path(self):
        checkout = require_reference(self)
        recipe = load(RECIPES['x86_64'])
        recipe['state'] = ['.config/hull-core']
        result = run_check(self, checkout, json.dumps(recipe).encode())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('.config/hull-core', result.stderr)


class ReferenceDiscoveryTests(unittest.TestCase):
    """The discovery and the maintainer gate, on fake checkouts."""

    class Recorder:
        def __init__(self):
            self.calls = []

        def skipTest(self, message):  # noqa: N802
            self.calls.append(('skip', message))

        def fail(self, message):
            self.calls.append(('fail', message))

    def setUp(self):
        self.work = private_dir(self)
        self.kit = self.work / 'openspec-toolchain'
        self.kit.mkdir()

    def checkout(self, name, schema3=True):
        path = self.work / name
        (path / 'setup').mkdir(parents=True)
        (path / 'setup' / 'toolchains.py').write_text('')
        if schema3:
            (path / 'setup' / 'family-paths.json').write_text('{}')
        return path

    def test_override_comes_before_the_sibling(self):
        sibling = self.checkout('hull-core')
        override = self.checkout('elsewhere')
        self.assertEqual(reference_checkout({'HULL_REFERENCE_DIR': str(override)}, self.kit), (override, None))
        self.assertEqual(reference_checkout({}, self.kit), (sibling, None))

    def test_missing_checkout_skips_or_fails_under_the_gate(self):
        for env, kind in (({}, 'skip'), ({kit_support.REQUIRE_REFERENCE_ENV: '1'}, 'fail')):
            with self.subTest(gate=kind):
                recorder = self.Recorder()
                self.assertIsNone(require_reference(recorder, env, self.kit))
                self.assertEqual(recorder.calls[0][0], kind)
                self.assertIn('is not a hull-core checkout', recorder.calls[0][1])

    def test_checkout_without_schema_3_is_unsupported(self):
        self.checkout('hull-core', schema3=False)
        recorder = self.Recorder()
        require_reference(recorder, {kit_support.REQUIRE_REFERENCE_ENV: '1'}, self.kit)
        self.assertEqual(recorder.calls[0][0], 'fail')
        self.assertIn('does not support schema 3', recorder.calls[0][1])


if __name__ == '__main__':
    unittest.main()
