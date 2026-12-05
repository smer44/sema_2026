import unittest

from sema import Dfs, Entity, Ontology, OntologyByNames
from sema.dfs import parents_default_fn, visit_log_append_fn


class Example1TraversalTests(unittest.TestCase):
    def test_ontology_by_names_visits_descendants_and_ancestors(self):
        ontology = OntologyByNames()
        for entity in (
            Entity("Thing", disjoint_children=True),
            Entity("Person", ("Thing",)),
            Entity("Place", ("Thing",)),
            Entity("Employee", ("Person",)),
            Entity("Student", ("Person",)),
            Entity("Alice", ("Employee", "Student"), is_instance=True),
        ):
            ontology.add(entity)
        ontology.recalc_all_children()

        descendants = Dfs(children_fn=ontology.children, visit_fn=visit_log_append_fn)
        self.assertTrue(descendants.dfs(ontology["Person"]))
        self.assertCountEqual(
            [node.name for node in descendants.log],
            ["Person", "Employee", "Student", "Alice"],
        )

        ancestors = Dfs(children_fn=ontology.parents, visit_fn=visit_log_append_fn)
        self.assertTrue(ancestors.dfs(ontology["Alice"]))
        self.assertCountEqual(
            [node.name for node in ancestors.log],
            ["Alice", "Employee", "Student", "Person", "Thing"],
        )

    def test_ontology_visits_descendants_and_ancestors(self):
        ontology = Ontology()
        thing = ontology.clzd("Thing")
        person = ontology.clz("Person", thing)
        place = ontology.clz("Place", thing)
        home = ontology.clz("Home", place)
        employee = ontology.clz("Employee", person)
        ontology.clz("Student", person)
        ontology.inst("Alice", employee, person)
        wrong = ontology.inst("Wrong", employee, home)
        ontology.recalc_all_children()

        descendants = Dfs(visit_fn=visit_log_append_fn)
        self.assertTrue(descendants.dfs(person))
        self.assertCountEqual(
            [node.name for node in descendants.log],
            ["Person", "Employee", "Student", "Alice", "Wrong"],
        )

        ancestors = Dfs(children_fn=parents_default_fn, visit_fn=visit_log_append_fn)
        self.assertTrue(ancestors.dfs(wrong))
        self.assertCountEqual(
            [node.name for node in ancestors.log],
            ["Wrong", "Employee", "Person", "Home", "Place", "Thing"],
        )


if __name__ == "__main__":
    unittest.main()
