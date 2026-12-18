"""Build the wheels of liborigin-mcp for every supported Python and test each one: python ci/wheels.py [3.10 3.11 ...]

Linux (a manylinux image, its Pythons in /opt/python): pip wheel, then auditwheel repair.
macOS, Windows (shell runners): Pythons and builds by uv, installed into .ci/ (nothing outside the checkout).
The wheels land in dist/. Each is installed into a fresh venv of its Python and the tests run against it.
Needs only the standard library; run it from the repository root.
PYTHONS="3.11 3.12": the versions, if none on the command line. PYTHON_PLATFORM=windows-aarch64-none: uv's Pythons of
that platform, not of the Python running this script (an x64 Python on a Windows arm64 runner).
"""

import glob
import os
import platform
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".ci"
DIST = ROOT / "dist"
VERSIONS = ["3.10", "3.11", "3.12", "3.13", "3.14"]
TEST_DEPS = ["pytest>=7", "XlsxWriter>=3"]   # the notebook test needs matplotlib and pandas: skipped here
MANYLINUX = Path("/opt/python")
WINDOWS = sys.platform == "win32"


def run(*cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=ROOT, **kw)


def bin_dir(env):
    return env / ("Scripts" if WINDOWS else "bin")


def exe(env, name):
    return bin_dir(env) / (name + (".exe" if WINDOWS else ""))


def cp(version):
    return "cp" + version.replace(".", "")


def clean():
    for d in (CI, DIST, ROOT / "build", ROOT / "wheelhouse"):
        shutil.rmtree(d, ignore_errors=True)
    CI.mkdir()
    DIST.mkdir()


def linux_python(version):
    return MANYLINUX / f"{cp(version)}-{cp(version)}" / "bin" / "python"


def build_linux(versions):
    raw = CI / "raw"
    for v in versions:
        run(linux_python(v), "-m", "pip", "wheel", "-q", "--no-deps", "-w", raw, ".")
    run("auditwheel", "repair", "-w", DIST, *sorted(raw.glob("*.whl")))


def uv_env():
    env = dict(os.environ, UV_PYTHON_INSTALL_DIR=str(CI / "python"), UV_CACHE_DIR=str(CI / "cache"),
               UV_PYTHON_PREFERENCE="only-managed", UV_NO_PROGRESS="1")
    if sys.platform == "darwin":
        env.setdefault("MACOSX_DEPLOYMENT_TARGET", "11.0")   # not the runner's own macOS version
    return env


def uv():
    tools = CI / "tools"
    venv.create(tools, with_pip=True)
    run(exe(tools, "python"), "-m", "pip", "install", "-q", "uv")
    return exe(tools, "uv")


def request(version):
    plat = os.environ.get("PYTHON_PLATFORM")
    return f"cpython-{version}-{plat}" if plat else version


def build_uv(versions, uv_exe):
    env = uv_env()
    for v in versions:
        run(uv_exe, "python", "install", request(v), env=env)
        run(uv_exe, "build", "--wheel", "--python", request(v), "--out-dir", DIST, env=env)


def test(versions, uv_exe):
    for v in versions:
        wheels = glob.glob(str(DIST / f"*-{cp(v)}-{cp(v)}-*.whl"))
        if len(wheels) != 1:
            sys.exit(f"wheels: {len(wheels)} wheels for Python {v} in dist/: {wheels}")
        env = CI / f"test-{v}"
        if uv_exe:
            run(uv_exe, "venv", "-q", "--python", request(v), env, env=uv_env())
            run(uv_exe, "pip", "install", "-q", "--python", exe(env, "python"), wheels[0], *TEST_DEPS, env=uv_env())
        else:
            run(linux_python(v), "-m", "venv", env)
            run(exe(env, "python"), "-m", "pip", "install", "-q", wheels[0], *TEST_DEPS)
        # -I: the package comes from the installed wheel, never from the checkout
        run(exe(env, "python"), "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")


def main():
    versions = sys.argv[1:] or os.environ.get("PYTHONS", "").split() or VERSIONS
    print(f"wheels: {platform.system()} {platform.machine()}, Python {' '.join(versions)}", flush=True)
    clean()
    if sys.platform.startswith("linux"):
        if not MANYLINUX.is_dir():
            sys.exit("wheels: on Linux run this in a manylinux image (quay.io/pypa/manylinux_2_28_x86_64)")
        uv_exe = None
        build_linux(versions)
    else:
        uv_exe = uv()
        build_uv(versions, uv_exe)
    test(versions, uv_exe)
    for w in sorted(DIST.glob("*.whl")):
        print(f"wheels: {w.name}  {w.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
