import unittest

from sema import Entity, Ontology
from sema.validator import Validator


class DescendantByEntityNameDeepTests(unittest.TestCase):
    def setUp(self):
        self.ontology = Ontology()
        self.thing = self.ontology.clzd("Thing")
        self.person = self.ontology.clz("Person", self.thing)
        self.place = self.ontology.clz("Place", self.thing)
        self.employee = self.ontology.clz("Employee", self.person)
        self.student = self.ontology.clz("Student", self.person)
        self.alice = self.ontology.inst("Alice", self.employee)
        self.validator = Validator()

    def test_entity_blueprint_accepts_indirect_descendant(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.person, self.alice
            ),
            True,
        )

    def test_string_blueprint_is_resolved_from_ontology(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, "Person", self.alice
            ),
            True,
        )

    def test_same_entity_is_accepted(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.person, self.person
            ),
            True,
        )

    def test_distinct_entities_with_same_name_are_accepted(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.person, Entity("Person")
            ),
            True,
        )

    def test_direct_descendant_is_accepted(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.employee, self.alice
            ),
            True,
        )

    def test_instance_and_class_with_same_name_keep_their_ancestry(self):
        agentive = self.ontology.clz("Agentive", self.thing)
        robot_class = self.ontology.clz("Robot", agentive)
        robot_instance = self.ontology.inst("Robot", robot_class)
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, "Agentive", robot_instance
            ),
            True,
        )

    def test_unrelated_entity_is_rejected(self):
        unrelated = self.ontology.clz("Unrelated")
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, unrelated, self.alice
            ),
            False,
        )

    def test_sibling_is_rejected(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.employee, self.student
            ),
            False,
        )

    def test_ancestor_is_rejected(self):
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.employee, self.person
            ),
            False,
        )

    def test_any_matching_parent_branch_is_accepted(self):
        # Descendant validation searches every parent branch independently of
        # the ontology's separate rules about disjoint children.
        value = self.ontology.inst("EmployeeAtHome", self.employee, self.place)
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, self.person, value
            ),
            True,
        )

    def test_unknown_string_blueprint_raises_key_error(self):
        with self.assertRaises(KeyError):
            self.validator.descendant_by_entity_name_deep(
                self.ontology, "Unknown", self.alice
            )

    def test_matching_ancestor_stops_before_expanding_its_parents(self):
        blueprint = Entity("Expected", (object(),))
        value = Entity("Value", (blueprint,), is_instance=True)
        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, blueprint, value
            ),
            True,
        )

    def test_parent_cycle_without_matching_name_returns_false(self):
        first = self.ontology.clz("First")
        second = self.ontology.clz("Second", first)
        object.__setattr__(first, "parents", (second,))

        self.assertIs(
            self.validator.descendant_by_entity_name_deep(
                self.ontology, "Thing", second
            ),
            False,
        )


if __name__ == "__main__":
    unittest.main()
