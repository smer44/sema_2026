"""Construct an ontology from directed parent-to-child name pairs."""

from collections.abc import Iterable

from .ontology import Ontology


def import_pairs(pairs: Iterable[tuple[str, str]]) -> Ontology:
    """Return an ontology with entity references for the supplied relationships.

    Each pair is ``(parent_name, child_name)``. A parent whose name starts
    with the case-sensitive prefix ``"By"`` has disjoint children; its name
    is preserved. Repeated relationships are included only once, with names
    and parent links kept in their first-occurrence order.

    Relationships may arrive in any order, including cycles. All entities
    are classes, and both their parent and child references are populated.
    """
    parents_by_name: dict[str, dict[str, None]] = {}
    parent_names: set[str] = set()
    for parent_name, child_name in pairs:
        parents_by_name.setdefault(parent_name, {})
        parents_by_name.setdefault(child_name, {})[parent_name] = None
        parent_names.add(parent_name)

    ontology = Ontology()
    for name in parents_by_name:
        if name in parent_names and name.startswith("By"):
            ontology.clzd(name)
        else:
            ontology.clz(name)

    # Entities are frozen. Resolve references only after all entities exist,
    # so arbitrary pair order and cycles share the same canonical objects.
    for name, parent_names_for_entity in parents_by_name.items():
        object.__setattr__(
            ontology[name],
            "parents",
            tuple(ontology[parent] for parent in parent_names_for_entity),
        )
    ontology.recalc_all_children()
    return ontology
