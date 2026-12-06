import unittest

from sema import Dfs, Entity, Ontology, ParentApplier
from sema.dfs import (
    continue_other_child_for_disjoint_parent_fn,
    parents_default_fn,
    register_disjoint_parent_custom_fn,
)


class ParentApplierTests(unittest.TestCase):
    def setUp(self):
        self.applier = ParentApplier()

    def test_inherits_from_same_named_class_and_its_ancestors(self):
        ontology = Ontology()
        agentive = ontology.clz("Agentive", agentive=True)
        robot = ontology.clz("Robot", agentive, model="R1")
        instance = ontology.inst("Robot", robot, serial="001")

        self.applier.apply_deep(ontology, instance)

        self.assertEqual(
            {"serial": "001", "model": "R1", "agentive": True},
            instance.fields,
        )
        self.assertEqual({"model": "R1", "agentive": True}, robot.fields)
        self.assertTrue(instance.are_parents_applied)
        self.assertTrue(robot.are_parents_applied)
        self.assertTrue(agentive.are_parents_applied)

    def test_explicit_fields_and_direct_parent_values_take_precedence(self):
        blueprint_subject = Entity("Robot")
        subject = Entity("Robot", is_instance=True)
        ontology = Ontology()
        action = ontology.clz(
            "Action", subject=blueprint_subject, enabled=True, duration=1
        )
        push = ontology.clz("Push", action, duration=2)
        instance = ontology.inst("RobotPush", push, subject=subject, enabled=False)

        self.applier.apply_deep(ontology, instance)

        self.assertEqual(
            {"subject": subject, "enabled": False, "duration": 2},
            instance.fields,
        )
        self.assertIs(subject, instance.fields["subject"])
        self.assertEqual(
            {"subject": blueprint_subject, "enabled": True, "duration": 2},
            push.fields,
        )
        self.assertIs(blueprint_subject, push.fields["subject"])

    def test_applies_resolved_parents_independently_of_disjoint_validation(self):
        ontology = Ontology()
        thing = ontology.clzd("Thing", concrete=True)
        person = ontology.clz("Person", thing)
        place = ontology.clz("Place", thing)
        employee = ontology.clz("Employee", person, employed=True)
        student = ontology.clz("Student", person, enrolled=True)
        home = ontology.clz("Home", place, residential=True)
        alice = ontology.inst("Alice", employee, student)
        wrong = ontology.inst("Wrong", employee, home)

        disjoint_check = Dfs(
            children_fn=parents_default_fn,
            visit_fn=register_disjoint_parent_custom_fn,
            continue_fn=continue_other_child_for_disjoint_parent_fn,
        )
        self.assertTrue(disjoint_check.dfs(alice))
        self.assertFalse(disjoint_check.dfs(wrong))

        self.applier.apply_deep(ontology, alice)
        self.applier.apply_deep(ontology, wrong)

        self.assertEqual(
            {"concrete": True, "employed": True, "enrolled": True},
            alice.fields,
        )
        self.assertEqual(
            {"concrete": True, "employed": True, "residential": True},
            wrong.fields,
        )

    def test_unresolved_parents_leave_fields_and_applied_flag_untouched(self):
        indirect = Entity("Indirect", ("Unresolved",), fields={"indirect": True})
        for unresolved in ("Unresolved", indirect):
            with self.subTest(parent=unresolved):
                ontology = Ontology()
                resolved = ontology.clz("Resolved", inherited=True)
                instance = Entity("Child", (unresolved, resolved), fields={"own": True})

                with self.assertRaises(AttributeError):
                    self.applier.apply_deep(ontology, instance)

                self.assertEqual({"own": True}, instance.fields)
                self.assertFalse(instance.are_parents_applied)

    def test_parent_cycle_terminates_and_applies_reachable_fields(self):
        ontology = Ontology()
        first = ontology.clz("First", own=True)
        second = ontology.clz("Second", first, inherited=True)
        first.parents = (second,)

        self.applier.apply_deep(ontology, first)

        self.assertEqual({"own": True, "inherited": True}, first.fields)
        self.assertTrue(first.are_parents_applied)

    def test_second_application_does_not_copy_new_ancestor_fields(self):
        ontology = Ontology()
        parent = ontology.clz("Parent", inherited=True)
        child = ontology.inst("Child", parent)

        self.applier.apply_deep(ontology, child)
        parent.fields["added_later"] = True
        self.applier.apply_deep(ontology, child)

        self.assertEqual({"inherited": True}, child.fields)


if __name__ == "__main__":
    unittest.main()
