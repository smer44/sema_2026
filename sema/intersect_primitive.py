"""Intersect primitive Sema constraints and minimize their alternatives."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from itertools import chain
from math import ceil, floor, inf
from numbers import Real


EMPTY = ("empty",)
_INTERVAL_OPERATORS = {"..", "..N", "<", "<N", "<=", "<=N", ">", ">N", ">=", ">=N"}

# The second item orders a bound just below, at, or just above its value.
_Bound = tuple[Real, int]
_IntervalBounds = tuple[_Bound, _Bound, bool]


def is_primitive_pair(left: object, right: object) :
    return not _is_reference(left) and not _is_reference(right)


def intersect_primitive_deep(left: object, right: object) -> object:
    """Intersect literals, intervals, or any combination of `or` alternatives."""
    if not (_is_union(left) or _is_union(right)):
        return intersect_primitive_shallow(left, right)

    left_options = tuple(_union_options(left))
    right_options = tuple(_union_options(right))
    for option in chain(left_options, right_options):
        _check_supported(option)

    return _compact_options(
        intersect_primitive_shallow(left_option, right_option)
        for right_option in right_options
        for left_option in left_options
    )


def intersect_primitive_shallow(left: object, right: object) -> object:
    """Intersect two literals or intervals, with None as unrestricted."""
    _check_supported(left)
    _check_supported(right)

    left_is_interval = _is_interval(left)
    right_is_interval = _is_interval(right)
    if (left_is_interval or right_is_interval) and left is not None and right is not None:
        overlap = intersect_interval(left, right)
        if overlap is EMPTY or (left_is_interval and right_is_interval):
            return overlap
        return right if left_is_interval else left

    if _is_empty(left) or _is_empty(right):
        return EMPTY
    return _intersect_scalar(left, right)


def _intersect_scalar(left: object, right: object) -> object:
    _check_boolean_pair(left, right)
    if left is None:
        return right
    if right is None or left == right:
        return left
    return EMPTY


def _check_supported(value: object) -> None:
    if isinstance(value, (list, set, frozenset, dict)):
        raise TypeError(f"Unsupported primitive constraint type: {type(value).__name__}")


def _is_mixed_boolean_pair(left: object, right: object) -> bool:
    return isinstance(left, bool) != isinstance(right, bool)


def _check_boolean_pair(left: object, right: object) -> None:
    if _is_mixed_boolean_pair(left, right):
        other = right if isinstance(left, bool) else left
        if other is not None and other != EMPTY:
            raise TypeError(
                f"Cannot intersect a boolean with a non-boolean constraint ({type(other).__name__})"
            )


def is_subset_primitive(container: object, candidate: object) -> bool:
    """Return whether the first constraint contains the second."""
    if container is None or _is_empty(candidate):
        return True
    if _is_union(candidate):
        return all(is_subset_primitive(container, option) for option in candidate[1:])
    if _is_union(container):
        return any(is_subset_primitive(option, candidate) for option in container[1:])
    if _is_mixed_boolean_pair(container, candidate):
        return False
    if _is_interval(container) or _is_interval(candidate):
        return _interval_contains(container, candidate)
    return container is candidate or container == candidate


def simplify_set(value: tuple) -> tuple:
    """Flatten an `or` tuple and keep only its nonempty, uncovered options."""
    return _compact_options(_union_options(value))


def _compact_options(candidates: Iterable[object]) -> tuple:
    options = []
    for candidate in candidates:
        if _is_empty(candidate) or any(
            is_subset_primitive(option, candidate) for option in options
        ):
            continue
        options = [
            option for option in options if not is_subset_primitive(candidate, option)
        ]
        options.append(candidate)
    return ("or", *options) if options else EMPTY


def _union_options(value: object) -> Iterator[object]:
    if _is_union(value):
        for option in value[1:]:
            yield from _union_options(option)
    else:
        yield value


def _is_union(value: object) -> bool:
    return isinstance(value, tuple) and bool(value) and value[0] == "or"


def _is_empty(value: object) -> bool:
    if isinstance(value, (set, frozenset)):
        return not value
    if isinstance(value, tuple) and value == EMPTY:
        return True
    if _is_union(value):
        return len(value) == 1
    if _is_interval(value):
        interval = _as_interval(value)
        return interval is None or interval[0] > interval[1]
    return False


def _is_reference(value: object) -> bool:
    return isinstance(value, str) and value.startswith(":")


def _is_interval(value: object) -> bool:
    return (
        isinstance(value, tuple)
        and bool(value)
        and isinstance(value[0], str)
        and (
            (len(value) in (2, 3) and value[0] in _INTERVAL_OPERATORS)
            or (
                len(value) == 5
                and value[0] == ".."
                and isinstance(value[3], bool)
                and isinstance(value[4], bool)
            )
        )
    )


def _is_number(value: object) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and -inf < value < inf


def _integer_interval(lower_bound: _Bound, upper_bound: _Bound) -> _IntervalBounds:
    lower, lower_side = lower_bound
    upper, upper_side = upper_bound
    if lower != -inf:
        lower = floor(lower) + 1 if lower_side else ceil(lower)
    if upper != inf:
        upper = ceil(upper) - 1 if upper_side else floor(upper)
    return (lower, 0), (upper, 0), True


def _as_interval(value: object) -> _IntervalBounds | None:
    if _is_number(value):
        return (value, 0), (value, 0), False
    if not _is_interval(value):
        return None

    operator, *arguments = value
    integers = operator.endswith("N")
    operator = operator.removesuffix("N")
    match (operator, arguments):
        case ("..", [lower, upper]) if _is_number(lower) and _is_number(upper):
            bounds = (lower, 0), (upper, 0)
        case ("..", [lower, upper, bool() as lower_closed, bool() as upper_closed]) if (
            not integers and _is_number(lower) and _is_number(upper)
        ):
            bounds = (lower, int(not lower_closed)), (upper, -int(not upper_closed))
        case ("<" | "<=", [upper]) if _is_number(upper):
            bounds = (-inf, 0), (upper, -1 if operator == "<" else 0)
        case (">" | ">=", [lower]) if _is_number(lower):
            bounds = (lower, 1 if operator == ">" else 0), (inf, 0)
        case _:
            return None
    return _integer_interval(*bounds) if integers else (*bounds, False)


def intersect_interval(left: object, right: object) -> object:
    """Intersect intervals or numbers, preserving real endpoint inclusivity.

    A bounded real result with an open endpoint uses the extended tuple
    ("..", lower, upper, lower_closed, upper_closed).
    """
    _check_boolean_pair(left, right)
    left_interval = _as_interval(left)
    right_interval = _as_interval(right)
    if left_interval is None or right_interval is None:
        return EMPTY

    left_lower, left_upper, left_integers = left_interval
    right_lower, right_upper, right_integers = right_interval
    lower_bound = max(left_lower, right_lower)
    upper_bound = min(left_upper, right_upper)
    integers = left_integers or right_integers
    if integers:
        lower_bound, upper_bound, _ = _integer_interval(lower_bound, upper_bound)
    if lower_bound > upper_bound:
        return EMPTY
    if lower_bound == upper_bound:
        return lower_bound[0]

    lower, lower_side = lower_bound
    upper, upper_side = upper_bound
    if integers:
        if lower == -inf:
            return ("<N", upper + 1)
        if upper == inf:
            return (">N", lower - 1)
        return ("..N", lower, upper)
    if lower == -inf:
        return ("<" if upper_side else "<=", upper)
    if upper == inf:
        return (">" if lower_side else ">=", lower)
    if lower_side or upper_side:
        return ("..", lower, upper, lower_side == 0, upper_side == 0)
    return ("..", lower, upper)


def _interval_contains(container: object, candidate: object) -> bool:
    """Check numeric inclusion, including the empty subset from reversed bounds."""
    outer = _as_interval(container)
    inner = _as_interval(candidate)
    if outer is None or inner is None:
        return False

    outer_lower, outer_upper, outer_integers = outer
    inner_lower, inner_upper, inner_integers = inner
    if inner_lower > inner_upper:
        return True
    if outer_lower > inner_lower or inner_upper > outer_upper:
        return False
    if not outer_integers or inner_integers:
        return True
    return inner_lower == inner_upper and inner_lower[0] == floor(inner_lower[0])
