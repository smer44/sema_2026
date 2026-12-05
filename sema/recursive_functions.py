"""Recursive parent application and intersection of Sema field constraints."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import replace
from math import ceil, floor, inf
from numbers import Real
from typing import NamedTuple

from .entity import Entity


def apply_parent_deep(onto, entity: Entity) -> None:
    """Apply parents to an entity and its entity-valued fields in place."""
    stack: set[int] = set()

    def apply(current: Entity) -> None:
        # A class and an instance can share a name and compare equal.
        identity = id(current)
        if current.are_parents_applied or identity in stack:
            return

        stack.add(identity)
        try:
            parents = tuple(onto.parents(current))
            for parent in parents:
                apply(parent)
            for value in current.fields.values():
                apply_field(value)

            fields = current.fields.copy()
            for parent in parents:
                _merge_fields(fields, parent.fields, onto, {})
            current.fields.update(fields)
            object.__setattr__(current, "are_parents_applied", True)
        finally:
            stack.remove(identity)

    def apply_field(value: object) -> None:
        if _is_union(value):
            for option in value[1:]:
                apply_field(option)
        else:
            value = _resolve_reference(value, onto)
            if isinstance(value, Entity):
                apply(value)

    apply(entity)


def intersect_deep(left: object, right: object, *, onto=None) -> object:
    """Intersect constraints, resolving `:Name` references if given an ontology."""
    return _intersect_deep(left, right, onto, {})


def intersect_deep_entity(left: Entity, right: Entity, *, onto=None) -> Entity | set:
    """Merge two entities' field constraints into a copy of the left entity."""
    return _intersect_deep_entity(left, right, onto, {})


def intersect_deep_set(left: object, right: object, *, onto=None) -> object:
    """Intersect the options of an `or` tuple with a value or another `or` tuple."""
    return _intersect_deep_set(left, right, onto, {})


def intersect_primitive(left: object, right: object) -> object:
    """Intersect scalar literals, using None as an unrestricted constraint."""
    if left is None:
        return right
    if right is None or _same_primitive(left, right):
        return left
    return set()


def is_subset_primitive(a: object, b: object) -> bool:
    """Return whether the simplified constraint a contains b."""
    if a is None or _is_empty(b):
        return True
    if _is_union(b):
        return all(is_subset_primitive(a, option) for option in b[1:])
    if _is_union(a):
        return any(is_subset_primitive(option, b) for option in a[1:])
    if _is_interval(a) or _is_interval(b):
        return _interval_contains(a, b)
    return (
        a is b
        or (_is_reference(a) and _is_reference(b) and a == b)
        or _same_primitive(a, b)
    )


def simplify_set(value: tuple) -> tuple | set:
    """Flatten an `or` tuple and keep only its nonempty, uncovered options."""
    return _compact_options(_union_options(value))


def _compact_options(candidates: Iterable[object]) -> tuple | set:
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
    return ("or", *options) if options else set()


def _intersect_deep(left, right, onto, active):
    if _is_empty(left) or _is_empty(right):
        return set()
    if left is None:
        return right
    if right is None:
        return left
    if _is_union(left) or _is_union(right):
        return _intersect_deep_set(left, right, onto, active)
    if _is_interval(left) or _is_interval(right):
        return intersect_interval(left, right)

    left = _resolve_reference(left, onto)
    right = _resolve_reference(right, onto)
    if isinstance(left, Entity) and isinstance(right, Entity):
        return _intersect_deep_entity(left, right, onto, active)
    if _is_reference(left) and _is_reference(right) and left == right:
        return left
    return intersect_primitive(left, right)


def _intersect_deep_entity(left, right, onto, active):
    pair = id(left), id(right)
    if pair in active:
        return active[pair]

    # Register the result before descending so cyclic fields can point to it.
    result = replace(left, fields=left.fields.copy())
    active[pair] = result
    try:
        _merge_fields(result.fields, right.fields, onto, active)
        if any(_is_empty(value) for value in result.fields.values()):
            return set()
        if left.are_parents_applied and right.are_parents_applied:
            object.__setattr__(result, "are_parents_applied", True)
        return result
    finally:
        del active[pair]


def _merge_fields(fields, other_fields, onto, active) -> None:
    for name, value in other_fields.items():
        if name in fields:
            value = _intersect_deep(fields[name], value, onto, active)
        fields[name] = value


def _intersect_deep_set(left, right, onto, active):
    left_options = tuple(_union_options(left))
    intersections = (
        _intersect_deep(left_option, right_option, onto, active)
        for right_option in _union_options(right)
        for left_option in left_options
    )
    return _compact_options(
        option for intersection in intersections for option in _union_options(intersection)
    )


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
    if _is_union(value):
        return len(value) == 1
    if _is_interval(value):
        interval = _as_interval(value)
        return interval is None or interval.lower > interval.upper
    return False


def _is_reference(value: object) -> bool:
    return isinstance(value, str) and value.startswith(":")


def _resolve_reference(value: object, onto) -> object:
    if onto is not None and _is_reference(value):
        name = value[1:]
        if name in onto:
            return onto[name]
    return value


def _same_primitive(left: object, right: object) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, str) and isinstance(right, str):
        return not _is_reference(left) and not _is_reference(right) and left == right
    return isinstance(left, Real) and isinstance(right, Real) and left == right


_INTERVAL_OPERATORS = {"..", "..N", "<", "<N", ">", ">N"}


class _Interval(NamedTuple):
    # The second item orders a bound just below, at, or just above its value.
    lower: tuple[Real, int]
    upper: tuple[Real, int]
    integers: bool = False


def _is_interval(value: object) -> bool:
    return (
        isinstance(value, tuple)
        and len(value) > 0
        and isinstance(value[0], str)
        and value[0] in _INTERVAL_OPERATORS
    )


def _is_number(value: object) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and -inf < value < inf


def _integer_interval(interval: _Interval) -> _Interval:
    lower, lower_side = interval.lower
    upper, upper_side = interval.upper
    if lower != -inf:
        lower = floor(lower) + 1 if lower_side else ceil(lower)
    if upper != inf:
        upper = ceil(upper) - 1 if upper_side else floor(upper)
    return _Interval((lower, 0), (upper, 0), True)


def _as_interval(value: object) -> _Interval | None:
    if _is_number(value):
        return _Interval((value, 0), (value, 0))
    if not _is_interval(value):
        return None

    operator, *arguments = value
    integers = operator.endswith("N")
    match (operator.removesuffix("N"), arguments):
        case ("..", [lower, upper]) if _is_number(lower) and _is_number(upper):
            interval = _Interval((lower, 0), (upper, 0))
        case ("..", [lower, upper, bool() as lower_closed, bool() as upper_closed]) if (
            not integers and _is_number(lower) and _is_number(upper)
        ):
            interval = _Interval((lower, int(not lower_closed)), (upper, -int(not upper_closed)))
        case ("<", [upper]) if _is_number(upper):
            interval = _Interval((-inf, 0), (upper, -1))
        case (">", [lower]) if _is_number(lower):
            interval = _Interval((lower, 1), (inf, 0))
        case _:
            return None
    return _integer_interval(interval) if integers else interval


def intersect_interval(left: object, right: object) -> object:
    """Intersect intervals or numbers, preserving strict real endpoints.

    A bounded real result with an open endpoint uses the extended tuple
    ("..", lower, upper, lower_closed, upper_closed).
    """
    left_interval = _as_interval(left)
    right_interval = _as_interval(right)
    if left_interval is None or right_interval is None:
        return set()

    common = _Interval(
        max(left_interval.lower, right_interval.lower),
        min(left_interval.upper, right_interval.upper),
        left_interval.integers or right_interval.integers,
    )
    if common.integers:
        common = _integer_interval(common)
    if common.lower > common.upper:
        return set()
    if common.lower == common.upper:
        return common.lower[0]

    lower, lower_side = common.lower
    upper, upper_side = common.upper
    if common.integers:
        if lower == -inf:
            return ("<N", upper + 1)
        if upper == inf:
            return (">N", lower - 1)
        return ("..N", lower, upper)
    if lower == -inf:
        return ("<", upper)
    if upper == inf:
        return (">", lower)
    if lower_side or upper_side:
        return ("..", lower, upper, lower_side == 0, upper_side == 0)
    return ("..", lower, upper)


def _interval_contains(container: object, candidate: object) -> bool:
    """Check numeric inclusion, including the empty subset from reversed bounds."""
    outer = _as_interval(container)
    inner = _as_interval(candidate)
    if outer is None or inner is None:
        return False
    if inner.lower > inner.upper:
        return True
    if outer.lower > inner.lower or inner.upper > outer.upper:
        return False
    if not outer.integers or inner.integers:
        return True
    return inner.lower == inner.upper and inner.lower[0] == floor(inner.lower[0])


intersect_inverval = intersect_interval
