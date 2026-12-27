"""Compile and execute the exact native scalar math module in isolation."""
from importlib.metadata import version
from itertools import product
import math
from pathlib import Path
import shutil
import tempfile

import qsharp


def main():
    root = Path(__file__).resolve().parents[1]
    assert version("qsharp") == "1.26.0"
    with tempfile.TemporaryDirectory(prefix="fermion-native-scalar-") as temp:
        project = Path(temp)
        (project / "src").mkdir()
        (project / "qsharp.json").write_text("{}\n", encoding="utf-8")
        # Copy the real source byte-for-byte, not a generated reimplementation.
        source = root / "src/Core/Math.qs"
        copy = project / "src/Math.qs"
        shutil.copyfile(source, copy)
        assert copy.read_bytes() == source.read_bytes()
        shutil.copyfile(root / "tests/native_scalar/ScalarTests.qs", project / "src/ScalarTests.qs")
        qsharp.init(project_root=str(project))
        actual = qsharp.eval("Fermion.NativeScalar.ComplexTable()")
        expected = []
        for a, b, c, d in product(range(-2, 3), repeat=4):
            x, y = complex(a, b), complex(c, d)
            for z in (x + y, x - y, x * y, x.conjugate()):
                expected.extend((z.real, z.imag))
            expected.extend((a * a + b * b, abs(x)))
        assert len(actual) == len(expected) == 6250
        for got, want in zip(actual, expected, strict=True):
            assert math.isclose(got, want, rel_tol=1e-14, abs_tol=0.0), (got, want)
        values = qsharp.eval("Fermion.NativeScalar.ModulusBoundaries()")
        boundaries = [(3., 4.), (0., 0.), (1e308, -1e308), (-1e-300, 1e-300),
                      (1e308, 1e-300), (0., -1e-300)]
        assert len(values) == len(boundaries)
        for got, (a, b) in zip(values, boundaries, strict=True):
            assert math.isfinite(got) and math.isclose(got, math.hypot(a, b), rel_tol=1e-14), (
                got, a, b
            )
        print("NATIVE Q# SCALAR: 625 complex pairs, 6250 independent values, 6 modulus boundaries passed")


if __name__ == "__main__":
    main()
