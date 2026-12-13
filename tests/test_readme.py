"""Checks that README.md matches build.sh, build.ps1, the recipes and the tools."""

import json
import re
import unittest

from kit_support import ROOT, bundle

README = (ROOT / 'README.md').read_text(encoding='utf-8')
BUILD_SH = (ROOT / 'build.sh').read_text(encoding='utf-8')
BUILD_PS1 = (ROOT / 'build.ps1').read_text(encoding='utf-8')


def sh_options():
    return set(re.findall(r'^\s+(--[a-z-]+)\)', BUILD_SH, re.MULTILINE)) - {'--help'}


def ps1_parameters():
    block = re.search(r'param\((.*?)\n\)', BUILD_PS1, re.DOTALL).group(1)
    return set(re.findall(r'\$([A-Z][A-Za-z]+)', block))


class ReadmeTests(unittest.TestCase):
    def test_build_sh_options_are_documented(self):
        options = sh_options()
        self.assertEqual(options, {'--arch', '--recipe-dir', '--ca-bundle', '--no-register-hint'})
        for option in options:
            self.assertIn(f'`{option}', README)
        for option in set(re.findall(r'`(--[a-z][a-z-]+)', README)) - {'--hull-toolchain', '--hull-setup'}:
            self.assertIn(option, options | {'--ignore-scripts', '--omit', '--no-bin-links'},
                          f'README documents an unknown option {option}')

    def test_build_ps1_parameters_are_documented(self):
        parameters = ps1_parameters()
        self.assertEqual(parameters, {'Arch', 'RecipeDir', 'CaBundle', 'NoRegisterHint'})
        for parameter in parameters:
            self.assertIn(f'`-{parameter}', README)

    def test_file_names_and_defaults_match(self):
        version, sha256 = bundle.committed_bundle()
        self.assertIn(sha256, README)
        self.assertIn(bundle.bundle_name(version, sha256), README)
        self.assertIn(f'openspec-{version}.json', README)
        self.assertIn(f'`{version}`', README)
        self.assertIn('${XDG_CONFIG_HOME:-$HOME/.config}/openspec-toolchain', README)
        self.assertIn('openspec-toolchain', BUILD_SH)
        self.assertIn(r'%LOCALAPPDATA%\openspec-toolchain', README)
        self.assertIn("Join-Path $env:LOCALAPPDATA 'openspec-toolchain'", BUILD_PS1)
        for path in ('recipes/openspec.x86_64.json', 'recipes/openspec.aarch64.json', 'tests/smoke-openspec.sh',
                     'tools/update-lock.sh', 'tools/bundle.py', 'bundle/package-lock.json',
                     'tests/build_ps1_tests.ps1'):
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())
                self.assertIn(path, README)

    def test_recipes_and_settings_match(self):
        for arch in ('x86_64', 'aarch64'):
            recipe = json.loads((ROOT / 'recipes' / f'openspec.{arch}.json').read_text(encoding='utf-8'))
            node_archive = recipe['sources'][0]['url'].rsplit('/', 1)[1]
            self.assertIn(f'`{node_archive}`', README)
            for variable, item in recipe['env'].items():
                self.assertIn(f"`{variable}={item['value']}`", README)
            for state in recipe['state']:
                self.assertIn(f'`{state}`', README)
        self.assertIn('Node.js `24.24.0`', README)

    def test_printed_commands_match_the_scripts(self):
        self.assertIn('hull-core --hull-toolchain add', BUILD_SH)
        self.assertIn("cd /home/me/kits/openspec-toolchain && hull-core --hull-toolchain add", README)
        self.assertIn("Set-Location -LiteralPath '", BUILD_PS1)
        self.assertIn("Set-Location -LiteralPath 'C:\\Kits\\openspec-toolchain'", README)
        self.assertIn("hull-core --hull-toolchain add 'C:\\Users\\me\\AppData\\Local\\openspec-toolchain\\openspec-2.3.0.json'",
                      README)

    def test_maintainer_gate_and_test_variables_are_documented(self):
        for variable in ('OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1', 'HULL_REFERENCE_DIR', 'OPENSPEC_TOOLCHAIN_TEST_TMPDIR'):
            self.assertIn(variable, README)
        self.assertIn('tools/update-lock.sh <version>', README)

    def test_hull_prerequisite_names_a_product_release(self):
        # Schema 3 recipes need Hull v1.1.0; operators install product releases, not reference tags.
        self.assertIn('**a Hull wrapper at `v1.1.0` or later**', README)
        self.assertNotIn('hull-ref-', README)
        self.assertIn('`hull-opal`', README)


if __name__ == '__main__':
    unittest.main()
