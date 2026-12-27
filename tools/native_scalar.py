"""Bounded command-line access to the native Q# scalar toolkit."""
from argparse import ArgumentParser
from importlib.metadata import version
import json
import math
from pathlib import Path
import shutil
import tempfile


def number(value, bound):
    if type(value) not in (int, float):
        raise ValueError("expected a JSON number")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError("number out of range") from error
    if not math.isfinite(result) or abs(result) > bound:
        raise ValueError("number out of range")
    return result


def coefficients(raw):
    values = json.loads(raw)
    if not isinstance(values, list) or len(values) > 33:
        raise ValueError("expected an array of at most 33 coefficients")
    return [number(value, 1e6) for value in values]


def literal(value):
    # Render only already checked finite numbers, never original input text.
    raw = repr(value)
    if "e" in raw:
        mantissa, exponent = raw.split("e")
        if "." not in mantissa:
            mantissa += ".0"
        return mantissa + "e" + exponent
    return raw if "." in raw else raw + ".0"


def array(values):
    if not values:
        return "[]"
    return "[" + ", ".join(literal(value) for value in values) + "]"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("evaluate", "integrate", "differentiate", "multiply"))
    parser.add_argument("coefficients", help="JSON array of finite coefficients")
    parser.add_argument("--x", type=float)
    parser.add_argument("--other", help="JSON array for multiply")
    args = parser.parse_args()
    try:
        values = coefficients(args.coefficients)
        if args.operation == "evaluate":
            if args.x is None or args.other is not None:
                raise ValueError("evaluate requires --x and no --other")
            x = number(args.x, 1.0)
            expression = f"EvaluateChebyshevWithDerivative({array(values)}, {literal(x)})"
        elif args.operation == "multiply":
            if args.other is None or args.x is not None:
                raise ValueError("multiply requires --other and no --x")
            expression = f"MultiplyChebyshev({array(values)}, {array(coefficients(args.other))})"
        else:
            if args.x is not None or args.other is not None:
                raise ValueError("unexpected option")
            function = {"differentiate": "DifferentiateChebyshev",
                        "integrate": "IntegrateChebyshev"}[args.operation]
            expression = f"{function}({array(values)})"
    except (ValueError, TypeError) as error:
        parser.error(str(error))
    import qsharp
    if version("qsharp") != "1.26.0":
        parser.error("install the pinned runtime in requirements-native-scalar.txt")
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="fermion-native-cli-") as temp:
        project = Path(temp)
        (project / "src").mkdir()
        (project / "qsharp.json").write_text("{}\n", encoding="utf-8")
        shutil.copyfile(root / "src/Core/Math.qs", project / "src/Math.qs")
        qsharp.init(project_root=str(project))
        result = qsharp.eval("Fermion.Core." + expression)
    if args.operation == "evaluate":
        output = {"value": result[0], "derivative": result[1]}
    else:
        output = {"coefficients": result}
    print(json.dumps(output, allow_nan=False, sort_keys=True))


if __name__ == "__main__":
    main()
