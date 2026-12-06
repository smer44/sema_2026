import unittest

from sema import Entity
from sema.validator import Validator, common_field_values


class CommonFieldValuesTests(unittest.TestCase):
    def test_common_field_values_follow_blueprint_field_order(self):
        blueprint = Entity(
            "BlueprintWithOrderedFields", fields={"width": 1, "height": 2}
        )
        instance = Entity(
            "InstanceWithReversedFields",
            fields={"height": 20, "width": 10},
            is_instance=True,
        )

        self.assertEqual(
            list(common_field_values((blueprint, instance))), [(1, 10), (2, 20)]
        )

    def test_common_field_values_skip_none_on_either_side(self):
        blueprint = Entity(
            "BlueprintWithUnsetFields",
            fields={"annotation": None, "weight": 5, "color": None, "count": 2},
        )
        instance = Entity(
            "InstanceWithUnsetFields",
            fields={"annotation": "fragile", "weight": None, "color": None, "count": 3},
            is_instance=True,
        )

        self.assertEqual(list(common_field_values((blueprint, instance))), [(2, 3)])

    def test_common_field_values_keep_zero_false_and_empty_strings(self):
        blueprint = Entity(
            "BlueprintWithFalsyValues", fields={"count": 0, "action": True, "label": ""}
        )
        instance = Entity(
            "InstanceWithFalsyValues",
            fields={"count": 1, "action": False, "label": ""},
            is_instance=True,
        )

        self.assertEqual(
            list(common_field_values((blueprint, instance))),
            [(0, 1), (True, False), ("", "")],
        )

    def test_common_field_values_yield_child_that_fails_shallow_validation(self):
        validator = Validator()
        subject_blueprint = Entity("SubjectRequiringAgentive", fields={"agentive": True})
        subject_instance = Entity("SubjectMissingAgentive", is_instance=True)
        blueprint = Entity(
            "ActionRequiringAgentiveSubject", fields={"subject": subject_blueprint}
        )
        instance = Entity(
            "ActionWithIncompleteSubject",
            fields={"subject": subject_instance},
            is_instance=True,
        )

        self.assertTrue(validator.validate_shallow(blueprint, instance))
        [(blueprint_child, instance_child)] = common_field_values((blueprint, instance))

        self.assertIs(blueprint_child, subject_blueprint)
        self.assertIs(instance_child, subject_instance)
        self.assertFalse(validator.validate_shallow(blueprint_child, instance_child))

    def test_common_field_values_preserve_reference_strings_on_either_side(self):
        table = Entity("Table")
        robot = Entity("Robot", is_instance=True)
        blueprint = Entity(
            "BlueprintWithSubjectReference",
            fields={"subject": ":Robot", "object": table},
        )
        instance = Entity(
            "InstanceWithObjectReference",
            fields={"subject": robot, "object": ":Table"},
            is_instance=True,
        )

        self.assertEqual(
            list(common_field_values((blueprint, instance))),
            [(":Robot", robot), (table, ":Table")],
        )

    def test_common_field_values_are_empty_without_shared_field_names(self):
        blueprint_with_width = Entity("BlueprintWithWidth", fields={"width": 1})
        instance_with_height = Entity(
            "InstanceWithHeight", fields={"height": 2}, is_instance=True
        )
        for blueprint, instance in (
            (Entity("EmptyBlueprint"), instance_with_height),
            (blueprint_with_width, Entity("EmptyInstance", is_instance=True)),
            (blueprint_with_width, instance_with_height),
        ):
            with self.subTest(blueprint=blueprint.name, instance=instance.name):
                self.assertEqual(list(common_field_values((blueprint, instance))), [])

    def test_common_field_values_are_empty_when_either_value_is_not_an_entity(self):
        blueprint_entity = Entity("BlueprintWithCount", fields={"count": 1})
        instance_entity = Entity(
            "InstanceWithCount", fields={"count": 2}, is_instance=True
        )
        for blueprint, instance in (
            (4, 4.0),
            ("Robot", "Robot"),
            ({"subject": "Robot"}, {"subject": "Robot"}),
            (None, None),
            (None, 0),
            (None, instance_entity),
            (blueprint_entity, None),
        ):
            with self.subTest(blueprint=blueprint, instance=instance):
                self.assertEqual(list(common_field_values((blueprint, instance))), [])

    def test_common_field_values_keep_repeated_and_self_referential_pairs(self):
        repeated_blueprint = Entity("RepeatedBlueprintChild")
        repeated_instance = Entity("RepeatedInstanceChild", is_instance=True)
        blueprint = Entity(
            "BlueprintWithRepeatedAndRecursiveFields",
            fields={"first": repeated_blueprint, "second": repeated_blueprint},
        )
        instance = Entity(
            "InstanceWithRepeatedAndRecursiveFields",
            fields={"first": repeated_instance, "second": repeated_instance},
            is_instance=True,
        )
        blueprint.fields["next"] = blueprint
        instance.fields["next"] = instance

        first, second, next_pair = common_field_values((blueprint, instance))

        for blueprint_child, instance_child in (first, second):
            self.assertIs(blueprint_child, repeated_blueprint)
            self.assertIs(instance_child, repeated_instance)
        self.assertIs(next_pair[0], blueprint)
        self.assertIs(next_pair[1], instance)


if __name__ == "__main__":
    unittest.main()
