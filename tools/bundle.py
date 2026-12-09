"""Assemble the OpenSpec toolchain bundle from the committed npm lockfile.

The bundle is one uncompressed, deterministic tar archive holding every
lockfile package under lib/openspec/<lockfile path> and the launcher
bin/openspec. It is built without npm, Node.js or Podman: each package tarball
is downloaded over HTTPS, checked against its sha512 integrity value and read
in memory; no package script runs and nothing is extracted to disk.

Standard library only, Python 3.9 or later.

Usage:
  python3 -I tools/bundle.py assemble --output FILE [--no-verify] [--lockfile FILE] [--ca-bundle FILE]
  python3 -I tools/bundle.py install --dest-dir DIR [--ca-bundle FILE]
  python3 -I tools/bundle.py compare BUNDLE NPM_PROJECT_DIR
  python3 -I tools/bundle.py expected

assemble  writes the bundle to FILE after comparing its SHA-256 with the
          value committed in the recipes (--no-verify skips the comparison,
          for tools/update-lock.sh only).
install   installs the bundle into DIR as openspec-<version>-bundle-<sha12>.tar
          (design D5) and prints one JSON object with its path.
compare   compares the bundle's lib/openspec tree with an npm project tree
          (maintainer procedure, design D8).
expected  prints the version and the committed bundle SHA-256.
"""

import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import ssl
import stat
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request

KIT = Path(__file__).resolve().parents[1]
LOCKFILE = KIT / 'bundle' / 'package-lock.json'
LAUNCHER = KIT / 'bundle' / 'openspec'
RECIPES = (KIT / 'recipes' / 'openspec.x86_64.json', KIT / 'recipes' / 'openspec.aarch64.json')

PACKAGE = '@fission-ai/openspec'
TOOLCHAIN = 'openspec'
BUNDLE_PLACEHOLDER = '/openspec-toolchain/bundle.tar'
REGISTRY_HOST = 'registry.npmjs.org'
REGISTRY_PREFIX = 'https://registry.npmjs.org/'
# Test-only: serve the registry URLs from another HTTPS base (a local fixture
# registry). Integrity values and the bundle SHA-256 are still verified.
TEST_REGISTRY_ENV = 'OPENSPEC_TOOLCHAIN_TEST_REGISTRY'
BUNDLE_ROOT = 'lib/openspec'
LAUNCHER_PATH = 'bin/openspec'

DOWNLOAD_TIMEOUT = 60
TARBALL_LIMIT = 64 << 20
BUNDLE_LIMIT = 512 << 20
BLOCK = 512
RECORD = 10240
FORBIDDEN_FLAGS = ('optional', 'devOptional', 'dev', 'peer', 'link', 'inBundle', 'hasInstallScript')
PLATFORM_KEYS = ('os', 'cpu', 'libc')
NAME_PART = r'[a-z0-9~-][a-z0-9._~-]*'
PACKAGE_NAME = rf'(?:@{NAME_PART}/)?{NAME_PART}'
LOCK_PATH = re.compile(rf'node_modules/{PACKAGE_NAME}(?:/node_modules/{PACKAGE_NAME})*')
SHA256_HEX = re.compile(r'[0-9a-f]{64}')


class BundleError(Exception):
    """A failure the operator or maintainer must see, already worded."""


# ---------------------------------------------------------------------------
# Lockfile (design D1)


def parse_integrity(value):
    """The 64-byte digest of a single sha512 integrity value, or None."""
    if not isinstance(value, str) or not value.startswith('sha512-') or ' ' in value.strip():
        return None
    try:
        digest = base64.b64decode(value[len('sha512-'):].strip(), validate=True)
    except ValueError:
        return None
    return digest if len(digest) == 64 else None


def registry_url(value):
    """True when value is a plain https://registry.npmjs.org/ tarball URL."""
    if not isinstance(value, str) or not value.startswith(REGISTRY_PREFIX):
        return False
    parts = urllib.parse.urlsplit(value)
    return (parts.scheme == 'https' and parts.netloc == REGISTRY_HOST and not parts.query
            and not parts.fragment and parts.path.endswith('.tgz') and '..' not in parts.path.split('/'))


def read_lockfile(path):
    """Validate the lockfile and return its packages sorted by lockfile path.

    Each item is a dict with path, version, url and sha512 (raw digest). Every
    unsupported entry stops here, before any download.
    """
    try:
        lock = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise BundleError(f'cannot read lockfile {path}: {error}') from None
    if not isinstance(lock, dict) or lock.get('lockfileVersion') != 3 or not isinstance(lock.get('packages'), dict):
        raise BundleError(f'{path} is not an npm lockfile version 3')
    packages = []
    for key, entry in sorted(lock['packages'].items()):
        if key == '':
            continue
        label = key[len('node_modules/'):] if key.startswith('node_modules/') else key

        def fail(reason, label=label):
            raise BundleError(f'unsupported lockfile entry {label}: {reason}')
        if not isinstance(entry, dict):
            fail('the entry is not an object')
        if not LOCK_PATH.fullmatch(key):
            fail('the lockfile path is not a plain node_modules package path')
        for flag in FORBIDDEN_FLAGS:
            if entry.get(flag):
                fail('install scripts are not supported' if flag == 'hasInstallScript'
                     else f'{flag} packages are not supported')
        for field in PLATFORM_KEYS:
            if field in entry:
                fail(f'platform-specific packages ({field}) are not supported')
        url = entry.get('resolved')
        if not registry_url(url):
            fail(f'the tarball must come from {REGISTRY_PREFIX} over HTTPS, not {url!r}')
        digest = parse_integrity(entry.get('integrity'))
        if digest is None:
            fail('it needs one sha512 integrity value')
        version = entry.get('version')
        if not isinstance(version, str) or not version:
            fail('it has no version')
        packages.append({'path': key, 'label': label, 'version': version, 'url': url, 'sha512': digest})
    if not packages:
        raise BundleError(f'{path} lists no packages')
    return packages


# ---------------------------------------------------------------------------
# Downloads (design D10)


class HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise BundleError(f'refused the redirect of {req.full_url} to a URL that is not https: {newurl}')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def tls_context(ca_bundle=None):
    if ca_bundle is None:
        return ssl.create_default_context()
    try:
        return ssl.create_default_context(cafile=str(ca_bundle))
    except (OSError, ssl.SSLError) as error:
        raise BundleError(f'cannot load the CA bundle {ca_bundle}: {error}') from None


def download_url(url):
    """The URL to fetch; the test-only override replaces the registry prefix."""
    base = os.environ.get(TEST_REGISTRY_ENV, '')
    if not base:
        return url
    if not base.startswith('https://') or not base.endswith('/'):
        raise BundleError(f'{TEST_REGISTRY_ENV} must be an https:// URL ending in /')
    return base + url[len(REGISTRY_PREFIX):]


def fetch(package, opener):
    """Download one tarball into memory and verify its sha512 before use."""
    url = download_url(package['url'])
    label = f"{package['label']} {package['version']}"
    try:
        request = urllib.request.Request(url, headers={'User-Agent': 'openspec-toolchain'})
        with opener.open(request, timeout=DOWNLOAD_TIMEOUT) as response:
            if response.status != 200:
                raise BundleError(f'cannot download {label} from {url}: HTTP status {response.status}')
            data = response.read(TARBALL_LIMIT + 1)
    except BundleError:
        raise
    except (OSError, ValueError) as error:
        reason = getattr(error, 'reason', error)
        hint = ''
        if isinstance(reason, ssl.SSLCertVerificationError):
            hint = '; on a network that re-signs TLS, pass the CA bundle that verifies it (--ca-bundle)'
        raise BundleError(f'cannot download {label} from {url}: {reason}{hint}') from None
    if len(data) > TARBALL_LIMIT:
        raise BundleError(f'cannot download {label}: larger than {TARBALL_LIMIT} bytes')
    if hashlib.sha512(data).digest() != package['sha512']:
        raise BundleError(f'integrity mismatch for {label}: the downloaded tarball does not match the lockfile sha512')
    return data


def build_opener(ca_bundle=None):
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context(ca_bundle)),
                                       HttpsOnlyRedirects())


# ---------------------------------------------------------------------------
# Package mapping (design D2)


def package_files(package, data):
    """The regular files of one verified tarball as {bundle path: (content, executable)}."""
    label = f"{package['label']} {package['version']}"
    files = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:*') as archive:
            for member in archive:
                name = member.name
                parts = name.split('/')
                if name.startswith('/') or '..' in parts:
                    raise BundleError(f'unsafe entry in {label}: {name!r} is absolute or contains ..')
                if member.issym() or member.islnk():
                    raise BundleError(f'unsafe entry in {label}: {name!r} is a link')
                if member.isdir():
                    continue
                if not member.isreg():
                    raise BundleError(f'unsafe entry in {label}: {name!r} is a device or special file')
                parts = [part for part in parts if part not in ('', '.')]
                if len(parts) < 2:
                    # npm strips the top directory; a file at the top level has no place.
                    continue
                relative = '/'.join(parts[1:])
                try:
                    relative.encode('utf-8')
                except UnicodeEncodeError:
                    raise BundleError(f'unsafe entry in {label}: {name!r} is not valid UTF-8') from None
                target = f"{BUNDLE_ROOT}/{package['path']}/{relative}"
                if target in files:
                    raise BundleError(f'unsafe entry in {label}: {name!r} appears twice')
                handle = archive.extractfile(member)
                content = handle.read() if handle is not None else b''
                files[target] = (content, bool(member.mode & 0o111))
    except tarfile.TarError as error:
        raise BundleError(f'cannot read the tarball of {label}: {error}') from None
    return files


# ---------------------------------------------------------------------------
# Deterministic tar writer (design D3)


def octal(value, width):
    return (('%0' + str(width - 1) + 'o') % value).encode('ascii') + b'\0'


def header(name, size, mode, typeflag):
    raw = bytearray(BLOCK)

    def put(offset, value):
        raw[offset:offset + len(value)] = value
    put(0, name)
    put(100, octal(mode, 8))
    put(108, octal(0, 8))
    put(116, octal(0, 8))
    put(124, octal(size, 12))
    put(136, octal(0, 12))
    put(148, b' ' * 8)
    put(156, typeflag)
    put(257, b'ustar\x0000')
    put(329, octal(0, 8))
    put(337, octal(0, 8))
    put(148, ('%06o' % sum(raw)).encode('ascii') + b'\0 ')
    return bytes(raw)


def padded(data):
    return data + b'\0' * (-len(data) % BLOCK)


def truncated(name):
    """The first 100 bytes of name, cut at a UTF-8 character boundary."""
    cut = name[:100]
    while cut and (cut[-1] & 0xC0) == 0x80:
        cut = cut[:-1]
    if cut and cut[-1] >= 0xC0:
        cut = cut[:-1]
    return cut


def pax_record(keyword, value):
    payload = f' {keyword}='.encode('utf-8') + value + b'\n'
    length = len(payload) + 1
    while len(str(length).encode('ascii')) + len(payload) != length:
        length = len(str(length).encode('ascii')) + len(payload)
    return str(length).encode('ascii') + payload


def entry(path, data, mode, typeflag):
    name = path.encode('utf-8') + (b'/' if typeflag == b'5' else b'')
    out = b''
    if len(name) > 100:
        record = pax_record('path', name)
        out += header(b'././@PaxHeader', len(record), 0o644, b'x') + padded(record)
        name = truncated(name)
    return out + header(name, len(data), mode, typeflag) + padded(data)


def write_tar(files):
    """One deterministic uncompressed tar of {path: (content, executable)}.

    Directories are synthesized from the file paths. Entries are sorted by
    their UTF-8 path bytes, so each directory comes before its contents.
    """
    directories = set()
    for path in files:
        parts = path.split('/')
        for index in range(1, len(parts)):
            directories.add('/'.join(parts[:index]))
    clash = sorted(directories & set(files))
    if clash:
        raise BundleError(f'bundle path {clash[0]} is both a file and a directory')
    items = [(path.encode('utf-8'), path, None) for path in directories]
    items += [(path.encode('utf-8'), path, value) for path, value in files.items()]
    items.sort(key=lambda item: item[0])
    out = io.BytesIO()
    for _key, path, value in items:
        if value is None:
            out.write(entry(path, b'', 0o755, b'5'))
        else:
            content, executable = value
            out.write(entry(path, content, 0o755 if executable else 0o644, b'0'))
    out.write(b'\0' * (2 * BLOCK))
    size = out.tell()
    out.write(b'\0' * (-size % RECORD))
    return out.getvalue()


# ---------------------------------------------------------------------------
# Assembly


def committed_bundle():
    """The (version, SHA-256) that both committed recipes name for the bundle."""
    values = set()
    for recipe_path in RECIPES:
        try:
            recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError, ValueError) as error:
            raise BundleError(f'cannot read {recipe_path}: {error}') from None
        sources = [source for source in recipe.get('sources', [])
                   if isinstance(source, dict) and source.get('archive') == BUNDLE_PLACEHOLDER]
        if len(sources) != 1 or not SHA256_HEX.fullmatch(str(sources[0].get('sha256', ''))):
            raise BundleError(f'{recipe_path} has no bundle source with archive {BUNDLE_PLACEHOLDER} and a SHA-256')
        values.add((recipe.get('version'), sources[0]['sha256']))
    if len(values) != 1:
        raise BundleError('the committed recipes name different bundle versions or SHA-256 values')
    return values.pop()


def assemble(lockfile=LOCKFILE, launcher=LAUNCHER, ca_bundle=None, version=None, progress=None):
    """Download, verify and pack the bundle; returns its bytes."""
    packages = read_lockfile(lockfile)
    main = [package for package in packages if package['path'] == 'node_modules/' + PACKAGE]
    if not main:
        raise BundleError(f'the lockfile does not list {PACKAGE}')
    if version is not None and main[0]['version'] != version:
        raise BundleError(f"the lockfile pins {PACKAGE} {main[0]['version']}, the recipes {version}")
    try:
        launcher_bytes = Path(launcher).read_bytes()
    except OSError as error:
        raise BundleError(f'cannot read the launcher {launcher}: {error}') from None
    opener = build_opener(ca_bundle)
    files = {LAUNCHER_PATH: (launcher_bytes, True)}
    for package in packages:
        if progress:
            progress(f"Downloading {package['label']} {package['version']}")
        for path, value in package_files(package, fetch(package, opener)).items():
            if path in files:
                raise BundleError(f"{package['label']} {package['version']} adds {path}, which another package already provides")
            files[path] = value
    data = write_tar(files)
    if len(data) > BUNDLE_LIMIT:
        raise BundleError(f'the bundle is larger than {BUNDLE_LIMIT} bytes')
    return data


def verify(data, expected):
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise BundleError(f'the assembled bundle has SHA-256 {actual}, but the recipes name {expected}; '
                          'nothing was written')
    return actual


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def write_new(path, data):
    """Write data to path through a temporary name; never replace an existing file."""
    directory = path.parent
    descriptor, temporary = tempfile.mkstemp(prefix='.openspec-bundle-', dir=str(directory))
    try:
        with os.fdopen(descriptor, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o644)
        if hashlib.sha256(Path(temporary).read_bytes()).hexdigest() != hashlib.sha256(data).hexdigest():
            raise BundleError(f'the bundle written to {temporary} does not read back intact')
        try:
            os.link(temporary, str(path))
        except FileExistsError:
            raise BundleError(f'{path} appeared while the bundle was written; run the build again') from None
    finally:
        try:
            os.unlink(temporary)
        except OSError:
            pass


def bundle_name(version, sha256):
    return f'{TOOLCHAIN}-{version}-bundle-{sha256[:12]}.tar'


def install(dest_dir, ca_bundle=None, progress=None):
    """Install the bundle into dest_dir (design D5); returns (path, sha256, reused)."""
    version, expected = committed_bundle()
    target = Path(dest_dir) / bundle_name(version, expected)
    if os.path.lexists(target):
        if target.is_symlink() or not target.is_file():
            raise BundleError(f'{target} exists and is not a regular file; delete it and run the build again')
        actual = file_sha256(target)
        if actual != expected:
            raise BundleError(f'the installed bundle {target} has SHA-256 {actual}, not {expected}; '
                              'delete it and run the build again')
        return target, expected, True
    data = assemble(ca_bundle=ca_bundle, version=version, progress=progress)
    verify(data, expected)
    write_new(target, data)
    return target, expected, False


# ---------------------------------------------------------------------------
# Tree comparison for the maintainer procedure (design D8)


def bundle_tree(path):
    tree = {}
    with tarfile.open(path, 'r:') as archive:
        for member in archive:
            if member.isreg() and member.name.startswith(BUNDLE_ROOT + '/'):
                handle = archive.extractfile(member)
                tree[member.name[len(BUNDLE_ROOT) + 1:]] = (hashlib.sha256(handle.read()).hexdigest(),
                                                            bool(member.mode & 0o111))
    return tree


def npm_tree(project):
    tree = {}
    root = Path(project)
    for directory, _dirs, names in os.walk(root / 'node_modules'):
        for name in names:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if relative == 'node_modules/.package-lock.json':
                continue
            info = os.lstat(path)
            if not stat.S_ISREG(info.st_mode):
                tree[relative] = ('not a regular file', False)
                continue
            tree[relative] = (file_sha256(path), bool(info.st_mode & 0o111))
    return tree


def compare(bundle, project):
    """The sorted paths that differ between the bundle and the npm project tree."""
    ours, theirs = bundle_tree(bundle), npm_tree(project)
    return sorted(path for path in set(ours) | set(theirs) if ours.get(path) != theirs.get(path))


# ---------------------------------------------------------------------------
# Command line


def main(argv=None):
    parser = argparse.ArgumentParser(prog='bundle.py', description='Assemble the OpenSpec toolchain bundle.')
    commands = parser.add_subparsers(dest='command', required=True)
    assemble_cmd = commands.add_parser('assemble')
    assemble_cmd.add_argument('--output', required=True)
    assemble_cmd.add_argument('--no-verify', action='store_true')
    assemble_cmd.add_argument('--lockfile', default=str(LOCKFILE))
    assemble_cmd.add_argument('--ca-bundle')
    install_cmd = commands.add_parser('install')
    install_cmd.add_argument('--dest-dir', required=True)
    install_cmd.add_argument('--ca-bundle')
    compare_cmd = commands.add_parser('compare')
    compare_cmd.add_argument('bundle')
    compare_cmd.add_argument('project')
    commands.add_parser('expected')
    args = parser.parse_args(argv)

    def progress(message):
        print(message, file=sys.stderr, flush=True)
    try:
        if args.command == 'expected':
            version, sha256 = committed_bundle()
            print(json.dumps({'version': version, 'sha256': sha256, 'name': bundle_name(version, sha256)}))
        elif args.command == 'assemble':
            output = Path(args.output)
            if os.path.lexists(output):
                raise BundleError(f'{output} already exists')
            if args.no_verify:
                data = assemble(lockfile=args.lockfile, ca_bundle=args.ca_bundle, progress=progress)
                sha256 = hashlib.sha256(data).hexdigest()
            else:
                version, expected = committed_bundle()
                data = assemble(lockfile=args.lockfile, ca_bundle=args.ca_bundle, version=version,
                                progress=progress)
                sha256 = verify(data, expected)
            write_new(output.resolve(), data)
            print(sha256)
        elif args.command == 'install':
            path, sha256, reused = install(args.dest_dir, ca_bundle=args.ca_bundle, progress=progress)
            print(json.dumps({'bundle': str(path), 'sha256': sha256, 'reused': reused}))
        else:
            differences = compare(args.bundle, args.project)
            for path in differences:
                print(f'differs: {path}')
            if differences:
                raise BundleError(f'{len(differences)} paths differ between the bundle and the npm tree')
            print('The bundle tree matches the npm tree.')
    except BundleError as error:
        print(f'bundle.py: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
