"""Zero-dependency test runner for the WP-F validation-harness suite.

Same contract as modular/run_tests.py: the only interpreter with numpy/torch here (venv-eworm)
has no pytest, so this discovers `test_*` functions in validation/tests/*.py and runs them with
plain asserts, shimming the sliver of pytest the suite uses (`pytest.raises`). The test files are
ordinary pytest tests and also run under a real pytest where available.

Usage:  experiments/EXP-WORM/external/venv-eworm/bin/python validation/run_tests.py
"""
import importlib
import os
import sys
import traceback
import types

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "tests")
sys.path.insert(0, HERE)
sys.path.insert(0, TESTS)


class _Raises:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, et, ev, tb):
        assert et is not None, f"DID NOT RAISE {self.exc.__name__}"
        return issubclass(et, self.exc)  # swallow only the expected type


if "pytest" not in sys.modules:
    shim = types.ModuleType("pytest")
    shim.raises = lambda exc: _Raises(exc)
    shim.fixture = lambda *a, **k: (lambda f: f)
    sys.modules["pytest"] = shim


def main():
    files = sorted(f for f in os.listdir(TESTS)
                   if f.startswith("test_") and f.endswith(".py"))
    passed, failed, failures = 0, 0, []
    for f in files:
        modname = f[:-3]
        mod = importlib.import_module(modname)
        tests = [n for n in dir(mod) if n.startswith("test_")
                 and isinstance(getattr(mod, n), types.FunctionType)]
        for t in sorted(tests):
            try:
                getattr(mod, t)()
                passed += 1
                print(f"PASS {modname}::{t}")
            except Exception as e:  # noqa: BLE001
                failed += 1
                failures.append((modname, t, e))
                print(f"FAIL {modname}::{t}: {e!r}")
                traceback.print_exc()
    print("\n" + "=" * 60)
    print(f"SUMMARY: {passed} passed, {failed} failed, {passed + failed} total")
    if failures:
        print("FAILURES:")
        for m, t, e in failures:
            print(f"  - {m}::{t}: {e!r}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
