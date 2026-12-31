"""Compile and execute the exact native scalar math module in isolation."""
from importlib.metadata import version
from itertools import product
from fractions import Fraction
import math
import cmath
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
        poly = qsharp.eval("Fermion.NativeScalar.PolynomialTable()")
        expected_poly = []
        # Independent power-basis expansion T0=1, T1=x, T2=2x²-1,
        # T3=4x³-3x (all sample points are exact binary rationals).
        for a, b, c, d in product(range(-2, 3), repeat=4):
            for k in range(-4, 5):
                x = k / 4
                value = a / 2 + b*x + c*(2*x*x-1) + d*(4*x*x*x-3*x)
                derivative = b + 4*c*x + d*(12*x*x-3)
                expected_poly.extend((value, derivative, value))
        expected_poly.extend((0., 0., 3., 0.))
        assert len(poly) == len(expected_poly) == 16879
        assert poly == expected_poly, "polynomial value or derivative differs"
        higher = qsharp.eval("Fermion.NativeScalar.HigherPolynomialTable()")
        expected_higher = []
        # Exact rational monomial coefficients from the forward recurrence.
        # Evaluate and integrate these in the power basis independently.
        basis = [[1], [0, 1]]
        for degree in range(2, 33):
            prev = basis[-1]
            older = basis[-2]
            row = [0] + [2 * c for c in prev]
            for i, c in enumerate(older):
                row[i] -= c
            basis.append(row)
        for degree in range(33):
            for pattern in range(4):
                coefficients = [(j * (pattern + 1) + pattern) % 7 - 3
                                for j in range(degree + 1)]
                power = [Fraction(coefficients[0], 2)] + [Fraction(0)] * degree
                for j in range(1, degree + 1):
                    for i, term in enumerate(basis[j]):
                        power[i] += coefficients[j] * term
                for k in range(-8, 9):
                    x = Fraction(k, 8)
                    value = sum(c * x**i for i, c in enumerate(power))
                    derivative = sum(i * c * x**(i-1) for i, c in enumerate(power) if i)
                    primitive = sum(c * x**(i+1) / (i+1) for i, c in enumerate(power))
                    expected_higher.extend(map(float, (value, derivative, primitive, value)))
        expected_higher.append(0.)
        assert len(higher) == len(expected_higher) == 8977
        for got, want in zip(higher, expected_higher, strict=True):
            assert math.isfinite(got) and math.isclose(got, want, rel_tol=2e-12, abs_tol=2e-10), (got, want)
        actual_product = qsharp.eval("Fermion.NativeScalar.ProductPolynomialTable()")
        expected_product = []

        def monomials(coeffs):
            result = [Fraction(coeffs[0], 2)] + [Fraction(0)] * (len(coeffs)-1)
            for j in range(1, len(coeffs)):
                for i, c in enumerate(basis[j]):
                    result[i] += coeffs[j] * c
            return result

        for n in range(9):
            for m in range(9):
                for pattern in range(3):
                    left = monomials([(i + pattern) % 5 - 2 for i in range(n+1)])
                    right = monomials([(2*j + pattern + 1) % 7 - 3 for j in range(m+1)])
                    power_product = [Fraction(0)] * (n + m + 1)
                    for i, a in enumerate(left):
                        for j, b in enumerate(right):
                            power_product[i+j] += a*b
                    for k in range(-4, 5):
                        x = Fraction(k, 4)
                        value = sum(c*x**i for i, c in enumerate(power_product))
                        deriv = sum(i*c*x**(i-1) for i, c in enumerate(power_product) if i)
                        expected_product.extend(map(float, (value, deriv, value)))
                    expected_product.append(float(n+m+1))
        expected_product.extend((0., 0.))
        assert len(actual_product) == len(expected_product) == 6806
        assert actual_product == expected_product, "product value, derivative or shape differs"
        sparse = qsharp.eval("Fermion.NativeScalar.SparseProductTable()")
        sparse_expected = []
        old_pairs = 0
        support_pairs = 0
        for n in range(33):
            for pattern in range(4):
                left = [Fraction(j % 7 - 3) if pattern == 3 or
                        (pattern != 0 and j % (pattern + 3) == 0) else Fraction(0)
                        for j in range(n + 1)]
                right = [Fraction(j % 5 - 2) if pattern == 3 or
                         j % (pattern + 4) == 0 else Fraction(0)
                         for j in range(n + 1)]
                left[0] /= 2
                right[0] /= 2
                coefficients = [Fraction(0)] * (2*n + 1)
                for i, a in enumerate(left):
                    for j, b in enumerate(right):
                        coefficients[i+j] += a*b/2
                        coefficients[abs(i-j)] += a*b/2
                coefficients[0] *= 2
                sparse_expected.extend(map(float, coefficients))
                old_pairs += (n+1)**2
                support_pairs += sum(bool(x) for x in left)*sum(bool(x) for x in right)
        assert sparse == sparse_expected, "native sparse coefficient product differs"
        print(f"NATIVE Q# SPARSE PRODUCT: 132 coefficient vectors; "
              f"literal pairs {old_pairs}, support pairs {support_pairs}")
        differential = qsharp.eval("Fermion.NativeScalar.DifferentialCoefficientTable()")
        expected_differential = []
        for degree in range(33):
            for pattern in range(4):
                power = monomials([(j*(pattern+1)+pattern) % 7 - 3
                                   for j in range(degree+1)])
                for k in range(-8, 9):
                    x = Fraction(k, 8)
                    value = sum(c*x**i for i, c in enumerate(power))
                    first = sum(i*c*x**(i-1) for i,c in enumerate(power) if i)
                    second = sum(i*(i-1)*c*x**(i-2) for i,c in enumerate(power) if i >= 2)
                    expected_differential.extend(map(float, (first, second, value)))
                expected_differential.extend((float(degree), float(max(0, degree-1))))
        expected_differential.append(0.)
        assert len(differential) == len(expected_differential) == 6997
        for got, want in zip(differential, expected_differential, strict=True):
            assert math.isfinite(got) and math.isclose(got, want, rel_tol=2e-12, abs_tol=2e-10), (got, want)
        print("NATIVE Q# DIFFERENTIAL COEFFICIENTS: 2244 dyadic samples, first and second derivatives and primitive roundtrip passed")
        print("NATIVE Q# PRODUCT: 2187 dyadic product samples, commutativity and 243 shapes passed")
        print("NATIVE Q# HIGHER POLYNOMIAL: 2244 degree-0..32 samples, 8976 values and empty passed")
        print("NATIVE Q# POLYNOMIAL: 5625 value/derivative cases and empty/constant passed")
        zyz = qsharp.eval("Fermion.NativeScalar.ZYZReconstructionTable()")
        assert len(zyz) == 625 * 12
        max_error = 0.0
        for case in range(625):
            row = zyz[12*case:12*(case+1)]
            target = [complex(row[2*i], row[2*i+1]) for i in range(4)]
            a, b, g, d = row[8:]
            left = [[cmath.exp(-0.5j*b), 0], [0, cmath.exp(0.5j*b)]]
            middle = [[math.cos(g/2), -math.sin(g/2)],
                      [math.sin(g/2), math.cos(g/2)]]
            right = [[cmath.exp(-0.5j*d), 0], [0, cmath.exp(0.5j*d)]]

            def multiply(x, y):
                return [[sum(x[i][k]*y[k][j] for k in range(2))
                         for j in range(2)] for i in range(2)]

            reconstructed = [cmath.exp(1j*a)*value
                             for rr in multiply(multiply(left, middle), right)
                             for value in rr]
            error = max(abs(x-y) for x,y in zip(target, reconstructed, strict=True))
            max_error = max(max_error, error)
            assert error < 2e-12, ("ZYZ reconstruction", case, error, row)
        print(f"NATIVE Q# ZYZ: 625 complete unitary reconstructions; max error {max_error:.3g}")
        print("NATIVE Q# SCALAR: 625 complex pairs, 6250 independent values, 6 modulus boundaries passed")


if __name__ == "__main__":
    main()
