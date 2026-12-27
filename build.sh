#!/usr/bin/env bash
# Build the OpenSpec toolchain bundle and install it, with the schema 3 recipe
# for the host architecture, outside the kit (README.md, Operators: Linux,
# WSL2 and macOS).
#
# Usage: ./build.sh [OPTIONS]
#
#   --arch ARCH           target Linux architecture: x86_64 or aarch64
#                         (default: host architecture; amd64/x64/arm64 normalized)
#   --recipe-dir DIR      where to install the bundle and the recipe
#                         (default: ${XDG_CONFIG_HOME:-$HOME/.config}/openspec-toolchain)
#   --ca-bundle FILE      CA bundle for a network that re-signs TLS
#                         (default: the system trust store)
#   --no-register-hint    omit installed paths and registration commands
#   -h, --help            show this help text
#
# The bundle is assembled from bundle/package-lock.json with python3 only: no
# npm, Node.js or container engine runs, and no package script runs. Packages
# are downloaded from registry.npmjs.org over HTTPS and verified; the bundle
# must match the SHA-256 committed in recipes/. An installed bundle with that
# SHA-256 is reused without downloads and is never overwritten. The script
# never changes the sandbox toolchain library: it prints the command that
# registers the recipe.
set -Eeuo pipefail

WRAPPERS='hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'

die() { printf 'build.sh: %s\n' "$*" >&2; exit 1; }

usage() {
    sed -n '2,/^[^#]/s/^# \{0,1\}//p' "${BASH_SOURCE[0]}"
}

kit=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
default_config_root=${XDG_CONFIG_HOME:-${HOME:+$HOME/.config}}
recipe_dir=${default_config_root:+$default_config_root/openspec-toolchain}
arch=''
ca_bundle=''
register_hint=true

while (($#)); do
    case "$1" in
        --arch) (($# >= 2)) || die '--arch needs an architecture (x86_64 or aarch64)'; arch=$2; shift 2 ;;
        --recipe-dir) (($# >= 2)) || die '--recipe-dir needs a directory'; recipe_dir=$2; shift 2 ;;
        --ca-bundle) (($# >= 2)) || die '--ca-bundle needs a file'; ca_bundle=$2; shift 2 ;;
        --no-register-hint) register_hint=false; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (see ./build.sh --help)" ;;
    esac
done

[[ -n "$recipe_dir" ]] || die 'cannot determine default recipe directory (HOME and XDG_CONFIG_HOME are unset); pass --recipe-dir DIR'

# The installed files belong to the user who registers toolchains: the sandbox
# runs as that user, and root writes to its own configuration directory.
if [[ "$(id -u)" == 0 ]]; then
    die 'run build.sh as your own user, the one that registers sandbox toolchains: root writes files to its own configuration directory'
fi

command -v python3 >/dev/null || die 'python3 is not installed; the sandbox wrappers need it on this host too'

python3 -I - \
    "$kit" \
    "$recipe_dir" \
    "$arch" \
    "$ca_bundle" \
    "$register_hint" \
    "$WRAPPERS" <<'PY'
import json
import os
from pathlib import Path
import shlex
import stat
import sys
import tempfile

kit_arg, recipe_dir_arg, arch_arg, ca_bundle_arg, register_hint_arg, wrappers = sys.argv[1:]
register_hint = register_hint_arg == 'true'

TOOL = 'openspec'
ARCH_MAP = {
    'x86_64': 'x86_64',
    'amd64': 'x86_64',
    'x64': 'x86_64',
    'aarch64': 'aarch64',
    'arm64': 'aarch64',
}


def die(message):
    print(f'build.sh: {message}', file=sys.stderr)
    sys.exit(1)


kit = Path(kit_arg).resolve(strict=True)
sys.path.insert(0, str(kit / 'tools'))
import bundle  # noqa: E402  (the kit's assembler)


def is_same_or_inside(path, root):
    return path == root or root in path.parents


def check_trusted_dir(target):
    """Mirror hull-core/setup/common.py:trusted() before creating or writing files."""
    uid = os.getuid()
    resolved = target.resolve(strict=False)
    for candidate in (target, *target.parents, resolved, *resolved.parents):
        if os.path.lexists(candidate):
            linfo = os.lstat(candidate)
            if stat.S_ISLNK(linfo.st_mode):
                if linfo.st_uid not in (0, uid):
                    die(f'unsafe symlink in recipe directory path: {candidate}')
                if not candidate.exists():
                    die(f'broken symlink in recipe directory path: {candidate}')
            info = os.stat(candidate)
            if candidate == target or candidate == resolved:
                if stat.S_ISLNK(linfo.st_mode):
                    die(f'recipe directory {target} must not be a symlink; choose a real private directory')
                if not stat.S_ISDIR(info.st_mode):
                    die(f'recipe directory {target} exists and is not a directory')
                if info.st_uid != uid:
                    die(f'recipe directory {target} is not owned by your user; choose another --recipe-dir')
            elif info.st_uid not in (0, uid):
                die(f'unsafe ancestor directory {candidate}: not owned by your user or root; choose another --recipe-dir')
            if info.st_mode & 0o022:
                die(f'unsafe directory permissions on {candidate} ({oct(stat.S_IMODE(info.st_mode))}): '
                    'sandbox --hull-toolchain requires ancestors not writable by group or others '
                    f'(fix with chmod 700 {shlex.quote(str(candidate))} or pass --recipe-dir)')


def write_atomic(directory, filename, data):
    fd, tmp_path = tempfile.mkstemp(prefix=f'.{filename}.', dir=str(directory))
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, str(directory / filename))
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


if not recipe_dir_arg.startswith('/'):
    recipe_dir_abs = Path(os.path.abspath(recipe_dir_arg))
else:
    recipe_dir_abs = Path(os.path.normpath(recipe_dir_arg))
recipe_dir_resolved = recipe_dir_abs.resolve(strict=False)

if is_same_or_inside(recipe_dir_abs, kit) or is_same_or_inside(recipe_dir_resolved, kit):
    die(f'the recipe directory {recipe_dir_abs} is inside the kit; the sandbox refuses recipes inside '
        "a session's writable mounts, so choose a directory outside it (--recipe-dir)")

raw_arch = arch_arg or os.uname().machine
selected_arch = ARCH_MAP.get(raw_arch.lower())
if selected_arch is None:
    die(f'unsupported architecture {raw_arch!r}; use x86_64 or aarch64')

source_recipe = kit / 'recipes' / f'{TOOL}.{selected_arch}.json'
try:
    recipe_text = source_recipe.read_bytes().decode('utf-8')
    recipe_obj = json.loads(recipe_text)
    version, expected_sha256 = bundle.committed_bundle()
except (OSError, UnicodeDecodeError, ValueError) as error:
    die(f'cannot read {source_recipe}: {error}')
except bundle.BundleError as error:
    die(str(error))
if not isinstance(recipe_obj, dict) or recipe_obj.get('name') != TOOL or recipe_obj.get('version') != version:
    die(f'{source_recipe} does not name the toolchain {TOOL} {version}')
placeholder = json.dumps(bundle.BUNDLE_PLACEHOLDER)
if recipe_text.count(placeholder) != 1:
    die(f'{source_recipe} must name the bundle placeholder {bundle.BUNDLE_PLACEHOLDER} exactly once')

ca_bundle = None
if ca_bundle_arg:
    ca_bundle = Path(os.path.abspath(ca_bundle_arg))
    if not ca_bundle.is_file() or not os.access(ca_bundle, os.R_OK):
        die(f'the CA bundle {ca_bundle} is not a readable file')
    try:
        bundle.tls_context(ca_bundle)
    except bundle.BundleError as error:
        die(str(error))

check_trusted_dir(recipe_dir_abs)

register_dir = kit
kit_parent = kit.parent
if kit_parent == Path('/') or is_same_or_inside(recipe_dir_abs, kit_parent) or is_same_or_inside(recipe_dir_resolved, kit_parent):
    register_dir = kit / 'tests'
    if not register_dir.is_dir():
        die(f'the kit has no tests directory ({register_dir}); move the kit into a subdirectory such as ~/kits/ and run the build again')

# Create missing directories privately (0700) so --hull-toolchain add trusts them.
old_umask = os.umask(0o077)
try:
    recipe_dir_abs.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(recipe_dir_abs, 0o700)
finally:
    os.umask(old_umask)


def progress(message):
    print(message, flush=True)


try:
    bundle_path, sha256, reused = bundle.install(recipe_dir_abs, ca_bundle=ca_bundle, progress=progress)
except bundle.BundleError as error:
    die(str(error))

recipe_bytes = recipe_text.replace(placeholder, json.dumps(str(bundle_path), ensure_ascii=False)).encode('utf-8')
recipe_filename = f'{TOOL}-{version}.json'
write_atomic(recipe_dir_abs, recipe_filename, recipe_bytes)
recipe_path = recipe_dir_abs / recipe_filename

state = 'reused, already installed' if reused else 'assembled and verified'
print(f'\nInstalled the OpenSpec toolchain recipe ({TOOL} {version}; {selected_arch}) and its bundle ({state}).')
if register_hint:
    print(f'Recipe: {recipe_path}')
    print(f'Bundle: {bundle_path}')
    print(f'Bundle SHA-256: {sha256}')
    print(f'\nRegister the toolchain with any sandbox wrapper ({wrappers}), for example:\n')
    print(f'  cd {shlex.quote(str(register_dir))} && hull-core --hull-toolchain add {shlex.quote(str(recipe_path))}')
    print('\nRun the command as printed, not from ~: the wrappers refuse files inside the directory they run from.')
    print('Keep the bundle where it is: --hull-toolchain restore reads it again from this path.')
PY
