"""Recursive parent application and intersection of Sema field constraints."""

from __future__ import annotations

from dataclasses import replace

from .entity import Entity
from .intersect_primitive import (
    EMPTY,
    _compact_options,
    _intersect_scalar,
    _is_empty,
    _is_interval,
    _is_reference,
    _is_union,
    _union_options,
    intersect_interval as _intersect_interval,
    is_primitive_pair as is_primitive_pair,
    is_subset_primitive as _is_subset_primitive,
    simplify_set as _simplify_set,
)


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
    return _legacy_result(_intersect_scalar(left, right))


def intersect_interval(left: object, right: object) -> object:
    """Intersect intervals or numbers with the recursive API's empty result."""
    return _legacy_result(_intersect_interval(left, right))


intersect_inverval = intersect_interval


def is_subset_primitive(a: object, b: object) -> bool:
    """Return whether the first constraint contains the second."""
    return _is_subset_primitive(a, b)


def simplify_set(value: tuple) -> tuple | set:
    """Flatten an `or` tuple and keep only its nonempty, uncovered options."""
    return _legacy_result(_simplify_set(value))


def _legacy_result(result: object) -> object:
    return set() if result is EMPTY else result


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
    result = _compact_options(
        option for intersection in intersections for option in _union_options(intersection)
    )
    return _legacy_result(result)


def _resolve_reference(value: object, onto) -> object:
    if onto is not None and _is_reference(value):
        name = value[1:]
        if name in onto:
            return onto[name]
    return value
