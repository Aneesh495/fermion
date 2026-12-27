"""Independent subprocess controls for the bounded native scalar CLI."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools/native_scalar.py"


def run(*args):
    return subprocess.run([sys.executable, str(CLI), *args], cwd=ROOT,
                          capture_output=True, text=True)


def accepted(*args):
    result = run(*args)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def main():
    assert accepted("evaluate", "[2,3,4]", "--x", "0.5") == {"value": .5, "derivative": 11.}
    assert accepted("evaluate", "[]", "--x", "0") == {"value": 0., "derivative": 0.}
    assert accepted("differentiate", "[2,3,4]") == {"coefficients": [6., 16.]}
    assert accepted("multiply", "[2,4]", "--other", "[6]") == {"coefficients": [6., 12.]}
    integral = accepted("integrate", "[2,3,4]")["coefficients"]
    assert len(integral) == 4
    assert all(math.isclose(a, b, abs_tol=1e-14) for a, b in zip(integral, [1.5, -1., .75, 2./3], strict=True))
    for args in (("evaluate", "[1]", "--x", "2"),
                 ("evaluate", "[NaN]", "--x", "0"),
                 ("differentiate", "[true]"),
                 ("multiply", "[1]"),
                 ("integrate", json.dumps([1]*34))):
        result = run(*args)
        assert result.returncode == 2 and not result.stdout, (args, result)
    print("SCALAR CLI: five independent native user flows and five input controls passed")


if __name__ == "__main__":
    main()
