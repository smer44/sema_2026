"""Run with ``python -m sema_examples.example_recursive_functions``."""

from pprint import pprint

from sema import Ontology
from sema.recursive_functions import (
    apply_parent_deep,
    intersect_deep,
    is_subset_primitive,
)


def main() -> None:
    onto = Ontology()
    component = onto.clz("Component", category="robotics")
    sensor = onto.clz(
        "Sensor",
        component,
        connection=("or", "wired", "wireless"),
        operating_temperature=("..", -20, 80),
    )
    outdoor_sensor = onto.clz(
        "OutdoorSensor",
        sensor,
        connection="wired",
        operating_temperature=("..", -10, 60),
    )
    sensor_requirement = onto.clz(
        "SensorRequirement", enclosure="sealed", operating_temperature=(">", -5)
    )
    controller_type = onto.clz("ControllerType", sensor=sensor_requirement)
    controller = onto.inst("Controller", controller_type, sensor=outdoor_sensor)

    apply_parent_deep(onto, controller)
    print("Controller sensor fields after recursive inheritance")
    pprint(controller.fields["sensor"].fields)

    readings = ("or", ("..N", 1, 5), 10, "manual")
    allowed = ("or", ("..", 3, 8), 4, 10)
    print("Intersection of reading choices and allowed values")
    pprint(intersect_deep(readings, allowed))

    print("Is 4 covered by the reading choices?", is_subset_primitive(readings, 4))
    print("Is 4.5 covered by the reading choices?", is_subset_primitive(readings, 4.5))


if __name__ == "__main__":
    main()
