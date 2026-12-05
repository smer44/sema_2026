from __future__ import annotations

from dataclasses import dataclass, field
#@dataclass automatically generates common methods for a class whose main purpose is storing data.
@dataclass(frozen=True, slots=True, eq=False)
class Entity:
    name: str
    parents: tuple[Entity | str, ...] = ()
    fields: dict = field(default_factory=dict)
    disjoint_children: bool = False
    is_instance: bool = False

    #parents_set: frozenset[str] = field(init=False, repr=False)
    children: tuple[Entity | str, ...] = ()
    are_parents_applied: bool = field(default=False, init=False)


    def __post_init__(self) -> None:
        #object.__setattr__(self, "parents", tuple(self.parents))
        #object.__setattr__(self, "parents_set", frozenset(self.parents))
        #object.__setattr__(self, "children", tuple())
        #Validator.used.validate(self)
        #Ontology.used.add(self)
        pass

    def __str__(self) -> str:
        return f"{self.name}: {self._format_relationships()}"

    def _format_relationships(self) -> str:
        parents = [parent.name if isinstance(parent, Entity) else parent for parent in self.parents]
        children = [child.name if isinstance(child, Entity) else child for child in self.children]
        return f"parents={parents}, children={children}"


    def __hash__(self) -> int:
        return hash(self.name)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Entity) and self.name == other.name

