import unittest

from sema import Dfs, Entity, OntologyByNames
from sema.dfs import register_disjoint_parent_custom_fn


def collect_names(node, child_results):
    return {node.name}.union(*child_results)


class DfsNamesTests(unittest.TestCase):
    def setUp(self):
        self.ontology = OntologyByNames()
        for entity in (
            Entity("Person"),
            Entity("Employee", ("Person",)),
            Entity("Student", ("Person",)),
            Entity("Alice", ("Employee", "Student"), is_instance=True),
        ):
            self.ontology.add(entity)
        self.ontology.recalc_all_children()

    def make_dfs(self, aggregate_fn=None):
        return Dfs(children_fn=self.ontology.children, aggregate_fn=aggregate_fn)

    def test_aggregate_shared_child(self):
        dfs = self.make_dfs(aggregate_fn=collect_names)

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertEqual(
            dfs.last_result(), {"Person", "Employee", "Student", "Alice"}
        )
        self.assertEqual(dfs.visited["Employee"][2], {"Employee", "Alice"})
        self.assertEqual(dfs.visited["Student"][2], {"Student", "Alice"})

    def test_aggregate_leaf(self):
        dfs = self.make_dfs(aggregate_fn=collect_names)

        self.assertTrue(dfs.dfs(self.ontology["Alice"]))
        self.assertEqual(dfs.last_result(), {"Alice"})

    def test_aggregate_scalar_child_values(self):
        # Longest path from Person to a leaf has three nodes.
        dfs = self.make_dfs(
            aggregate_fn=lambda node, children: 1 + max(children, default=0)
        )

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertEqual(dfs.last_result(), 3)

    def test_repeated_run_resets_visited(self):
        dfs = self.make_dfs(aggregate_fn=collect_names)
        self.assertTrue(dfs.dfs(self.ontology["Person"]))

        self.assertTrue(dfs.dfs(self.ontology["Alice"]))
        self.assertEqual(dfs.last_result(), {"Alice"})
        self.assertEqual(set(dfs.visited), {"Alice"})

    def test_traversal_without_aggregation_exposes_visited_names(self):
        dfs = self.make_dfs()

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertIsNone(dfs.last_result())
        self.assertEqual(
            set(dfs.visited), {"Person", "Employee", "Student", "Alice"}
        )

    def test_child_context_contains_parent(self):
        dfs = self.make_dfs()

        self.assertTrue(dfs.dfs(self.ontology["Person"]))
        self.assertIsNone(dfs.visited["Person"][1])
        self.assertIs(dfs.visited["Employee"][1], self.ontology["Person"])
        self.assertIs(dfs.visited["Student"][1], self.ontology["Person"])
        self.assertIs(dfs.visited["Alice"][1], self.ontology["Student"])

    def test_disjoint_edge_is_checked_for_already_visited_parent(self):
        ontology = OntologyByNames()
        right = Entity("Right", ("Fork",))
        left = Entity("Left", ("Fork", "Right"))
        for entity in (Entity("Fork", disjoint_children=True), right, left):
            ontology.add(entity)
        dfs = Dfs(
            children_fn=ontology.parents,
            visit_fn=register_disjoint_parent_custom_fn,
            aggregate_fn=collect_names,
        )

        # Fork is processed via Right before its direct edge from Left is checked.
        self.assertFalse(dfs.dfs(left))
        self.assertIs(dfs.visited["Fork"][1], right)
        self.assertEqual(dfs.visited["Fork"][2], {"Fork"})
        self.assertIsNone(dfs.last_result())


if __name__ == "__main__":
    unittest.main()
