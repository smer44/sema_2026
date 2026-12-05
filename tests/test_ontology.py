import unittest

from sema import Entity, Ontology, OntologyByNames


class OntologyTests(unittest.TestCase):
    def test_recalc_all_children_refs(self):
        ontology = Ontology()
        person = ontology.clz("Person")
        employee = ontology.clz("Employee", person)
        student = ontology.clz("Student", person)
        alice = ontology.inst("Alice", employee, student)

        ontology.recalc_all_children()

        self.assertEqual(len(person.children), 2)
        self.assertIs(person.children[0], employee)
        self.assertIs(person.children[1], student)
        self.assertIs(employee.children[0], alice)
        self.assertIs(student.children[0], alice)
        self.assertEqual(alice.children, ())
        self.assertEqual(alice.parents, (employee, student))

    def test_recalc_all_children_refs_replaces_stale_children(self):
        ontology = Ontology()
        parent = Entity("Parent", children=(Entity("Stale"),))
        child = Entity("Child", (parent,), children=(parent,))
        ontology.add(parent)
        ontology.add(child)

        ontology.recalc_all_children()
        ontology.recalc_all_children()


        self.assertEqual(len(parent.children), 1)
        self.assertIs(parent.children[0], child)
        self.assertEqual(child.children, ())

    def test_recalc_all_children_refs_empty_ontology(self):
        self.assertIsNone(Ontology().recalc_all_children())

    def test_add_rejects_parent_names_before_replacing_entity(self):
        ontology = Ontology()
        person = ontology.clz("Person")
        employee = ontology.clz("Employee", person)

        with self.assertRaisesRegex(TypeError, "Employee.*Entity objects"):
            ontology.add(Entity("Employee", ("Person",)))

        self.assertIs(ontology["Employee"], employee)

    def test_creation_methods_reject_parent_names(self):
        ontology = Ontology()
        ontology.clz("Person")

        for create in (ontology.clz, ontology.clzd, ontology.inst):
            with self.subTest(method=create.__name__):
                with self.assertRaisesRegex(TypeError, "Employee.*Entity objects"):
                    create("Employee", "Person")
                self.assertNotIn("Employee", ontology)


class OntologyByNamesTests(unittest.TestCase):
    def test_add_rejects_entity_references_in_parent_names(self):
        ontology = OntologyByNames()
        person = Entity("Person")
        ontology.add(person)

        with self.assertRaisesRegex(TypeError, "Employee.*string names"):
            ontology.add(Entity("Employee", ("Person", person)))

        self.assertNotIn("Employee", ontology)

    def test_add_requires_a_collection_of_parent_names(self):
        ontology = OntologyByNames()

        for parents in ("Person", iter(("Person",))):
            with self.subTest(parents_type=type(parents).__name__):
                with self.assertRaisesRegex(TypeError, "Employee.*collection of string names"):
                    ontology.add(Entity("Employee", parents))
                self.assertNotIn("Employee", ontology)


if __name__ == "__main__":
    unittest.main()
