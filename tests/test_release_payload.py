"""The release archive must hold every kit file the build scripts load."""
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
PACKAGER = KIT / '.github' / 'scripts' / 'package_kit.py'
BUILD_FILES = ('build.sh', 'build.ps1', 'tools/bundle.py', 'bundle/package-lock.json', 'bundle/package.json',
               'recipes/openspec.x86_64.json', 'recipes/openspec.aarch64.json')


class ReleasePayloadTests(unittest.TestCase):
    def test_archive_holds_the_build_files(self):
        version = (KIT / 'VERSION').read_text(encoding='ascii').strip()
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, '-I', str(PACKAGER), '--root', str(KIT), '--output-dir', out],
                           check=True, capture_output=True)
            prefix = f'openspec-toolchain-v{version}/'
            with tarfile.open(Path(out) / f'openspec-toolchain-v{version}.tar.gz') as archive:
                names = set(archive.getnames())
        missing = [rel for rel in BUILD_FILES if prefix + rel not in names]
        self.assertEqual(missing, [], 'release archive misses build files')


if __name__ == '__main__':
    unittest.main()
