"""The release archive must hold every kit file the build scripts load."""
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
import zipfile

KIT = Path(__file__).resolve().parents[1]
PACKAGER = KIT / '.github' / 'scripts' / 'package_kit.py'
BUILD_FILES = ('build.sh', 'build.ps1', 'tools/bundle.py', 'bundle/package-lock.json', 'bundle/package.json',
               'recipes/openspec.x86_64.json', 'recipes/openspec.aarch64.json')
REPOSITORY_RECORDS = ('AGENTS.md', 'CLAUDE.md', 'docs/validation.md', 'release-smoke.json')


class ReleasePayloadTests(unittest.TestCase):
    def test_both_archives_hold_build_inputs_and_exclude_repository_records(self):
        version = (KIT / 'VERSION').read_text(encoding='ascii').strip()
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, '-I', str(PACKAGER), '--root', str(KIT), '--output-dir', out],
                           check=True, capture_output=True)
            prefix = f'openspec-toolchain-v{version}/'
            with tarfile.open(Path(out) / f'openspec-toolchain-v{version}.tar.gz') as archive:
                tar_names = set(archive.getnames())
            with zipfile.ZipFile(Path(out) / f'openspec-toolchain-v{version}.zip') as archive:
                zip_names = set(archive.namelist())
        self.assertEqual(tar_names, zip_names)
        for kind, names in (('tar', tar_names), ('ZIP', zip_names)):
            with self.subTest(format=kind):
                missing = [rel for rel in BUILD_FILES if prefix + rel not in names]
                forbidden = [rel for rel in REPOSITORY_RECORDS if prefix + rel in names]
                self.assertEqual(missing, [], 'release archive misses build files')
                self.assertEqual(forbidden, [], 'release archive includes repository records')


if __name__ == '__main__':
    unittest.main()
