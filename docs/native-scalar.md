# Native scalar verification

This independent gate compiles the tracked `src/Core/Math.qs` source in a
temporary Q# project, alongside the native scalar observation functions.
The Python host only runs the native compiler and compares primitive
results with Python's separate complex arithmetic and `math.hypot`.

Run with Python 3.12 and the pinned Microsoft Q# runtime:

```sh
python -m pip install 'qsharp==1.26.0'
python tools/verify_qsharp_scalar.py
```

The samples cover 625 small complex-number pairs (6,250 scalar values)
and six modulus boundaries, including finite extreme magnitudes.
No qubits or physical models are used. This targeted compiler gate does
not certify the other Q# modules or the full project, and is separate
from the existing Python CLI tests. The modulus uses scaled residuals
instead of forming an unrepresentable squared modulus first.

The native polynomial value/derivative function differentiates the finite
Clenshaw recurrence and is tested at 5,625 exact quarter-grid sample points
against an independent cubic power-basis oracle, plus empty and constant cases.

The anchored antiderivative uses native Chebyshev coefficient identities,
not numerical quadrature. A second independent oracle converts degrees
0 through 32 to exact rational monomials and checks value, derivative,
primitive and derivative-of-primitive on 2,244 dyadic samples. The scope
is finite coefficients, finite x in [-1,1], and representable results.
