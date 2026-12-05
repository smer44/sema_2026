from collections.abc import Collection

from .entity import Entity


class OntologyByNames:
    '''
    This ontology operates with entities whose
    parents are string names and actual entities
    should be resolved in entities dictionary
    '''
    def __init__(self) -> None:
        self.entities: dict= {}

    def __getitem__(self, name: str):
        return self.entities[name]

    def __contains__(self, name: str) -> bool:
        return name in self.entities

    def clear(self) -> None:
        self.entities.clear()


    def children(self, entity):
        return [self[name] for name in entity.children ]

    def parents(self, entity):
        return [self[name] for name in entity.parents ]

    def check_entity(self, entity: Entity) -> None:
        """Raise TypeError unless the entity's parents are string names."""
        parents = entity.parents
        if (
            not isinstance(parents, Collection)
            or isinstance(parents, (str, bytes, bytearray))
            or any(not isinstance(parent, str) for parent in parents)
        ):
            raise TypeError(
                f"Parents of {entity.name!r} in OntologyByNames must be a collection of string names."
            )

    def add(self, entity: Entity) -> None:
        self.check_entity(entity)
        self.entities[entity.name] = entity


    def recalc_all_children(self) -> None:
        """Rebuild each entity's direct child names from all parent links."""
        children = {name: [] for name in self.entities}
        for entity in self.entities.values():
            for parent in entity.parents:
                children[parent].append(entity.name)

        for name, entity in self.entities.items():
            object.__setattr__(entity, "children", tuple(children[name]))
