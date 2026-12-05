from io import StringIO

from .entity import Entity


class ToStr_Pretty:

    def shallow(self,anything: object) -> str:
        if isinstance(anything, Entity):
            return anything.name
        return str(anything)

    def deep_entity(self, entity: Entity) -> str:
        builder = StringIO()
        builder.write(
            f"{entity.name}, disjoint_children={entity.disjoint_children}, "
            f"is_instance={entity.is_instance}\n"
        )
        builder.write(entity._format_relationships())
        for name, value in entity.fields.items():
            builder.write(f"\n{name} : {self.shallow(value)}")
        builder.write(f"\n- - - ")
        return builder.getvalue()

    def __call__(self, obj):
        if isinstance(obj, Entity):
            return self.deep_entity(obj)
        return str(obj)


