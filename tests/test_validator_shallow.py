import unittest

from sema import Entity
from sema.validator import Validator
from sema_examples import naive_ontology_for_examples as examples


class ValidatorShallowTests(unittest.TestCase):
    def setUp(self):
        self.validator = Validator()

    def test_primitive_values_are_compared_by_value(self):
        for blueprint, instance, expected in (
            ("Robot", "Robot", True),
            ("Robot", "Table", False),
            (4, 4.0, True),
            (4, "4", False),
            (True, False, False),
            (0, 1, False),
            (b"wood", b"wood", True),
        ):
            with self.subTest(blueprint=blueprint, instance=instance):
                self.assertIs(
                    self.validator.validate_primitive_shallow(blueprint, instance),
                    expected,
                )
                self.assertIs(
                    self.validator.validate_shallow(blueprint, instance), expected
                )

    def test_none_is_a_wildcard_on_the_blueprint_side(self):
        robot = examples.o["Robot"]
        for value in (None, 0, robot):
            with self.subTest(value=value):
                self.assertIs(self.validator.validate_shallow(None, value), True)
        for value in (0, robot):
            with self.subTest(value=value):
                self.assertIs(self.validator.validate_shallow(value, None), False)
        self.assertIs(self.validator.validate_primitive_shallow(None, None), True)
        self.assertIs(self.validator.validate_primitive_shallow(None, 0), False)

    def test_an_entity_and_primitive_are_incomparable(self):
        robot = examples.o["Robot"]
        self.assertIs(self.validator.validate_shallow(robot, "Robot"), False)
        self.assertIs(self.validator.validate_shallow("Robot", robot), False)

    def test_entity_accepts_present_fields_and_extra_fields(self):
        action = examples.o["Action"]
        fields = dict(examples.o["RobotPush"].fields, action=False, duration=0)
        instance = Entity(
            "TimedPush", (examples.push,), fields=fields, is_instance=True
        )

        # A child pair can fail even when its containing entity pair passes.
        self.assertIs(
            self.validator.validate_shallow(action.fields["subject"], fields["subject"]),
            True,
        )
        self.assertIs(
            self.validator.validate_shallow(action.fields["action"], fields["action"]),
            False,
        )
        self.assertIs(self.validator.validate_shallow(action, instance), True)
        self.assertIs(self.validator.validate_shallow(examples.root, instance), True)

    def test_entity_requires_constrained_fields_locally(self):
        action = examples.o["Action"]
        correctPush = examples.o["RobotPush"]
        self.assertIs(self.validator.validate_shallow(action, correctPush), True)

        wrongPush = Entity(
            "UnspecifiedPush",
            (examples.push,),
            fields=dict(correctPush.fields, action=None),
            is_instance=True,
        )
        self.assertIs(self.validator.validate_shallow(action, wrongPush), False)

    def test_entity_names_do_not_affect_shallow_validation(self):
        blueprint = examples.o["Action"]
        different_name = Entity(
            "IndependentAction", fields=dict(blueprint.fields), is_instance=True
        )
        same_name = Entity(blueprint.name, is_instance=True)

        self.assertIs(self.validator.validate_shallow(blueprint, different_name), True)
        self.assertIs(self.validator.validate_shallow(blueprint, same_name), False)

    def test_entity_accepts_absent_none_or_populated_optional_fields(self):
        blueprint = Entity(
            "WeightedThing",
            (examples.thing,),
            fields={"weight": None, "action": False},
        )
        for fields, expected in (
            ({"action": False}, True),
            ({"weight": None, "action": False}, True),
            ({"weight": 0, "action": False}, True),
            ({}, False),
            ({"action": None}, False),
        ):
            with self.subTest(fields=fields):
                instance = Entity(
                    "SampleTable", (examples.table,), fields=fields, is_instance=True
                )
                self.assertIs(
                    self.validator.validate_shallow(blueprint, instance), expected
                )


if __name__ == "__main__":
    unittest.main()
