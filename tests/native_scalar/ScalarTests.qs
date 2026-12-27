namespace Fermion.NativeScalar {
    open Std.Convert;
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
}
