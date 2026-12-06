from __future__ import annotations

from collections.abc import Collection
from typing import ClassVar

from sema import Entity


class Ontology:



    #used : ClassVar[Ontology]
    def __init__(self) -> None:
        self.entities: dict= {}

    def __getitem__(self, name: str):
        return self.entities[name]

    def __contains__(self, name: str) -> bool:
        return name in self.entities

    def clear(self) -> None:
        self.entities.clear()


    def clz(self,name, *parents,** fields ):
        entity = Entity(name, parents, fields, False, False)
        self.add(entity)
        return entity

    def clzd(self,name, *parents, ** fields ):
        entity = Entity(name, parents, fields, True, False)
        self.add(entity)
        return entity

    def inst(self, name, *parents, ** fields ):
        entity = Entity(name, parents, fields, False, True)
        self.add(entity)
        return entity

    def parents(self, entity):
        return entity.parents

    def field_values(self, entity):
        return list(entity.fields.values())

    def field_values_entities(self, entity: Entity) -> list[Entity]:
        return [value for value in entity.fields.values() if isinstance(value, Entity)]




    def check_entity(self, entity: Entity) -> None:
        """Raise TypeError unless the entity's parents are Entity objects."""
        parents = entity.parents
        if (
            not isinstance(parents, Collection)
            or isinstance(parents, (str, bytes, bytearray))
            or any(not isinstance(parent, Entity) for parent in parents)
        ):
            raise TypeError(
                f"Parents of {entity.name!r} in Ontology must be a collection of Entity objects."
            )

    def add(self, entity: Entity) -> None:
        self.check_entity(entity)
        self.entities[entity.name] = entity



    def recalc_all_children(self) -> None:
        """Rebuild direct child entity references from parent entity references."""
        children = {entity: [] for entity in self.entities.values()}
        for entity in self.entities.values():
            for parent in entity.parents:
                children[parent].append(entity)

        for entity in self.entities.values():
            object.__setattr__(entity, "children", tuple(children[entity]))

    def print_all(self) -> None:
        print("- - Ontology - -")
        """Print each entity on its own line using its string representation."""
        for entity in self.entities.values():
            print(entity)
        print("- - -")


    def is_reference(self, value: object) -> bool:
        return isinstance(value, str) and value.startswith(":")

    def resolve_reference(self, value):
        return self[value[1:]]

    def resolve_references(self, entity: Entity) -> None:
        """Replace this entity's ``:name`` parents and field values in place.

        Raise KeyError for a missing name before updating the entity.
        """
        pas = self.parents(entity)
        for pi in range(len(pas)):
            parent = pas[pi]
            if self.is_reference(parent):
                pas[pi] = self.resolve_reference(parent)

        fields = entity.fields.items()
        for name, value in fields:
            if self.is_reference(value):
                entity.fields[name] = self.resolve_reference(value)

    def resolve_references_all(self):
        for entity in self.entities.values():
            self.resolve_references(entity)



#Ontology.used = Ontology()

