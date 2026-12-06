from collections.abc import Iterator

from sema.dfs import Dfs, parents_default_fn
from sema.entity import Entity
from sema.ontology import Ontology


def common_field_values(pair: tuple[object, object]) -> Iterator[tuple[object, object]]:
    """Yield shared, non-None field value pairs in blueprint field order."""
    blueprint, instance = pair
    if not isinstance(blueprint, Entity) or not isinstance(instance, Entity):
        return

    for name, value in blueprint.fields.items():
        if value is not None and name in instance.fields:
            instance_value = instance.fields[name]
            if instance_value is not None:
                yield value, instance_value


class Validator:

    def descendant_by_entity_name_deep(
        self, ontology: Ontology, blueprint: Entity | str, field: Entity
    ) -> bool:
        """Return whether the field or any ancestor has the blueprint's name."""
        if isinstance(blueprint, str):
            blueprint = ontology[blueprint]

        dfs = Dfs(
            # An instance and its class may share a name but have different parents.
            node_to_id_fn=id,
            children_fn=parents_default_fn,
            continue_fn=lambda dfs, entry: entry[0].name != blueprint.name,
        )
        # DFS returns False as soon as it encounters the blueprint's name.
        return not dfs.dfs(field)

    def instance_deep(
        self, ontology: Ontology, blueprint: object, instance: object
    ) -> bool:
        """Return whether the instance satisfies every reachable blueprint constraint."""
        unresolved_reference = object()
        shallow_results: dict[tuple[int, int], bool] = {}

        def resolve_reference(value: object) -> object:
            if not isinstance(value, str) or not value.startswith(":"):
                return value
            try:
                entity = ontology[value[1:]]
            except KeyError:
                return unresolved_reference
            if isinstance(entity, Entity):
                return entity
            return unresolved_reference

        def resolve_pair(pair: tuple[object, object]) -> tuple[object, object]:
            expected, actual = pair
            if expected is None:
                return pair
            return resolve_reference(expected), resolve_reference(actual)

        def pair_id(pair: tuple[object, object]) -> tuple[int, int]:
            return id(pair[0]), id(pair[1])

        def visit(_dfs: Dfs, pair: tuple[object, object], _ctx: object) -> None:
            # Leave the DFS result as None while this pair is active on the stack.
            expected, actual = pair
            shallow_results[pair_id(pair)] = (
                expected is not unresolved_reference
                and actual is not unresolved_reference
                and self.validate_shallow(expected, actual)
            )

        def validated_children(pair: tuple[object, object]) -> Iterator[tuple[object, object]]:
            if shallow_results[pair_id(pair)]:
                for child in common_field_values(pair):
                    yield resolve_pair(child)

        def aggregate(pair: tuple[object, object], results: list[bool | None]) -> bool:
            return shallow_results[pair_id(pair)] and all(
                result is None or result for result in results
            )

        dfs = Dfs(
            node_to_id_fn=pair_id,
            children_fn=validated_children,
            visit_fn=visit,
            aggregate_fn=aggregate,
            continue_fn=lambda _dfs, _entry: True,
        )
        dfs.dfs(resolve_pair((blueprint, instance)))
        return dfs.last_result()

    def validate_shallow(self, blueprint: object, instance: object) -> bool:
        """Check a pair's required field presence or primitive equality."""
        if blueprint is None:
            return True
        if instance is None:
            return False

        if isinstance(blueprint, Entity):
            if not isinstance(instance, Entity):
                return False
            return all(
                value is None or instance.fields.get(name) is not None
                for name, value in blueprint.fields.items()
            )

        if isinstance(instance, Entity):
            return False
        return self.validate_primitive_shallow(blueprint, instance)


    def validate_primitive_shallow(self, blueprint: object, instance: object) -> bool:
        """Compare two primitive values for equality."""
        return blueprint == instance


    def known_parents_shallow(self, entity, entities):
        missing = set(entity.parents) - entities.keys()
        if missing:
            return f"Unknown parents of {entity.name}: {sorted(missing)}"


    def no_double_parents_shallow(self, entity,entities):
        if len(entity.parents) != len(set(entity.parents)):
            return f"Duplicate parents of {entity.name}"


    def no_disjoint_parents_deep(self, entity, entities):
        for axis in (
            node for node in entities.values()
            if node.disjoint_children
        ):
            branches = {
                child.name
                for child in Ontology.children(axis.name)
                if any(
                    Ontology.is_a(parent, child.name)
                    for parent in entity.parents
                )
            }

            if len(branches) > 1:
                return  f"{entity.name} combines disjoint branches of {axis.name}: {sorted(branches)}"


    def validate(self, entity, entities):
        err = self.validate_parents(entity,entities)
        if err:
            return err

    def validate_parents(self, entity,entities) -> None:
        err = self.known_parents_shallow(entity,entities)
        if err:
            return err
        err = self.no_double_parents_shallow(entity,entities)
        if err:
            return err

        err = self.no_disjoint_parents_deep(entity,entities)
        if err:
            return err
        # all good
        return None




