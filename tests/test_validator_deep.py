import unittest

from sema import Entity, Ontology
from sema.validator import Validator
from sema_examples import naive_ontology_for_examples as examples


class ValidatorDeepTests(unittest.TestCase):
    def setUp(self):
        self.ontology = Ontology()
        self.validator = Validator()

    def test_matches_nested_content_and_checks_every_field(self):
        blueprint = self.ontology.clz(
            "MoveObject", subject=examples.agentive, object=examples.byComposition
        )
        robot = self.ontology.inst("Worker", agentive=True, serial=17)
        table = self.ontology.inst("Workbench", thingType="ByComposition")
        instance = self.ontology.inst("PushTable", subject=robot, object=table)

        self.assertTrue(self.validator.instance_deep(self.ontology, blueprint, instance))
        for fields, key, wrong_value in (
            (robot.fields, "agentive", False),
            (table.fields, "thingType", "ByAgentiveness"),
        ):
            with self.subTest(field=key):
                original = fields[key]
                fields[key] = wrong_value
                self.assertFalse(
                    self.validator.instance_deep(self.ontology, blueprint, instance)
                )
                fields[key] = original

    def test_missing_none_and_incompatible_values_fail_at_any_depth(self):
        blueprint = Entity("Requirement", fields={"amount": 0})
        for candidate in (
            Entity("Missing"),
            Entity("Unspecified", fields={"amount": None}),
            Entity("WrongValueType", fields={"amount": examples.table_object}),
            0,
            None,
        ):
            with self.subTest(candidate=candidate):
                self.assertFalse(
                    self.validator.instance_deep(self.ontology, blueprint, candidate)
                )
                self.assertFalse(
                    self.validator.instance_deep(
                        self.ontology,
                        Entity("OuterRequirement", fields={"detail": blueprint}),
                        Entity("OuterCandidate", fields={"detail": candidate}),
                    )
                )

    def test_wildcards_and_extra_fields_skip_unconstrained_values(self):
        blueprint = Entity("Requirement", fields={"count": 0, "comment": None})
        for fields in (
            {"count": 0, "extra": ":Unknown"},
            {"count": 0, "comment": None},
            {"count": 0, "comment": ":Unknown"},
        ):
            with self.subTest(fields=fields):
                instance = Entity("Candidate", fields=fields)
                self.assertTrue(
                    self.validator.instance_deep(self.ontology, blueprint, instance)
                )
        self.assertTrue(
            self.validator.instance_deep(self.ontology, None, examples.table_object)
        )
        self.assertTrue(self.validator.instance_deep(self.ontology, None, ":Unknown"))

    def test_unprefixed_strings_are_literal_values(self):
        self.ontology.add(examples.robot_subject)
        self.assertTrue(self.validator.instance_deep(self.ontology, "Robot", "Robot"))
        self.assertFalse(self.validator.instance_deep(self.ontology, "Robot", "Table"))
        self.assertFalse(
            self.validator.instance_deep(self.ontology, "Robot", examples.robot_subject)
        )

    def test_resolves_references_to_instances_on_both_sides(self):
        worker = self.ontology.inst("Worker", agentive=True)
        self.ontology.inst("RequiredWorker", agentive=True)
        self.ontology.add(examples.table_object)
        blueprint = Entity(
            "ActionSpec",
            fields={"subject": ":RequiredWorker", "object": examples.table_object},
        )
        instance = Entity("ActionValue", fields={"subject": worker, "object": ":Table"})

        self.assertTrue(self.validator.instance_deep(self.ontology, blueprint, instance))
        self.assertTrue(
            self.validator.instance_deep(self.ontology, ":RequiredWorker", ":Worker")
        )
        worker.fields["agentive"] = False
        self.assertFalse(self.validator.instance_deep(self.ontology, blueprint, instance))

    def test_resolves_references_to_classes_on_both_sides(self):
        self.ontology.clz("WorkerClass", agentive=True)
        worker = self.ontology.inst("Worker", agentive=True)
        ref = ":WorkerClass"
        for blueprint, instance in ((ref, worker), (worker, ref), (ref, ref)):
            with self.subTest(blueprint=blueprint, instance=instance):
                self.assertTrue(
                    self.validator.instance_deep(self.ontology, blueprint, instance)
                )
        worker.fields["agentive"] = False
        self.assertFalse(self.validator.instance_deep(self.ontology, ref, worker))

    def test_unknown_reference_targets_fail(self):
        worker = self.ontology.inst("Worker", agentive=True)
        for ref in (":Unknown", ":"):
            for blueprint, instance in ((ref, worker), (worker, ref), (ref, ref)):
                with self.subTest(ref=ref, blueprint=blueprint, instance=instance):
                    self.assertFalse(
                        self.validator.instance_deep(self.ontology, blueprint, instance)
                    )
            with self.subTest(ref=ref, nested=True):
                self.assertFalse(
                    self.validator.instance_deep(
                        self.ontology,
                        Entity("ParentSpec", fields={"child": ref}),
                        Entity("Parent", fields={"child": ref}),
                    )
                )

    def test_cycle_is_neutral_and_a_failing_sibling_still_rejects(self):
        blueprint = Entity("ExpectedNode", fields={"enabled": True})
        blueprint.fields["next"] = blueprint
        instance = Entity("FirstNode", fields={"enabled": True})
        following = Entity("SecondNode", fields={"enabled": True, "next": instance})
        instance.fields["next"] = following

        self.assertTrue(self.validator.instance_deep(self.ontology, blueprint, instance))
        following.fields["enabled"] = False
        self.assertFalse(self.validator.instance_deep(self.ontology, blueprint, instance))

    def test_reference_cycle_checks_nested_constraints(self):
        self.ontology.inst("ExpectedLoop", enabled=True, next=":ExpectedLoop")
        loop = self.ontology.inst("Loop", enabled=True, next=":Loop")

        self.assertTrue(self.validator.instance_deep(self.ontology, ":ExpectedLoop", loop))
        loop.fields["enabled"] = False
        self.assertFalse(self.validator.instance_deep(self.ontology, ":ExpectedLoop", loop))

    def test_distinct_same_named_children_are_checked_separately(self):
        expected = Entity("WheelSpec", fields={"radius": 2})
        invalid = Entity("Wheel", fields={"radius": 3})
        valid = Entity("Wheel", fields={"radius": 2})
        blueprint = Entity("VehicleSpec", fields={"left": expected, "right": expected})
        instance = Entity("Vehicle", fields={"left": invalid, "right": valid})

        self.assertFalse(self.validator.instance_deep(self.ontology, blueprint, instance))
        instance.fields["left"] = valid
        self.assertTrue(self.validator.instance_deep(self.ontology, blueprint, instance))

    def test_deep_chain(self):
        blueprint, instance = True, True
        for _ in range(1_100):
            blueprint = Entity("LinkSpec", fields={"next": blueprint})
            instance = Entity("Link", fields={"next": instance})

        self.assertTrue(self.validator.instance_deep(self.ontology, blueprint, instance))


if __name__ == "__main__":
    unittest.main()
