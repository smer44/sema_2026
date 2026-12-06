from .dfs import Dfs, parents_default_fn
from .entity import Entity





def copy_absent_fields(parent, child):
    if child is not None:
        for key, value in parent.fields.items():
            if key not in child.fields:
                child.fields[key] = value





class ParentApplier:

    def apply_deep(self,onto, entity: Entity) -> None:
        """Add missing fields from resolved parent references to this entity."""
        if entity.are_parents_applied:
            return

        inherited_fields = {}

        def copy_all_absent_fields(entity, child_results_unused):
            for parent in onto.parents(entity):
                copy_absent_fields(parent, entity)
            entity.are_parents_applied = True

        def fields_then_parents_children_fn(entity: Entity, ):
            """Snapshot an entity's dependencies in the stack order used by DFS."""
            if entity.are_parents_applied:
                return ()
            return (*onto.field_values_entities(entity), *onto.parents(entity))


        dfs = Dfs(
            node_to_id_fn=id,
            children_fn=fields_then_parents_children_fn,
            #visit_fn=copy_absent_fields,
            aggregate_fn=copy_all_absent_fields,
            continue_fn=lambda _dfs, _entry: True,
        )
        dfs.dfs(entity)

