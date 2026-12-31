namespace Fermion.NativeScalar {
    open Std.Convert;
    open Std.Math;
    open Fermion.Core;

    // Bounded abstract complex values only. Return primitive observations
    // so the external reference never needs to interpret a custom struct.
    function ComplexTable() : Double[] {
        mutable values = [0.0, size = 0];
        for a in -2..2 {
            for b in -2..2 {
                for c in -2..2 {
                    for d in -2..2 {
                        let x = ComplexNum(IntAsDouble(a), IntAsDouble(b));
                        let y = ComplexNum(IntAsDouble(c), IntAsDouble(d));
                        let add = ComplexAdd(x, y);
                        let sub = ComplexSub(x, y);
                        let product = ComplexMul(x, y);
                        let conjugate = ComplexConj(x);
                        set values += [
                            add.Real, add.Imag, sub.Real, sub.Imag,
                            product.Real, product.Imag,
                            conjugate.Real, conjugate.Imag,
                            ComplexNormSq(x), ComplexModulus(x)
                        ];
                    }
                }
            }
        }
        return values;
    }

    function ModulusBoundaries() : Double[] {
        return [
            ComplexModulus(ComplexNum(3.0, 4.0)),
            ComplexModulus(ComplexNum(0.0, 0.0)),
            ComplexModulus(ComplexNum(1.0e308, -1.0e308)),
            ComplexModulus(ComplexNum(-1.0e-300, 1.0e-300)),
            ComplexModulus(ComplexNum(1.0e308, 1.0e-300)),
            ComplexModulus(ComplexNum(0.0, -1.0e-300))
        ];
    }
    // Finite polynomial samples, including endpoints and empty series.
    function PolynomialTable() : Double[] {
        mutable values = [0.0, size = 0];
        for a in -2..2 {
            for b in -2..2 {
                for c in -2..2 {
                    for d in -2..2 {
                        let coeffs = [IntAsDouble(a), IntAsDouble(b),
                                      IntAsDouble(c), IntAsDouble(d)];
                        for k in -4..4 {
                            let x = IntAsDouble(k) / 4.0;
                            let (value, derivative) = EvaluateChebyshevWithDerivative(coeffs, x);
                            set values += [value, derivative, EvaluateChebyshev(coeffs, x)];
                        }
                    }
                }
            }
        }
        let (emptyValue, emptyDerivative) = EvaluateChebyshevWithDerivative([], 0.5);
        let (constantValue, constantDerivative) = EvaluateChebyshevWithDerivative([6.0], -1.0);
        return values + [emptyValue, emptyDerivative, constantValue, constantDerivative];
    }
    // Each degree has four reproducible coefficient patterns, so the
    // independent oracle can reconstruct them without trusting the host.
    function HigherPolynomialTable() : Double[] {
        mutable values = [0.0, size = 0];
        for degree in 0..32 {
            for pattern in 0..3 {
                mutable coeffs = [0.0, size = degree + 1];
                for j in 0..degree {
                    set coeffs w/= j <- IntAsDouble((j * (pattern + 1) + pattern) % 7 - 3);
                }
                let integral = IntegrateChebyshev(coeffs);
                for k in -8..8 {
                    let x = IntAsDouble(k) / 8.0;
                    let (value, derivative) = EvaluateChebyshevWithDerivative(coeffs, x);
                    let (primitive, back) = EvaluateChebyshevWithDerivative(integral, x);
                    set values += [value, derivative, primitive, back];
                }
            }
        }
        let empty = IntegrateChebyshev([]);
        return values + [IntAsDouble(Length(empty))];
    }
    function ProductPolynomialTable() : Double[] {
        mutable values = [0.0, size = 0];
        for n in 0..8 {
            for m in 0..8 {
                for pattern in 0..2 {
                    mutable left = [0.0, size = n + 1];
                    mutable right = [0.0, size = m + 1];
                    for i in 0..n {
                        set left w/= i <- IntAsDouble((i + pattern) % 5 - 2);
                    }
                    for j in 0..m {
                        set right w/= j <- IntAsDouble((2 * j + pattern + 1) % 7 - 3);
                    }
                    let product = MultiplyChebyshev(left, right);
                    let reverse = MultiplyChebyshev(right, left);
                    for k in -4..4 {
                        let x = IntAsDouble(k) / 4.0;
                        let (value, derivative) = EvaluateChebyshevWithDerivative(product, x);
                        set values += [value, derivative, EvaluateChebyshev(reverse, x)];
                    }
                    set values += [IntAsDouble(Length(product))];
                }
            }
        }
        return values + [IntAsDouble(Length(MultiplyChebyshev([], [1.0]))),
                         IntAsDouble(Length(MultiplyChebyshev([1.0], [])))];
    }
    function DifferentialCoefficientTable() : Double[] {
        mutable values = [0.0, size = 0];
        for degree in 0..32 {
            for pattern in 0..3 {
                mutable coeffs = [0.0, size = degree + 1];
                for j in 0..degree {
                    set coeffs w/= j <- IntAsDouble((j * (pattern + 1) + pattern) % 7 - 3);
                }
                let derivative = DifferentiateChebyshev(coeffs);
                let second = DifferentiateChebyshev(derivative);
                let roundtrip = DifferentiateChebyshev(IntegrateChebyshev(coeffs));
                for k in -8..8 {
                    let x = IntAsDouble(k) / 8.0;
                    set values += [EvaluateChebyshev(derivative, x),
                                   EvaluateChebyshev(second, x),
                                   EvaluateChebyshev(roundtrip, x)];
                }
                set values += [IntAsDouble(Length(derivative)), IntAsDouble(Length(second))];
            }
        }
        return values + [IntAsDouble(Length(DifferentiateChebyshev([])))];
    }
    // Sparse support at the scalar CLI coefficient limit, including
    // all-zero arrays, constant terms, trailing zeros and dense controls.
    function SparseProductTable() : Double[] {
        mutable values = [0.0, size = 0];
        for n in 0..32 {
            for pattern in 0..3 {
                mutable left = [0.0, size = n + 1];
                mutable right = [0.0, size = n + 1];
                for j in 0..n {
                    if (pattern == 3 or (pattern != 0 and j % (pattern + 3) == 0)) {
                        set left w/= j <- IntAsDouble(j % 7 - 3);
                    }
                    if (pattern == 3 or j % (pattern + 4) == 0) {
                        set right w/= j <- IntAsDouble(j % 5 - 2);
                    }
                }
                let result = MultiplyChebyshev(left, right);
                set values += result;
            }
        }
        return values;
    }
    function PolarValue(radius : Double, angle : Double) : ComplexNum {
        return ComplexNum(radius * Cos(angle), radius * Sin(angle));
    }

    // Full unitary entries and reconstructed angles. Include exact diagonal
    // and anti-diagonal cases, plus general matrices with wrapped phases.
    function ZYZReconstructionTable() : Double[] {
        mutable values = [0.0, size = 0];
        for a in -2..2 {
            for b in -2..2 {
                for d in -2..2 {
                    for g in 0..4 {
                        let alpha = IntAsDouble(a) * PI() / 3.0;
                        let beta = IntAsDouble(b) * PI() / 3.0;
                        let delta = IntAsDouble(d) * PI() / 3.0;
                        let gamma = IntAsDouble(g) * PI() / 4.0;
                        let c = g == 4 ? 0.0 | Cos(gamma / 2.0);
                        let s = g == 0 ? 0.0 | (g == 4 ? 1.0 | Sin(gamma / 2.0));
                        let u00 = PolarValue(c, alpha - (beta + delta) / 2.0);
                        let u01 = PolarValue(-s, alpha - (beta - delta) / 2.0);
                        let u10 = PolarValue(s, alpha + (beta - delta) / 2.0);
                        let u11 = PolarValue(c, alpha + (beta + delta) / 2.0);
                        let angles = DecomposeZYZ(u00, u01, u10, u11);
                        set values += [u00.Real, u00.Imag, u01.Real, u01.Imag,
                                       u10.Real, u10.Imag, u11.Real, u11.Imag,
                                       angles.GlobalPhase, angles.Beta,
                                       angles.Gamma, angles.Delta];
                    }
                }
            }
        }
        return values;
    }

}
