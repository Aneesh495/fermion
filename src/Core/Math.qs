namespace Fermion.Core {
    open Std.Intrinsic;
    open Std.Math;
    open Std.Convert;
    open Std.Arrays;

    // Complex number representation
    struct ComplexNum {
        Real : Double,
        Imag : Double
    }

    // 2x2 Unitary matrix decomposition parameters (ZYZ Euler angles)
    // U = e^(i * GlobalPhase) * Rz(Beta) * Ry(Gamma) * Rz(Delta)
    struct EulerAngles {
        GlobalPhase : Double,
        Beta : Double,
        Gamma : Double,
        Delta : Double
    }

    // Rational fraction approximation p / q
    struct RationalFraction {
        Numerator : Int,
        Denominator : Int
    }

    function ComplexZero() : ComplexNum {
        return ComplexNum(0.0, 0.0);
    }

    function ComplexOne() : ComplexNum {
        return ComplexNum(1.0, 0.0);
    }

    function ComplexI() : ComplexNum {
        return ComplexNum(0.0, 1.0);
    }

    function ComplexAdd(a : ComplexNum, b : ComplexNum) : ComplexNum {
        return ComplexNum(a.Real + b.Real, a.Imag + b.Imag);
    }

    function ComplexSub(a : ComplexNum, b : ComplexNum) : ComplexNum {
        return ComplexNum(a.Real - b.Real, a.Imag - b.Imag);
    }

    function ComplexMul(a : ComplexNum, b : ComplexNum) : ComplexNum {
        return ComplexNum(
            a.Real * b.Real - a.Imag * b.Imag,
            a.Real * b.Imag + a.Imag * b.Real
        );
    }

    function ComplexScale(c : ComplexNum, s : Double) : ComplexNum {
        return ComplexNum(c.Real * s, c.Imag * s);
    }

    function ComplexConj(c : ComplexNum) : ComplexNum {
        return ComplexNum(c.Real, -c.Imag);
    }

    function ComplexNormSq(c : ComplexNum) : Double {
        return c.Real * c.Real + c.Imag * c.Imag;
    }

    function ComplexModulus(c : ComplexNum) : Double {
        // Scale before forming squares: the modulus can be representable
        // even when the squared modulus underflows or overflows.
        let ar = AbsD(c.Real);
        let ai = AbsD(c.Imag);
        let scale = ar >= ai ? ar | ai;
        if (scale == 0.0) {
            return 0.0;
        }
        let x = ar / scale;
        let y = ai / scale;
        return scale * Sqrt(x * x + y * y);
    }

    function ComplexPhase(c : ComplexNum) : Double {
        return ArcTan2(c.Imag, c.Real);
    }

    // Clenshaw recurrence for evaluating Chebyshev polynomial expansions:
    // P(x) = c_0/2 + sum_{k=1}^N c_k T_k(x)
    function EvaluateChebyshev(coeffs : Double[], x : Double) : Double {
        let n = Length(coeffs);
        if (n == 0) {
            return 0.0;
        }
        if (n == 1) {
            return coeffs[0] * 0.5;
        }

        mutable b_next = 0.0;
        mutable b_curr = 0.0;
        mutable b_prev = 0.0;

        for k in n - 1..-1..1 {
            set b_prev = b_curr;
            set b_curr = 2.0 * x * b_curr - b_next + coeffs[k];
            set b_next = b_prev;
        }

        return coeffs[0] * 0.5 + x * b_curr - b_next;
    }

    // Value and first derivative of a finite Chebyshev series with
    // the same half-weighted constant term as EvaluateChebyshev.
    // Differentiate the Clenshaw recurrence, rather than subtracting
    // nearby floating-point evaluations.
    function EvaluateChebyshevWithDerivative(coeffs : Double[], x : Double) : (Double, Double) {
        let n = Length(coeffs);
        if (n == 0) {
            return (0.0, 0.0);
        }
        mutable b1 = 0.0;
        mutable b2 = 0.0;
        mutable d1 = 0.0;
        mutable d2 = 0.0;
        for k in n - 1..-1..1 {
            let b0 = 2.0 * x * b1 - b2 + coeffs[k];
            let d0 = 2.0 * b1 + 2.0 * x * d1 - d2;
            set b2 = b1;
            set b1 = b0;
            set d2 = d1;
            set d1 = d0;
        }
        return (coeffs[0] * 0.5 + x * b1 - b2, b1 + x * d1 - d2);
    }

    // Coefficients of the antiderivative anchored at zero, using the
    // half-weighted constant convention of EvaluateChebyshev.
    // T_0 integrates to T_1; T_1 integrates to T_2/4 plus a constant;
    // for k >= 2, integral(T_k) = T_(k+1)/(2(k+1)) - T_(k-1)/(2(k-1)).
    function IntegrateChebyshev(coeffs : Double[]) : Double[] {
        let n = Length(coeffs);
        if (n == 0) {
            return [];
        }
        mutable result = [0.0, size = n + 1];
        set result w/= 1 <- coeffs[0] * 0.5;
        if (n > 1) {
            set result w/= 2 <- coeffs[1] * 0.25;
        }
        for k in 2..n - 1 {
            set result w/= k + 1 <- result[k + 1] + coeffs[k] / (2.0 * IntAsDouble(k + 1));
            set result w/= k - 1 <- result[k - 1] - coeffs[k] / (2.0 * IntAsDouble(k - 1));
        }
        set result w/= 0 <- -2.0 * EvaluateChebyshev(result, 0.0);
        return result;
    }

    // Derivative coefficients in the same half-weighted constant
    // convention. A descending two-step recurrence is linear in degree.
    // A constant (or empty series) has the empty derivative.
    function DifferentiateChebyshev(coeffs : Double[]) : Double[] {
        let n = Length(coeffs);
        if (n <= 1) {
            return [];
        }
        mutable result = [0.0, size = n - 1];
        for k in n - 2..-1..0 {
            let carry = k + 2 < n - 1 ? result[k + 2] | 0.0;
            set result w/= k <- carry + 2.0 * IntAsDouble(k + 1) * coeffs[k + 1];
        }
        return result;
    }

    // Multiply two finite series directly in the Chebyshev basis using
    // T_i T_j = (T_(i+j) + T_|i-j|)/2. The stored constant coefficient
    // is twice the ordinary T_0 coefficient.
    function MultiplyChebyshev(left : Double[], right : Double[]) : Double[] {
        let n = Length(left);
        let m = Length(right);
        if (n == 0 or m == 0) {
            return [];
        }
        mutable result = [0.0, size = n + m - 1];
        // Cache nonzero right support in its original order. For finite
        // coefficients zero products cannot change the accumulated values.
        mutable rightSupport = [0, size = m];
        mutable rightCount = 0;
        for j in 0..m - 1 {
            let b = j == 0 ? right[j] * 0.5 | right[j];
            if b != 0.0 {
                set rightSupport w/= rightCount <- j;
                set rightCount += 1;
            }
        }
        for i in 0..n - 1 {
            let a = i == 0 ? left[i] * 0.5 | left[i];
            if a != 0.0 {
                for slot in 0..rightCount - 1 {
                    let j = rightSupport[slot];
                    let b = j == 0 ? right[j] * 0.5 | right[j];
                    let term = a * b * 0.5;
                    let sumIndex = i + j;
                    let diffIndex = i >= j ? i - j | j - i;
                    set result w/= sumIndex <- result[sumIndex] + term;
                    set result w/= diffIndex <- result[diffIndex] + term;
                }
            }
        }
        set result w/= 0 <- 2.0 * result[0];
        return result;
    }

    // Direct computation of Chebyshev polynomial T_k(x)
    function ChebyshevT(k : Int, x : Double) : Double {
        if (k == 0) {
            return 1.0;
        }
        if (k == 1) {
            return x;
        }
        mutable t_prev = 1.0;
        mutable t_curr = x;
        for _ in 2..k {
            let t_next = 2.0 * x * t_curr - t_prev;
            set t_prev = t_curr;
            set t_curr = t_next;
        }
        return t_curr;
    }

    // Continued fraction expansion to compute rational convergents p_k / q_k
    // Used in quantum phase estimation to extract the exact eigenphase
    function ContinuedFractionConvergent(phase : Double, maxDenominator : Int) : RationalFraction {
        mutable p0 = 0;
        mutable q0 = 1;
        mutable p1 = 1;
        mutable q1 = 0;

        mutable rem = phase;
        mutable p2 = 0;
        mutable q2 = 0;

        for _ in 0..20 {
            let a = Floor(rem);
            let aInt = a;

            set p2 = aInt * p1 + p0;
            set q2 = aInt * q1 + q0;

            if (q2 > maxDenominator) {
                return RationalFraction(p1, q1);
            }

            let diff = rem - IntAsDouble(aInt);
            if (AbsD(diff) < 1.0e-12) {
                return RationalFraction(p2, q2);
            }

            set rem = 1.0 / diff;
            set p0 = p1;
            set q0 = q1;
            set p1 = p2;
            set q1 = q2;
        }

        return RationalFraction(p2, q2);
    }

    // Hamming weight (number of set bits in an integer)
    function HammingWeight(val : Int) : Int {
        mutable count = 0;
        mutable v = val;
        for _ in 0..62 {
            if ((v &&& 1) == 1) {
                set count += 1;
            }
            set v = v >>> 1;
            if (v == 0) {
                return count;
            }
        }
        return count;
    }

    // Parity of an integer (0 for even number of 1s, 1 for odd)
    function IntegerParity(val : Int) : Int {
        return HammingWeight(val) % 2;
    }

    // Binary reflected Gray code of an integer
    function GrayCode(n : Int) : Int {
        return n ^^^ (n >>> 1);
    }

    // Decomposes a general single-qubit unitary U into ZYZ Euler rotation angles
    // U = [[u00, u01], [u10, u11]]
    function DecomposeZYZ(u00 : ComplexNum, u01 : ComplexNum, u10 : ComplexNum, u11 : ComplexNum) : EulerAngles {
        let c = ComplexModulus(u00);
        let s = ComplexModulus(u10);
        let gamma = 2.0 * ArcTan2(s, c);

        // In the Rz(beta) Ry(gamma) Rz(delta) convention, the
        // diagonal phases determine alpha and beta+delta. At either
        // singular endpoint, choose delta=0 and use the nonzero pair.
        if c == 0.0 {
            let phase01 = ComplexPhase(u01);
            let phase10 = ComplexPhase(u10);
            let alpha = 0.5 * (phase01 + phase10 - PI());
            return EulerAngles(alpha, phase10 - phase01 + PI(), gamma, 0.0);
        }
        let phase00 = ComplexPhase(u00);
        let phase11 = ComplexPhase(u11);
        let alpha = 0.5 * (phase00 + phase11);
        if s == 0.0 {
            return EulerAngles(alpha, phase11 - phase00, gamma, 0.0);
        }
        let phase10 = ComplexPhase(u10);
        return EulerAngles(alpha, phase10 - phase00, gamma, phase11 - phase10);
    }

    // Givens rotation angle between two real components: theta such that
    // [ cos(theta) -sin(theta) ] [ a ] = [ sqrt(a^2 + b^2) ]
    // [ sin(theta)  cos(theta) ] [ b ]   [       0        ]
    function GivensAngle(a : Double, b : Double) : Double {
        if (AbsD(b) < 1.0e-14) {
            return 0.0;
        }
        return ArcTan2(-b, a);
    }
}
