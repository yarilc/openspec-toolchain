"""Unit tests for the bundle assembler tools/bundle.py (openspec-bundle)."""

import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import unittest
import unittest.mock

import kit_support
from kit_support import (CA_PEM, ROOT, Registry, bundle, fixture_kit, fixture_lock, fixture_packages, lock_entry,
                         lockfile, make_tgz, private_dir, registry_env)

LOCK = ROOT / 'bundle' / 'package-lock.json'


def write_lock(testcase, data):
    path = private_dir(testcase) / 'package-lock.json'
    path.write_text(json.dumps(data))
    return path


class CommittedLockfileTests(unittest.TestCase):
    def test_lockfile_pins_openspec_with_registry_tarballs(self):
        lock = json.loads(LOCK.read_text(encoding='utf-8'))
        self.assertEqual(lock['lockfileVersion'], 3)
        self.assertEqual(lock['packages']['node_modules/@fission-ai/openspec']['version'], '2.3.0')
        packages = {key: value for key, value in lock['packages'].items() if key}
        self.assertEqual(len(packages), 66)
        for key, value in packages.items():
            with self.subTest(package=key):
                self.assertTrue(value['resolved'].startswith('https://registry.npmjs.org/'))
                self.assertTrue(value['integrity'].startswith('sha512-'))
                self.assertNotIn('dev', value)
        self.assertEqual(len(bundle.read_lockfile(LOCK)), 66)

    def test_package_json_pins_the_same_version(self):
        package = json.loads((ROOT / 'bundle' / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(package['dependencies'], {'@fission-ai/openspec': '2.3.0'})
        self.assertTrue(package['private'])


class LockfileReaderTests(unittest.TestCase):
    def setUp(self):
        self.data = make_tgz({'package.json': b'{}'})

    def entry(self, **extra):
        return lock_entry('left-pad', '1.3.0', self.data, **extra)

    def assert_refused(self, entry, *words, key='node_modules/left-pad'):
        path = write_lock(self, lockfile({key: entry}))
        with self.assertRaises(bundle.BundleError) as raised:
            bundle.read_lockfile(path)
        message = str(raised.exception)
        self.assertIn('left-pad', message)
        for word in words:
            self.assertIn(word, message)

    def test_plain_registry_package_is_accepted(self):
        path = write_lock(self, lockfile({'node_modules/left-pad': self.entry()}))
        [package] = bundle.read_lockfile(path)
        self.assertEqual(package['label'], 'left-pad')
        self.assertEqual(package['sha512'], hashlib.sha512(self.data).digest())

    def test_platform_entries_are_refused(self):
        for field in ('os', 'cpu', 'libc'):
            with self.subTest(field=field):
                self.assert_refused(self.entry(**{field: ['linux']}), 'platform-specific', field)

    def test_optional_development_peer_and_link_entries_are_refused(self):
        for flag in ('optional', 'devOptional', 'dev', 'peer', 'link', 'inBundle'):
            with self.subTest(flag=flag):
                self.assert_refused(self.entry(**{flag: True}), flag)

    def test_install_scripts_are_refused(self):
        self.assert_refused(self.entry(hasInstallScript=True), 'install scripts')

    def test_missing_or_weak_integrity_is_refused(self):
        sha1 = 'sha1-' + 'A' * 27 + '='
        for value in (None, sha1, 'sha512-not base64!', 'sha512-AAAA', self.entry()['integrity'] + ' ' + sha1):
            with self.subTest(integrity=value):
                entry = self.entry()
                if value is None:
                    del entry['integrity']
                else:
                    entry['integrity'] = value
                self.assert_refused(entry, 'sha512')

    def test_foreign_or_plain_http_tarballs_are_refused(self):
        for url in ('http://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz',
                    'https://registry.example.com/left-pad/-/left-pad-1.3.0.tgz',
                    'https://registry.npmjs.org.example.com/left-pad-1.3.0.tgz',
                    'https://user@registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz',
                    'https://registry.npmjs.org:8443/left-pad/-/left-pad-1.3.0.tgz',
                    'git+https://github.com/x/left-pad.git',
                    'file:../left-pad'):
            with self.subTest(url=url):
                self.assert_refused(self.entry(resolved=url), 'registry.npmjs.org')

    def test_non_package_lockfile_paths_are_refused(self):
        for key in ('node_modules/left-pad/../x', 'node_modules/left-pad/lib', 'lib/left-pad'):
            with self.subTest(key=key):
                self.assert_refused(self.entry(), 'lockfile path', key=key)

    def test_other_lockfile_versions_are_refused(self):
        data = lockfile({'node_modules/left-pad': self.entry()})
        data['lockfileVersion'] = 2
        with self.assertRaisesRegex(bundle.BundleError, 'version 3'):
            bundle.read_lockfile(write_lock(self, data))


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.addCleanup(self.registry.close)
        self.data = make_tgz({'package.json': b'{}'})
        self.package = {'label': 'left-pad', 'version': '1.3.0',
                        'url': 'https://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz',
                        'sha512': hashlib.sha512(self.data).digest()}
        self.path = '/left-pad/-/left-pad-1.3.0.tgz'
        self.env = registry_env(self.registry)

    def fetch(self, ca_bundle=CA_PEM):
        with unittest.mock.patch.dict(os.environ, self.env, clear=True):
            return bundle.fetch(self.package, bundle.build_opener(ca_bundle))

    def test_verified_download_with_ca_bundle(self):
        self.registry.routes[self.path] = (200, {}, self.data)
        self.assertEqual(self.fetch(), self.data)

    def test_untrusted_certificate_fails_without_ca_bundle(self):
        self.registry.routes[self.path] = (200, {}, self.data)
        with self.assertRaisesRegex(bundle.BundleError, r'left-pad 1\.3\.0.*--ca-bundle'):
            self.fetch(ca_bundle=None)

    def test_integrity_mismatch_names_the_package(self):
        self.registry.routes[self.path] = (200, {}, self.data + b'x')
        with self.assertRaisesRegex(bundle.BundleError, r'integrity mismatch for left-pad 1\.3\.0'):
            self.fetch()

    def test_https_redirect_is_followed(self):
        self.registry.routes['/moved.tgz'] = (200, {}, self.data)
        self.registry.routes[self.path] = (302, {'Location': self.registry.base + 'moved.tgz'}, b'')
        self.assertEqual(self.fetch(), self.data)

    def test_redirect_to_http_is_refused(self):
        self.registry.routes[self.path] = (302, {'Location': f'http://127.0.0.1:{self.registry.port}/x.tgz'}, b'')
        with self.assertRaisesRegex(bundle.BundleError, 'not https'):
            self.fetch()
        self.assertEqual(self.registry.requests, [self.path])

    def test_http_error_names_the_package(self):
        with self.assertRaisesRegex(bundle.BundleError, r'cannot download left-pad 1\.3\.0'):
            self.fetch()

    def test_test_registry_override_must_be_https(self):
        self.env[bundle.TEST_REGISTRY_ENV] = f'http://127.0.0.1:{self.registry.port}/'
        with self.assertRaisesRegex(bundle.BundleError, 'https'):
            self.fetch()


class MappingTests(unittest.TestCase):
    def map(self, data, path='node_modules/left-pad'):
        return bundle.package_files({'path': path, 'label': 'left-pad', 'version': '1.3.0'}, data)

    def test_files_land_below_the_lockfile_path(self):
        files = self.map(make_tgz({'package.json': b'{}', 'bin/cli.js': (b'x', 0o700), 'lib/a.js': (b'a', 0o664)}))
        self.assertEqual(files, {
            'lib/openspec/node_modules/left-pad/package.json': (b'{}', False),
            'lib/openspec/node_modules/left-pad/bin/cli.js': (b'x', True),
            'lib/openspec/node_modules/left-pad/lib/a.js': (b'a', False),
        })

    def test_nested_node_modules_path(self):
        files = self.map(make_tgz({'index.js': b'1'}), path='node_modules/ora/node_modules/chalk')
        self.assertEqual(list(files), ['lib/openspec/node_modules/ora/node_modules/chalk/index.js'])

    def test_top_directory_other_than_package_is_stripped(self):
        files = self.map(make_tgz({'index.js': b'1'}, top='left-pad-1.3.0'))
        self.assertEqual(list(files), ['lib/openspec/node_modules/left-pad/index.js'])

    def test_directory_entries_and_top_level_files_are_skipped(self):
        directory = tarfile.TarInfo('package/lib')
        directory.type = tarfile.DIRTYPE
        top_file = tarfile.TarInfo('README')
        files = self.map(make_tgz({'lib/a.js': b'a'}, extra=[directory, top_file]))
        self.assertEqual(list(files), ['lib/openspec/node_modules/left-pad/lib/a.js'])

    def unsafe(self, info, word):
        with self.assertRaises(bundle.BundleError) as raised:
            self.map(make_tgz({'package.json': b'{}'}, extra=[info]))
        self.assertIn('left-pad 1.3.0', str(raised.exception))
        self.assertIn(word, str(raised.exception))

    def test_unsafe_entries_are_refused(self):
        absolute = tarfile.TarInfo('/etc/passwd')
        parent = tarfile.TarInfo('package/../../x')
        symlink = tarfile.TarInfo('package/link')
        symlink.type, symlink.linkname = tarfile.SYMTYPE, '/etc/passwd'
        hardlink = tarfile.TarInfo('package/hard')
        hardlink.type, hardlink.linkname = tarfile.LNKTYPE, 'package/package.json'
        device = tarfile.TarInfo('package/dev')
        device.type = tarfile.CHRTYPE
        fifo = tarfile.TarInfo('package/fifo')
        fifo.type = tarfile.FIFOTYPE
        duplicate = tarfile.TarInfo('package/package.json')
        for info, word in ((absolute, 'absolute'), (parent, '..'), (symlink, 'link'), (hardlink, 'link'),
                           (device, 'device'), (fifo, 'device'), (duplicate, 'twice')):
            with self.subTest(entry=info.name, type=info.type):
                self.unsafe(info, word)


class TarWriterTests(unittest.TestCase):
    FILES = {
        'bin/openspec': (b'#!/bin/sh\n', True),
        'lib/openspec/node_modules/a/package.json': (b'{}', False),
        'lib/openspec/node_modules/a-b/index.js': (b'ab', False),
        'lib/openspec/node_modules/' + 'deep/' * 30 + 'file.js': (b'deep', True),
        'lib/openspec/node_modules/ünïcode/' + 'é' * 60 + '.js': (b'u', False),
    }

    def test_same_input_same_bytes_whatever_the_order(self):
        first = bundle.write_tar(dict(self.FILES))
        second = bundle.write_tar(dict(reversed(list(self.FILES.items()))))
        self.assertEqual(first, second)
        self.assertEqual(len(first) % 10240, 0)
        self.assertEqual(first[-1024:], b'\0' * 1024)

    def test_host_modes_and_umask_do_not_matter(self):
        work = private_dir(self)
        tars = []
        for index, (umask, file_mode) in enumerate(((0o022, 0o755), (0o077, 0o700))):
            old = os.umask(umask)
            try:
                tree = work / str(index)
                tree.mkdir()
                script = tree / 'cli.js'
                script.write_bytes(b'x')
                script.chmod(file_mode)
            finally:
                os.umask(old)
            executable = bool(os.stat(script).st_mode & 0o111)
            tars.append(bundle.write_tar({'lib/cli.js': (script.read_bytes(), executable)}))
        self.assertEqual(tars[0], tars[1])

    def test_tarfile_reads_entries_with_normalized_metadata(self):
        data = bundle.write_tar(dict(self.FILES))
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as archive:
            members = archive.getmembers()
            names = [member.name for member in members]
            self.assertEqual(names, sorted(names, key=lambda name: name.encode('utf-8')))
            self.assertEqual(names[:2], ['bin', 'bin/openspec'])
            for member in members:
                self.assertEqual((member.uid, member.gid, member.uname, member.gname, member.mtime),
                                 (0, 0, '', '', 0))
            by_name = {member.name: member for member in members}
            for path, (content, executable) in self.FILES.items():
                with self.subTest(path=path):
                    self.assertEqual(archive.extractfile(by_name[path]).read(), content)
                    self.assertEqual(by_name[path].mode, 0o755 if executable else 0o644)
            self.assertTrue(any(len(name.encode('utf-8')) > 100 for name in names))
            for name in ('lib', 'lib/openspec', 'lib/openspec/node_modules/deep'):
                self.assertTrue(by_name[name].isdir())
                self.assertEqual(by_name[name].mode, 0o755)

    def test_gnu_tar_lists_the_same_entries(self):
        tar = shutil.which('tar')
        if tar is None or b'GNU' not in subprocess.run([tar, '--version'], capture_output=True).stdout:
            self.skipTest('GNU tar is not installed')
        path = private_dir(self) / 'b.tar'
        path.write_bytes(bundle.write_tar(dict(self.FILES)))
        listing = subprocess.run([tar, '-tvf', str(path)], capture_output=True, text=True, check=True,
                                 env=dict(os.environ, LC_ALL='C.UTF-8'))
        names = [line.split(None, 5)[5] for line in listing.stdout.splitlines()]
        with tarfile.open(path) as archive:
            expected = [member.name + ('/' if member.isdir() else '') for member in archive]
        self.assertEqual(names, expected)
        self.assertIn('lib/openspec/node_modules/' + 'deep/' * 30 + 'file.js', names)
        self.assertTrue(all(' 0/0 ' in line and '1970-01-01 00:00' in line for line in listing.stdout.splitlines()))

    def test_file_and_directory_clash_is_refused(self):
        with self.assertRaisesRegex(bundle.BundleError, 'both a file and a directory'):
            bundle.write_tar({'lib/a': (b'', False), 'lib/a/b': (b'', False)})


class LauncherTests(unittest.TestCase):
    def test_launcher_runs_bundled_cli_with_toolchain_node(self):
        root = private_dir(self, executable=True) / 'toolchain'
        (root / 'bin').mkdir(parents=True)
        (root / 'node' / 'bin').mkdir(parents=True)
        launcher = root / 'bin' / 'openspec'
        shutil.copy(ROOT / 'bundle' / 'openspec', launcher)
        launcher.chmod(0o755)
        node = root / 'node' / 'bin' / 'node'
        node.write_text('#!/bin/sh\nfor arg in "$@"; do printf "%s\\n" "$arg"; done\n')
        node.chmod(0o755)
        link = root.parent / 'link-to-openspec'
        link.symlink_to(launcher)
        script = str(root / 'lib/openspec/node_modules/@fission-ai/openspec/bin/openspec.js')
        for command in (launcher, link):
            with self.subTest(command=command.name):
                result = subprocess.run([str(command), 'validate', '--all', 'two words', ''],
                                        capture_output=True, text=True, check=True,
                                        env={'PATH': '/usr/bin:/bin'}, cwd=str(root.parent))
                self.assertEqual(result.stdout.split('\n')[:-1], [script, 'validate', '--all', 'two words', ''])
        self.assertTrue((ROOT / 'bundle' / 'openspec').stat().st_mode & 0o111)

    def test_launcher_is_bin_openspec_in_the_bundle(self):
        data = bundle.write_tar({bundle.LAUNCHER_PATH: ((ROOT / 'bundle' / 'openspec').read_bytes(), True)})
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            member = archive.getmember('bin/openspec')
            self.assertEqual(member.mode, 0o755)


class AssembleCommandTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.addCleanup(self.registry.close)

    def run_bundle(self, kit, *args):
        return subprocess.run([sys.executable, '-I', str(kit / 'tools' / 'bundle.py'), *args],
                              env=registry_env(self.registry), capture_output=True, text=True)

    def test_assemble_verifies_the_committed_sha256(self):
        work, kit = fixture_kit(self, self.registry)
        output = work / 'bundle.tar'
        result = self.run_bundle(kit, 'assemble', '--output', str(output), '--ca-bundle', str(CA_PEM))
        self.assertEqual(result.returncode, 0, result.stderr)
        sha256 = hashlib.sha256(output.read_bytes()).hexdigest()
        self.assertEqual(result.stdout.strip(), sha256)
        with tarfile.open(output) as archive:
            names = archive.getnames()
        self.assertIn('lib/openspec/node_modules/ora/node_modules/chalk/source/index.js', names)
        self.assertIn('lib/openspec/node_modules/@fission-ai/openspec/bin/openspec.js', names)
        self.assertIn('bin/openspec', names)

    def test_sha256_mismatch_reports_both_values_and_writes_nothing(self):
        work, kit = fixture_kit(self, self.registry)
        kit_support.set_bundle_sha256(kit, '0' * 64)
        output = work / 'bundle.tar'
        result = self.run_bundle(kit, 'assemble', '--output', str(output), '--ca-bundle', str(CA_PEM))
        self.assertEqual(result.returncode, 1)
        self.assertIn('0' * 64, result.stderr)
        self.assertRegex(result.stderr, r'SHA-256 [0-9a-f]{64}, but the recipes name')
        self.assertEqual(sorted(path.name for path in work.iterdir()), ['openspec-toolchain'])

    def test_integrity_mismatch_writes_nothing(self):
        packages = fixture_packages()
        work, kit = fixture_kit(self, self.registry, packages)
        name, version, data = packages['node_modules/chalk']
        self.registry.routes['/chalk/-/chalk-5.0.0.tgz'] = (200, {}, data + b'tampered')
        result = self.run_bundle(kit, 'install', '--dest-dir', str(work), '--ca-bundle', str(CA_PEM))
        self.assertEqual(result.returncode, 1)
        self.assertIn('integrity mismatch for chalk 5.0.0', result.stderr)
        self.assertEqual(sorted(path.name for path in work.iterdir()), ['openspec-toolchain'])

    def test_unsupported_entry_stops_before_any_download(self):
        packages = fixture_packages()
        work, kit = fixture_kit(self, self.registry, packages)
        lock = fixture_lock(packages)
        lock['packages']['node_modules/ora']['hasInstallScript'] = True
        (kit / 'bundle' / 'package-lock.json').write_text(json.dumps(lock))
        result = self.run_bundle(kit, 'install', '--dest-dir', str(work), '--ca-bundle', str(CA_PEM))
        self.assertEqual(result.returncode, 1)
        self.assertIn('unsupported lockfile entry ora', result.stderr)
        self.assertEqual(self.registry.requests, [])

    def test_lockfile_version_must_match_the_recipes(self):
        work, kit = fixture_kit(self, self.registry, fixture_packages('2.4.0'))
        result = self.run_bundle(kit, 'install', '--dest-dir', str(work), '--ca-bundle', str(CA_PEM))
        self.assertEqual(result.returncode, 1)
        self.assertIn('pins @fission-ai/openspec 2.4.0, the recipes 2.3.0', result.stderr)

    def test_expected_names_the_bundle_file(self):
        result = subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'bundle.py'), 'expected'],
                                capture_output=True, text=True, check=True)
        expected = json.loads(result.stdout)
        self.assertEqual(expected['version'], '2.3.0')
        self.assertEqual(expected['name'], f"openspec-2.3.0-bundle-{expected['sha256'][:12]}.tar")


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.work = private_dir(self)
        self.tar = self.work / 'b.tar'
        self.tar.write_bytes(bundle.write_tar({
            'bin/openspec': (b'launcher', True),
            'lib/openspec/node_modules/a/index.js': (b'a', False),
            'lib/openspec/node_modules/a/cli.js': (b'c', True),
        }))
        self.project = self.work / 'project'
        modules = self.project / 'node_modules'
        (modules / 'a').mkdir(parents=True)
        (modules / 'a' / 'index.js').write_bytes(b'a')
        (modules / 'a' / 'cli.js').write_bytes(b'c')
        (modules / 'a' / 'cli.js').chmod(0o755)
        (modules / '.package-lock.json').write_text('{}')

    def test_matching_trees(self):
        self.assertEqual(bundle.compare(self.tar, self.project), [])

    def test_content_mode_and_extra_files_differ(self):
        modules = self.project / 'node_modules'
        (modules / 'a' / 'index.js').write_bytes(b'changed')
        (modules / 'a' / 'cli.js').chmod(0o644)
        (modules / 'b.js').write_bytes(b'')
        self.assertEqual(bundle.compare(self.tar, self.project),
                         ['node_modules/a/cli.js', 'node_modules/a/index.js', 'node_modules/b.js'])
        result = subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'bundle.py'), 'compare',
                                 str(self.tar), str(self.project)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('differs: node_modules/b.js', result.stdout)


if __name__ == '__main__':
    unittest.main()
