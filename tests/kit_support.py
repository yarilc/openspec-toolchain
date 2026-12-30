"""Shared helpers for the kit's unit tests: synthetic packages, lockfiles, a
local HTTPS registry with a test CA, and private temporary kit copies."""

import atexit
import base64
import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import shutil
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
TLS = ROOT / 'tests' / 'fixtures' / 'tls'
CA_PEM = TLS / 'ca.pem'
SERVER_PEM = TLS / 'server-bundle.pem'
REGISTRY = 'https://registry.npmjs.org/'
TMPDIR_ENV = 'OPENSPEC_TOOLCHAIN_TEST_TMPDIR'

sys.path.insert(0, str(ROOT / 'tools'))
import bundle  # noqa: E402


def make_tgz(files, top='package', extra=()):
    """A gzip tarball of {relative name: content or (content, mode)} below top/.

    extra holds ready TarInfo objects (links, devices, odd names) with no data.
    """
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w:gz', format=tarfile.PAX_FORMAT) as archive:
        for name, value in files.items():
            content, mode = value if isinstance(value, tuple) else (value, 0o644)
            info = tarfile.TarInfo(f'{top}/{name}' if top else name)
            info.size = len(content)
            info.mode = mode
            archive.addfile(info, io.BytesIO(content))
        for info in extra:
            archive.addfile(info)
    return out.getvalue()


def integrity(data):
    return 'sha512-' + base64.b64encode(hashlib.sha512(data).digest()).decode('ascii')


def package_url(name, version):
    base = name.split('/')[-1]
    return f'{REGISTRY}{name}/-/{base}-{version}.tgz'


def lock_entry(name, version, data, **extra):
    entry = {'version': version, 'resolved': package_url(name, version), 'integrity': integrity(data)}
    entry.update(extra)
    return entry


def lockfile(entries, root_dependencies=None):
    packages = {'': {'name': 'openspec-toolchain-bundle', 'dependencies': root_dependencies or {}}}
    packages.update(entries)
    return {'name': 'openspec-toolchain-bundle', 'lockfileVersion': 3, 'requires': True, 'packages': packages}


def fixture_packages(openspec_version='2.4.1'):
    """A small dependency tree like the real one: {lockfile path: (name, version, tarball)}."""
    return {
        'node_modules/@fission-ai/openspec': ('@fission-ai/openspec', openspec_version, make_tgz({
            'package.json': json.dumps({'name': '@fission-ai/openspec', 'version': openspec_version}).encode(),
            'bin/openspec.js': (b'#!/usr/bin/env node\nconsole.log("fixture");\n', 0o755),
            'dist/index.js': b'export {};\n',
        })),
        'node_modules/chalk': ('chalk', '5.0.0', make_tgz({'package.json': b'{"name":"chalk"}', 'index.js': b'1\n'})),
        'node_modules/ora': ('ora', '8.0.0', make_tgz({'package.json': b'{"name":"ora"}'})),
        'node_modules/ora/node_modules/chalk': ('chalk', '4.1.2', make_tgz(
            {'package.json': b'{"name":"chalk","version":"4.1.2"}', 'source/index.js': b'2\n'}, top='chalk')),
    }


def fixture_lock(packages):
    return lockfile({path: lock_entry(name, version, data) for path, (name, version, data) in packages.items()},
                    {'@fission-ai/openspec': '2.4.1'})


class Registry:
    """A local HTTPS server with the test CA's certificate for 127.0.0.1.

    routes maps a URL path to (status, headers, body). Requests are recorded.
    """

    def __init__(self):
        self.routes = {}
        self.requests = []
        registry = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                registry.requests.append(self.path)
                status, headers, body = registry.routes.get(self.path, (404, {}, b'not found'))
                self.send_response(status)
                for key, value in headers.items():
                    self.send_header(key, value)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(SERVER_PEM))
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        self.port = self.server.server_address[1]
        self.base = f'https://127.0.0.1:{self.port}/'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def add_packages(self, packages):
        for _path, (name, version, data) in packages.items():
            self.routes['/' + package_url(name, version)[len(REGISTRY):]] = (200, {}, data)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


def registry_env(registry, **extra):
    env = dict(os.environ)
    env[bundle.TEST_REGISTRY_ENV] = registry.base
    env.update(extra)
    return env


def path_is_trusted(path):
    """True when path and every existing ancestor pass hull's trusted()."""
    uid = os.getuid()
    resolved = Path(path).resolve(strict=False)
    for candidate in (Path(path), *Path(path).parents, resolved, *resolved.parents):
        if not os.path.lexists(candidate):
            continue
        info = os.stat(candidate)
        if info.st_uid not in (0, uid) or (info.st_mode & 0o022):
            return False
    return True


def can_execute(directory):
    probe = Path(tempfile.mkdtemp(prefix='exec-probe-', dir=str(directory)))
    try:
        script = probe / 'probe'
        script.write_text('#!/bin/sh\nexit 0\n')
        script.chmod(0o755)
        return subprocess.run([str(script)], capture_output=True).returncode == 0
    except OSError:
        return False
    finally:
        shutil.rmtree(probe, ignore_errors=True)


def work_root(executable=False):
    """A writable private directory with trusted ancestors, or None.

    OPENSPEC_TOOLCHAIN_TEST_TMPDIR comes first; it must be on an executable
    mount when the system temporary directory is not.
    """
    candidates = []
    for var in (TMPDIR_ENV, 'HULL_TEST_TMPDIR'):
        value = os.environ.get(var, '').strip()
        if value:
            candidates.append(Path(value))
    candidates += [Path(tempfile.gettempdir()), Path.home() / '.cache']
    for candidate in candidates:
        try:
            candidate.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            continue
        if not (candidate.is_dir() and os.access(candidate, os.W_OK | os.X_OK) and path_is_trusted(candidate)):
            continue
        if executable and not can_execute(candidate):
            continue
        return candidate
    return None


def private_dir(testcase, executable=False, prefix='openspec-tc-test-'):
    root = work_root(executable)
    if root is None:
        kind = 'executable, ' if executable else ''
        testcase.skipTest(f'no {kind}private temporary directory with trusted ancestors; '
                          f'set {TMPDIR_ENV} to a 0700 directory')
    tmp = tempfile.TemporaryDirectory(prefix=prefix, dir=str(root))
    testcase.addCleanup(tmp.cleanup)
    path = Path(tmp.name)
    os.chmod(path, 0o700)
    return path


def copy_kit(destination, packages=None):
    """A copy of the kit's build files below destination/openspec-toolchain.

    With packages, the copy gets their lockfile and recipes naming the bundle
    SHA-256 those packages give; the caller assembles it once to learn it.
    """
    kit = destination / 'openspec-toolchain'
    for name in ('build.sh', 'build.ps1', 'README.md'):
        if (ROOT / name).exists():
            (kit).mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, kit / name)
    for name in ('tools', 'recipes', 'bundle', 'tests'):
        shutil.copytree(ROOT / name, kit / name, ignore=shutil.ignore_patterns('__pycache__', 'fixtures'))
    if packages is not None:
        (kit / 'bundle' / 'package-lock.json').write_text(json.dumps(fixture_lock(packages), indent=2) + '\n')
    return kit


def set_bundle_sha256(kit, sha256):
    for path in (kit / 'recipes').glob('openspec.*.json'):
        text = path.read_text(encoding='utf-8')
        recipe = json.loads(text)
        old = [s for s in recipe['sources'] if s.get('archive') == bundle.BUNDLE_PLACEHOLDER][0]['sha256']
        path.write_text(text.replace(old, sha256), encoding='utf-8')


def fixture_kit(testcase, registry, packages=None):
    """A kit copy whose recipes name the SHA-256 of its fixture bundle."""
    work = private_dir(testcase)
    packages = packages or fixture_packages()
    registry.add_packages(packages)
    kit = copy_kit(work, packages)
    output = work / 'probe.tar'
    result = subprocess.run([sys.executable, '-I', str(kit / 'tools' / 'bundle.py'), 'assemble', '--no-verify',
                             '--output', str(output), '--ca-bundle', str(CA_PEM)],
                            env=registry_env(registry), capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    set_bundle_sha256(kit, result.stdout.strip())
    output.unlink()
    registry.requests.clear()
    return work, kit


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


# ---------------------------------------------------------------------------
# hull reference checkout (design D9)

REQUIRE_REFERENCE_ENV = 'OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE'
_ASSEMBLED_REFERENCES = {}


def _resolve_reference_tree(checkout):
    """Return an assembled hull-core tree when checkout is the hull monorepo."""
    if (checkout / 'agent' / 'profile.json').is_file():
        return checkout
    if not (
        (checkout / 'tools' / 'assemble.py').is_file()
        and (checkout / 'products' / 'hull-core' / 'agent' / 'profile.json').is_file()
    ):
        return checkout
    key = str(checkout.resolve())
    cached = _ASSEMBLED_REFERENCES.get(key)
    if cached is not None and (cached / 'agent' / 'profile.json').is_file():
        return cached
    dest = Path(tempfile.mkdtemp(prefix='hull-ref-'))
    os.chmod(dest, 0o700)
    atexit.register(shutil.rmtree, dest, True)
    subprocess.run(
        [sys.executable, '-I', str(checkout / 'tools' / 'assemble.py'), 'build', 'hull-core', '--output', str(dest)],
        check=True,
        capture_output=True,
        text=True,
    )
    tree = dest / 'hull-core'
    _ASSEMBLED_REFERENCES[key] = tree
    return tree


def reference_checkout(env=None, kit=ROOT):
    """(checkout, None) for a hull checkout with schema 3, else (None, reason)."""
    env = os.environ if env is None else env
    candidates = []
    override = env.get('HULL_REFERENCE_DIR', '').strip()
    if override:
        candidates.append(Path(override))
    candidates.append(kit.parent / 'hull')
    reasons = []
    for candidate in candidates:
        if not (candidate / 'setup' / 'toolchains.py').is_file():
            reasons.append(f'{candidate} is not a hull checkout')
        elif not (candidate / 'setup' / 'family-paths.json').is_file():
            reasons.append(f'{candidate} does not support schema 3 recipes (no setup/family-paths.json)')
        else:
            return candidate, None
    return None, '; '.join(reasons)


def require_reference(testcase, env=None, kit=ROOT):
    """The reference checkout, or skip (fail under the maintainer gate) naming why."""
    env = os.environ if env is None else env
    checkout, reason = reference_checkout(env, kit)
    if checkout is not None:
        return _resolve_reference_tree(checkout)
    message = f'no usable hull checkout for the recipe check: {reason}; set HULL_REFERENCE_DIR'
    if env.get(REQUIRE_REFERENCE_ENV) == '1':
        testcase.fail(message)
    testcase.skipTest(message)


def run_check(testcase, checkout, recipe_bytes):
    """Run hull's offline recipe check on a private copy of a recipe."""
    work = private_dir(testcase, prefix='openspec-tc-check-')
    recipes, cwd, home = work / 'recipes', work / 'cwd', work / 'home'
    for directory in (recipes, cwd, home):
        directory.mkdir(mode=0o700)
    recipe = recipes / 'openspec.json'
    recipe.write_bytes(recipe_bytes)
    recipe.chmod(0o644)
    env = {key: value for key, value in os.environ.items() if not key.startswith(('HULL_', 'XDG_'))}
    env['HOME'] = str(home)
    return subprocess.run([sys.executable, '-I', str(checkout / 'setup' / 'toolchains.py'), 'check', str(recipe)],
                          cwd=str(cwd), env=env, capture_output=True, text=True)
