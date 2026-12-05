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

        self.applier.apply_deep(instance)

        self.assertEqual(
            instance.fields, {"serial": "001", "model": "R1", "agentive": True}
        )
        self.assertTrue(instance.are_parents_applied)
        self.assertEqual(robot.fields, {"model": "R1"})
        self.assertFalse(robot.are_parents_applied)

    def test_explicit_fields_and_direct_parent_values_take_precedence(self):
        blueprint_subject = Entity("Robot")
        subject = Entity("Robot", is_instance=True)
        ontology = Ontology()
        action = ontology.clz(
            "Action", subject=blueprint_subject, enabled=True, duration=1
        )
        push = ontology.clz("Push", action, duration=2)
        instance = ontology.inst("RobotPush", push, subject=subject, enabled=False)

        self.applier.apply_deep(instance)

        self.assertEqual(
            instance.fields, {"subject": subject, "enabled": False, "duration": 2}
        )
        self.assertIs(instance.fields["subject"], subject)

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

        self.applier.apply_deep(alice)
        self.applier.apply_deep(wrong)

        self.assertEqual(
            alice.fields, {"concrete": True, "employed": True, "enrolled": True}
        )
        self.assertEqual(
            wrong.fields, {"concrete": True, "employed": True, "residential": True}
        )

    def test_unresolved_parents_leave_fields_and_applied_flag_untouched(self):
        resolved = Entity("Resolved", fields={"inherited": True})
        indirect = Entity("Indirect", ("Unresolved",), fields={"indirect": True})
        for unresolved in ("Unresolved", indirect):
            with self.subTest(parent=unresolved):
                instance = Entity("Child", (unresolved, resolved), fields={"own": True})

                with self.assertRaises(AttributeError):
                    self.applier.apply_deep(instance)

                self.assertEqual(instance.fields, {"own": True})
                self.assertFalse(instance.are_parents_applied)

    def test_parent_cycle_terminates_and_applies_reachable_fields(self):
        first = Entity("First", fields={"own": True})
        second = Entity("Second", (first,), fields={"inherited": True})
        object.__setattr__(first, "parents", (second,))

        self.applier.apply_deep(first)

        self.assertEqual(first.fields, {"own": True, "inherited": True})
        self.assertTrue(first.are_parents_applied)

    def test_second_application_does_not_copy_new_ancestor_fields(self):
        parent = Entity("Parent", fields={"inherited": True})
        child = Entity("Child", (parent,))

        self.applier.apply_deep(child)
        parent.fields["added_later"] = True
        self.applier.apply_deep(child)

        self.assertEqual(child.fields, {"inherited": True})


if __name__ == "__main__":
    unittest.main()
