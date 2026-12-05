import unittest

from sema import Ontology
from sema.import_pairs import import_pairs


class ImportPairsTests(unittest.TestCase):
    def test_arbitrary_order_and_multiple_parents_use_entity_references(self):
        ontology = import_pairs([
            ("Employee", "Alice"),
            ("Person", "Employee"),
            ("Student", "Alice"),
            ("Person", "Student"),
            ("Thing", "Person"),
        ])

        self.assertIsInstance(ontology, Ontology)
        self.assertEqual(
            tuple(parent.name for parent in ontology["Alice"].parents),
            ("Employee", "Student"),
        )
        self.assertIs(ontology["Alice"].parents[0], ontology["Employee"])
        self.assertIs(ontology["Alice"].parents[1], ontology["Student"])
        self.assertIs(ontology["Employee"].parents[0], ontology["Person"])
        self.assertEqual(
            ontology["Person"].children,
            (ontology["Employee"], ontology["Student"]),
        )
        self.assertEqual(ontology["Thing"].parents, ())
        self.assertEqual(ontology["Alice"].children, ())
        self.assertFalse(any(entity.is_instance for entity in ontology.entities.values()))

    def test_by_prefix_marks_only_parents_and_preserves_names(self):
        ontology = import_pairs([
            ("Thing", "ByColor"),
            ("ByColor", "Red"),
            ("ByColor", "Blue"),
            ("bySize", "Small"),
            ("Thing", "ByLeaf"),
        ])

        self.assertTrue(ontology["ByColor"].disjoint_children)
        self.assertEqual(ontology["ByColor"].name, "ByColor")
        self.assertIs(ontology["Red"].parents[0], ontology["ByColor"])
        for name in ("Thing", "Red", "Blue", "bySize", "Small", "ByLeaf"):
            self.assertFalse(ontology[name].disjoint_children)

    def test_repeated_pairs_do_not_duplicate_relationships(self):
        ontology = import_pairs([
            ("Parent", "Child"),
            ("Other", "Child"),
            ("Parent", "Child"),
        ])

        self.assertEqual(len(ontology.entities), 3)
        self.assertEqual(
            ontology["Child"].parents,
            (ontology["Parent"], ontology["Other"]),
        )
        self.assertEqual(ontology["Parent"].children, (ontology["Child"],))

    def test_cycles_and_self_links_resolve_existing_entities(self):
        ontology = import_pairs([("A", "B"), ("B", "A"), ("A", "A")])

        self.assertIs(ontology["B"].parents[0], ontology["A"])
        self.assertIs(ontology["A"].parents[0], ontology["B"])
        self.assertIs(ontology["A"].parents[1], ontology["A"])
        self.assertEqual(ontology["A"].children, (ontology["A"], ontology["B"]))

    def test_accepts_one_pass_iterable(self):
        ontology = import_pairs(iter([("Parent", "Child")]))

        self.assertIs(ontology["Child"].parents[0], ontology["Parent"])

    def test_empty_input_returns_new_empty_ontology(self):
        ontology = import_pairs([])

        self.assertIsInstance(ontology, Ontology)
        self.assertEqual(ontology.entities, {})
        #self.assertIsNot(ontology, Ontology.used)


if __name__ == "__main__":
    unittest.main()
