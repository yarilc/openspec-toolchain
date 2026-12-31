"""Checks that README.md matches build.sh, build.ps1, the recipes and the tools."""

import json
import re
import unittest

from kit_support import ROOT, bundle

README = (ROOT / 'README.md').read_text(encoding='utf-8')
BUILD_SH = (ROOT / 'build.sh').read_text(encoding='utf-8')
BUILD_PS1 = (ROOT / 'build.ps1').read_text(encoding='utf-8')
KIT = 'openspec-toolchain'
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
MAINTAINERS = '\n## Maintainers: working from a clone\n'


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
        for option in set(re.findall(r'`(--[a-z][a-z-]+)', README)) - {'--hull-toolchain', '--hull-setup', '--hull-install'}:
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
        self.assertIn(f"cd /home/me/kits/{KIT}-v{VERSION} && hull-core --hull-toolchain add", README)
        self.assertIn("Set-Location -LiteralPath '", BUILD_PS1)
        self.assertIn(f"Set-Location -LiteralPath 'C:\\Kits\\{KIT}-v{VERSION}'", README)
        self.assertIn("hull-core --hull-toolchain add 'C:\\Users\\me\\AppData\\Local\\openspec-toolchain\\openspec-2.4.1.json'",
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

    def test_bundle_count_and_architecture_status_match_the_lockfile_and_smoke_record(self):
        lock = json.loads((ROOT / 'bundle' / 'package-lock.json').read_text(encoding='utf-8'))
        packages = lock['packages']
        dependencies = [name for name in packages if name and name != 'node_modules/@fission-ai/openspec']
        self.assertIn(f'{len(dependencies)} npm dependencies', README)
        smoke = json.loads((ROOT / 'release-smoke.json').read_text(encoding='utf-8'))
        rows = README.splitlines()
        for run in smoke['runs']:
            arch = run['arch']
            row = next((line for line in rows if line.startswith(f'| `{arch}`')), '')
            self.assertTrue(row.endswith('| Pinned; verified end to end |'), row or arch)
        self.assertNotIn('Mirror smoke tests', README)

    def test_readme_installs_the_release_of_version(self):
        operator, heading, maintainers = README.partition(MAINTAINERS)
        self.assertTrue(heading, 'missing maintainer section')
        for repo_only in ('git clone', 'git pull', 'tests/', 'tests\\', 'unittest', 'this checkout', 'update-lock'):
            with self.subTest(repo_only=repo_only):
                self.assertNotIn(repo_only, operator)
        self.assertIn(f'git clone https://github.com/yarilc/{KIT}.git', maintainers)
        self.assertIn('git pull', maintainers)
        for kept in ('## Old bundles', '### Managing the toolchain'):
            self.assertIn(kept, operator)
        for kept in ('### Session smoke test', '### Updating OpenSpec', '### Release steps'):
            self.assertIn(kept, maintainers)
        download = f'https://github.com/yarilc/{KIT}/releases/download/v{VERSION}/'
        attestation = f'--signer-workflow yarilc/{KIT}/.github/workflows/release.yml'
        sections = {
            '### Linux and WSL2': (f'{download}{KIT}-v{VERSION}.tar.gz', f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | sha256sum -c -",
                                   f'tar -xzf {KIT}-v{VERSION}.tar.gz', f'cd ~/kits/{KIT}-v{VERSION}'),
            '### Windows (Podman Machine)': (f'{download}{KIT}-v{VERSION}.zip', 'Get-FileHash', 'Unblock-File',
                                             f'Expand-Archive -LiteralPath {KIT}-v{VERSION}.zip -DestinationPath C:\\Kits',
                                             f'Set-Location -LiteralPath C:\\Kits\\{KIT}-v{VERSION}'),
            '### macOS (Apple Silicon Podman Machine)': (f'{download}{KIT}-v{VERSION}.tar.gz',
                                                         f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | shasum -a 256 -c -",
                                                         f'cd ~/kits/{KIT}-v{VERSION}'),
        }
        starts = {title: operator.index(title + '\n') for title in sections}
        for title, start in starts.items():
            end = min([operator.index('\n## ', start)] + [other for other in starts.values() if other > start])
            section = operator[start:end]
            for expected in ('#### Install from a release', f'{download}SHA256SUMS', 'gh attestation verify',
                             attestation, *sections[title]):
                with self.subTest(section=title, expected=expected):
                    self.assertIn(expected, section)
        for expected in ('does not prove where the archive came from', '## Upgrading and rolling back',
                         'hull-core --hull-toolchain verify openspec'):
            with self.subTest(expected=expected):
                self.assertIn(expected, operator)


if __name__ == '__main__':
    unittest.main()
