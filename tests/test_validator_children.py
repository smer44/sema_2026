import unittest

from sema import Entity
from sema.validator import Validator, children_fn
from sema_examples import naive_ontology_for_examples as examples


class ValidatorChildrenTests(unittest.TestCase):
    def setUp(self):
        self.validator = Validator()

    def children_of(self, blueprint, instance):
        self.assertTrue(self.validator.validate_shallow(blueprint, instance))
        return list(children_fn((blueprint, instance)))

    def test_pairs_shared_fields_in_blueprint_order(self):
        blueprint = examples.o["Action"]
        instance = Entity(
            "TimedPush",
            (examples.push,),
            fields={
                "action": False,
                "object": examples.table_object,
                "subject": examples.robot_subject,
                "duration": 1,
            },
            is_instance=True,
        )

        pairs = self.children_of(blueprint, instance)

        self.assertEqual(
            pairs,
            [
                ("Agentive", examples.robot_subject),
                ("Thing", examples.table_object),
                (True, False),
            ],
        )
        self.assertIs(pairs[0][1], examples.robot_subject)
        self.assertIs(pairs[1][1], examples.table_object)

    def test_skips_optional_fields_and_keeps_falsy_values(self):
        blueprint = Entity(
            "MeasuredThing",
            (examples.thing,),
            fields={
                "annotation": None,
                "weight": None,
                "color": None,
                "count": 0,
                "action": False,
                "label": "",
            },
        )
        instance = Entity(
            "MeasuredTable",
            (examples.table,),
            fields={
                "annotation": examples.table_object,
                "weight": None,
                "count": 0,
                "action": False,
                "label": "",
            },
            is_instance=True,
        )

        self.assertEqual(
            self.children_of(blueprint, instance), [(0, 0), (False, False), ("", "")]
        )

    def test_yields_nested_pair_for_its_own_validation(self):
        blueprint = Entity(
            "AgentiveAction", (examples.action,), fields={"subject": examples.agentive}
        )
        instance = examples.robot_push_action

        [(blueprint_child, instance_child)] = self.children_of(blueprint, instance)

        self.assertIs(blueprint_child, examples.agentive)
        self.assertIs(instance_child, examples.robot_subject)
        self.assertFalse(self.validator.validate_shallow(blueprint_child, instance_child))

    def test_preserves_reference_strings_on_either_side(self):
        blueprint = Entity(
            "ReferenceAction",
            (examples.action,),
            fields={"subject": ":Robot", "object": examples.table_object},
        )
        instance = Entity(
            "ReferencePush",
            (examples.push,),
            fields={"subject": examples.robot_subject, "object": ":Table"},
            is_instance=True,
        )

        self.assertEqual(
            self.children_of(blueprint, instance),
            [(":Robot", examples.robot_subject), (examples.table_object, ":Table")],
        )

    def test_empty_and_disjoint_fields_have_no_children(self):
        optional = Entity(
            "OptionalAction", (examples.action,), fields={"annotation": None}
        )
        for blueprint, instance in (
            (examples.root, examples.robot_push_action),
            (optional, examples.robot_push_action),
            (optional, examples.root),
        ):
            with self.subTest(blueprint=blueprint, instance=instance):
                self.assertEqual(self.children_of(blueprint, instance), [])

    def test_validated_leaves_have_no_children(self):
        for blueprint, instance in (
            (4, 4.0),
            ("Robot", "Robot"),
            ({"subject": "Robot"}, {"subject": "Robot"}),
            (None, None),
            (None, 0),
            (None, examples.robot_push_action),
        ):
            with self.subTest(blueprint=blueprint, instance=instance):
                self.assertEqual(self.children_of(blueprint, instance), [])

    def test_emits_repeated_and_self_referential_children(self):
        blueprint = Entity(
            "RepeatingAction",
            (examples.action,),
            fields={"first": examples.agentive, "second": examples.agentive},
        )
        instance = Entity(
            "RepeatingPush",
            (examples.push,),
            fields={"first": examples.robot_subject, "second": examples.robot_subject},
            is_instance=True,
        )
        blueprint.fields["next"] = blueprint
        instance.fields["next"] = instance

        first, second, next_pair = self.children_of(blueprint, instance)

        for blueprint_child, instance_child in (first, second):
            self.assertIs(blueprint_child, examples.agentive)
            self.assertIs(instance_child, examples.robot_subject)
        self.assertIs(next_pair[0], blueprint)
        self.assertIs(next_pair[1], instance)


if __name__ == "__main__":
    unittest.main()
