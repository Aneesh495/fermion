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

## Standalone source kit

Build the deterministic ZIP and replay the exact native tests after
relocation (Python 3.12, pinned runtime installed):

```sh
python -m pip install -r requirements-native-scalar.txt
python tools/package_native_scalar.py build fermion-native-scalar.zip
python tools/package_native_scalar.py test
```

The kit includes the exact tracked module, observations, independent
oracle, runtime pin, packaging script, documentation and license. The
test builds twice, reconstructs the kit in a separate directory, requires
byte-identical regeneration, rejects deliberately changed or missing
members, and runs native acceptance from that relocated source. Its
manifest checks content consistency, not publisher identity. The kit
contains source, not the compiler wheel; install that dependency first.

The native coefficient product uses the Chebyshev product identity instead
of converting to a potentially ill-conditioned monomial basis. A separate
exact rational convolution oracle checks both operand orders, value,
derivative and coefficient length at 2,187 dyadic points for 243 polynomial
pairs (degrees 0-8), plus both empty-operand cases.

Differentiation can also return a native coefficient series in linear time.
The exact monomial oracle verifies first and second derivatives, empty
and constant shapes, and differentiation of the anchored integral over
2,244 samples through degree 32. All are replayed from the relocated kit.

### User-facing scalar CLI

```sh
python tools/native_scalar.py evaluate '[2,3,4]' --x 0.5
python tools/native_scalar.py differentiate '[2,3,4]'
python tools/native_scalar.py integrate '[2,3,4]'
python tools/native_scalar.py multiply '[2,4]' --other '[6]'
```

The CLI returns JSON and invokes the native functions directly. Inputs are
bounded to 33 finite coefficients per operand of magnitude at most one
million, with evaluation points in [-1,1]. This is a standalone abstract
mathematical tool, not a general Q# code execution interface. Five independent
native command flows and five input checks are run from the relocated kit.
