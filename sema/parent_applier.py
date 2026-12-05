from .dfs import Dfs, parents_default_fn
from .entity import Entity


def fields_then_parents_children_fn(onto, entity: Entity, ) -> tuple[Entity | str, ...]:
    """Snapshot an entity's dependencies in the stack order used by DFS."""

    return (*onto.field_values(entity), *onto.parents(entity))


class ParentApplier:
    def apply_deep(self, entity: Entity) -> None:
        """Add missing fields from resolved parent references to this entity."""
        if entity.are_parents_applied:
            return

        inherited_fields = {}

        def collect_fields(_dfs, ancestor, child):
            if child is not None:
                for name, value in ancestor.fields.items():
                    inherited_fields.setdefault(name, value)

        dfs = Dfs(
            node_to_id_fn=id,
            children_fn=parents_default_fn,
            visit_fn=collect_fields,
            continue_fn=lambda _dfs, _entry: True,
        )
        dfs.dfs(entity)

        for name, value in inherited_fields.items():
            entity.fields.setdefault(name, value)
        object.__setattr__(entity, "are_parents_applied", True)
