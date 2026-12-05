"""Check disjoint child branches by traversing an entity's parent references.

Run with: python -m unittest sema_examples.test_dfs_disjoint_children -v
"""

import unittest

from sema import Dfs, Ontology
from sema.dfs import (
    additional_init_disjoint_parents_fn,
    continue_other_child_for_disjoint_parent_fn,
    parents_default_fn,
    register_disjoint_parent_custom_fn,
)


def disjoint_parents_dfs(aggregate_fn=None):
    return Dfs(
        children_fn=parents_default_fn,
        visit_fn=register_disjoint_parent_custom_fn,
        aggregate_fn=aggregate_fn,
        additional_init_fn=additional_init_disjoint_parents_fn,
        continue_fn=continue_other_child_for_disjoint_parent_fn,
    )


class DfsDisjointChildrenTests(unittest.TestCase):
    def setUp(self):
        # Match the reference-based ontology named oo in example1.py.
        oo = Ontology()
        thing = oo.clzd("Thing")
        person = oo.clz("Person", thing)
        place = oo.clz("Place", thing)
        home = oo.clz("Home", place)
        employee = oo.clz("Employee", person)
        student = oo.clz("Student", person)
        self.alice = oo.inst("Alice", employee, person)
        self.wrong = oo.inst("Wrong", employee, home)

        self.same_branch = oo.inst("SameBranch", employee, student)
        self.wrong_direct = oo.inst("WrongDirect", person, place)
        self.wrong_mixed = oo.inst("WrongMixed", person, home)

        # A disjoint fork may have more than two direct children.
        object_ = oo.clz("Object", thing)
        artifact = oo.clz("Artifact", object_)
        self.wrong_third_branch = oo.inst("WrongThirdBranch", student, artifact)

        oo.recalc_all_children_refs()
        self.oo = oo
        self.dfa = disjoint_parents_dfs()

    def test_wrong_combines_descendants_of_disjoint_children(self):
        # Employee descends from Person; Home descends from Place.
        self.assertIs(self.dfa.dfs(self.wrong), False)

    def test_alice_combines_ancestor_and_descendant_in_same_branch(self):
        self.assertIs(self.dfa.dfs(self.alice), True)

    def test_different_descendants_of_same_child_are_allowed(self):
        # Employee and Student both descend from Person.
        self.assertIs(self.dfa.dfs(self.same_branch), True)

    def test_direct_disjoint_children_are_rejected(self):
        self.assertIs(self.dfa.dfs(self.wrong_direct), False)

    def test_direct_child_and_other_branch_descendant_are_rejected(self):
        self.assertIs(self.dfa.dfs(self.wrong_mixed), False)

    def test_third_disjoint_branch_is_checked(self):
        self.assertIs(self.dfa.dfs(self.wrong_third_branch), False)

    def test_repeated_runs_reset_registered_branches(self):
        self.assertIs(self.dfa.dfs(self.wrong), False)
        self.assertIs(self.dfa.dfs(self.alice), True)
        self.assertIs(self.dfa.dfs(self.oo["Home"]), True)
        self.assertIs(self.dfa.dfs(self.wrong), False)

    def test_disjoint_fork_itself_is_allowed(self):
        self.assertIs(self.dfa.dfs(self.oo["Thing"]), True)

    def test_nested_disjoint_fork_is_checked(self):
        oo = Ontology()
        thing = oo.clzd("Thing")
        place = oo.clz("Place", thing)
        building = oo.clzd("Building", place)
        residential = oo.clz("Residential", building)
        commercial = oo.clz("Commercial", building)
        industrial = oo.clz("Industrial", building)
        house = oo.clz("House", residential)
        apartment = oo.clz("Apartment", residential)
        factory = oo.clz("Factory", industrial)
        same_branch = oo.inst("SameResidentialBranch", house, apartment)
        wrong_nested = oo.inst("WrongNested", house, factory)
        wrong_direct = oo.inst("WrongDirectNested", commercial, industrial)
        oo.recalc_all_children_refs()

        self.assertIs(self.dfa.dfs(same_branch), True)
        self.assertIs(self.dfa.dfs(wrong_nested), False)
        self.assertIs(self.dfa.dfs(wrong_direct), False)

    def test_disjoint_validation_with_aggregation(self):
        dfa = disjoint_parents_dfs(
            aggregate_fn=lambda node, parents: {node.name}.union(*parents)
        )

        self.assertIs(dfa.dfs(self.alice), True)
        self.assertEqual(
            dfa.last_result(), {"Alice", "Employee", "Person", "Thing"}
        )
        self.assertIs(dfa.dfs(self.wrong), False)


if __name__ == "__main__":
    unittest.main()
