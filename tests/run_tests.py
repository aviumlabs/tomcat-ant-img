#!/usr/bin/env python
"""Static checks and unit tests for deptools.py (no Docker required).

Usage:
    python3 tests/run_tests.py
"""
import os
import subprocess
import sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import py_compile
sys.path.insert(0, os.getcwd())

checks = []


def check(name, fn):
    checks.append((name, fn))


check("syntax", lambda: __import__("py_compile").compile("deptools.py", doraise=True))
check("import", lambda: __import__("deptools"))
check("default localhost", lambda: _default_url())
check("honors HOSTNAME_FQDN", lambda: _fqdn_url())
check("help", lambda: _help())


def _default_url():
    import socket
    os.environ.pop("HOSTNAME_FQDN", None)
    import deptools
    url = deptools.get_tomcat_mgr_url()
    assert url == "https://" + socket.getfqdn() + ":8443/manager/text/", url
    print("default URL:", url)


def _fqdn_url():
    import deptools
    os.environ["HOSTNAME_FQDN"] = "ap2.aviumlabs.test"
    url = deptools.get_tomcat_mgr_url()
    assert url == "https://ap2.aviumlabs.test:8443/manager/text/", url
    print("fqdn URL:", url)


def _help():
    subprocess.run([sys.executable, "deptools.py", "--help"], check=True,
                   stdout=subprocess.DEVNULL)


def main():
    failures = 0
    for name, fn in checks:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as e:  # noqa: BLE001
            failures += 1
            print(f"FAIL {name}: {e}")
    print(f"\n{len(checks) - failures}/{len(checks)} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
