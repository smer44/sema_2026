import unittest

from sema import Dfs, Ontology
from sema.dfs import parents_default_fn, register_disjoint_parent_custom_fn
from sema.dfs_std import collect_names_dfs, disjoing_edge_check


class DfsTests(unittest.TestCase):
    def setUp(self):
        self.ontology = Ontology()
        person = self.ontology.clz("Person")
        employee = self.ontology.clz("Employee", person)
        student = self.ontology.clz("Student", person)
        self.ontology.inst("Alice", employee, student)
        self.ontology.recalc_all_children()

    def test_aggregate_shared_child(self):
        dfs = collect_names_dfs

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertEqual(
            dfs.last_result(), {"Person", "Employee", "Student", "Alice"}
        )
        self.assertEqual(dfs.visited["Employee"][2], {"Employee", "Alice"})
        self.assertEqual(dfs.visited["Student"][2], {"Student", "Alice"})

    def test_aggregate_leaf(self):
        dfs = collect_names_dfs

        self.assertTrue(dfs.dfs(self.ontology["Alice"]))
        self.assertEqual(dfs.last_result(), {"Alice"})

    def test_aggregate_scalar_child_values(self):
        # Longest path from Person to a leaf has three nodes.
        dfs = Dfs(
            aggregate_fn=lambda node, children: 1 + max(children, default=0)
        )

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertEqual(dfs.last_result(), 3)

    def test_repeated_run_resets_visited(self):
        dfs = collect_names_dfs
        self.assertTrue(dfs.dfs(self.ontology["Person"]))

        self.assertTrue(dfs.dfs(self.ontology["Alice"]))
        self.assertEqual(dfs.last_result(), {"Alice"})
        self.assertEqual(set(dfs.visited), {"Alice"})

    def test_traversal_without_aggregation_exposes_visited_names(self):
        dfs = Dfs()

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertIsNone(dfs.last_result())
        self.assertEqual(
            set(dfs.visited), {"Person", "Employee", "Student", "Alice"}
        )

    def test_child_context_contains_parent(self):
        dfs = Dfs()

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertIsNone(dfs.visited["Person"][1])
        self.assertIs(dfs.visited["Employee"][1], self.ontology["Person"])
        self.assertIs(dfs.visited["Student"][1], self.ontology["Person"])
        self.assertIs(dfs.visited["Alice"][1], self.ontology["Student"])

    def test_disjoint_edge_is_checked_for_already_visited_parent(self):
        ontology = Ontology()
        fork = ontology.clzd("Fork")
        right = ontology.clz("Right", fork)
        left = ontology.clz("Left", fork, right)
        dfs = disjoing_edge_check

        # Fork is processed via Right before its direct edge from Left is checked.
        self.assertFalse(dfs.dfs(left))
        self.assertIs(dfs.visited["Fork"][1], right)
        self.assertEqual(dfs.visited["Fork"][2], {"Fork"})
        self.assertIsNone(dfs.last_result())


if __name__ == "__main__":
    unittest.main()
