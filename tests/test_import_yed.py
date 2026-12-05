from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from sema.import_pairs import import_pairs
from sema.import_yed import import_yed


G = "{http://graphml.graphdrawing.org/xmlns}"
Y = "{http://www.yworks.com/xml/graphml}"


class ImportYedTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "diagram.graphml"
        self.root = ET.Element(f"{G}graphml")
        self.graph = ET.SubElement(self.root, f"{G}graph", edgedefault="directed")

    def node(self, node_id, name, graph=None):
        node = ET.SubElement(self.graph if graph is None else graph, f"{G}node", id=node_id)
        data = ET.SubElement(node, f"{G}data", key="nodegraphics")
        shape = ET.SubElement(data, f"{Y}ShapeNode")
        if name is not None:
            ET.SubElement(shape, f"{Y}NodeLabel").text = name
        return node

    def edge(self, source, target, arrows=None, directed=None, graph=None):
        attributes = {"source": source, "target": target}
        if directed is not None:
            attributes["directed"] = directed
        edge = ET.SubElement(self.graph if graph is None else graph, f"{G}edge", attributes)
        if arrows is not None:
            data = ET.SubElement(edge, f"{G}data", key="edgegraphics")
            line = ET.SubElement(data, f"{Y}PolyLineEdge")
            ET.SubElement(line, f"{Y}Arrows", source=arrows[0], target=arrows[1])

    def read_pairs(self):
        ET.ElementTree(self.root).write(self.path, encoding="utf-8", xml_declaration=True)
        return import_yed(self.path)

    def test_names_arrows_and_isolated_nodes(self):
        self.node("n0", " ByKind ")
        self.node("n1", "Café & <Tea>\nDrinks")
        self.node("n2", "Isolated")
        self.edge("n0", "n1", ("none", "standard"))

        self.assertEqual(self.read_pairs(), [("ByKind", "Café & <Tea>\nDrinks")])

    def test_visual_arrows_reverse_expand_and_ignore_connections(self):
        self.node("n0", "Parent")
        self.node("n1", "Child")
        self.edge("n1", "n0", ("standard", "none"))
        self.edge("n0", "n1", ("standard", "standard"))
        self.edge("n0", "n1", ("none", "none"))

        self.assertEqual(
            self.read_pairs(),
            [("Parent", "Child"), ("Parent", "Child"), ("Child", "Parent")],
        )

    def test_colons_are_replaced_with_spaces_in_both_names(self):
        self.node("n0", ":By:Kind:")
        self.node("n1", "Café::Tea")
        self.edge("n0", "n1")

        self.assertEqual(self.read_pairs(), [("By Kind", "Café  Tea")])

    def test_duplicate_names_are_checked_after_colon_replacement(self):
        self.node("n0", "By:Kind")
        self.node("n1", "Child")
        self.node("n2", "By Kind")
        self.node("n3", "Other")
        self.edge("n0", "n1")
        self.edge("n2", "n3")

        with self.assertLogs("sema.import_yed", level="ERROR"):
            self.assertEqual(self.read_pairs(), [("By Kind", "Child")])

    def test_colon_only_names_are_logged_and_skipped(self):
        self.node("n0", "Parent")
        self.node("n1", " : :: ")
        self.edge("n0", "n1")

        with self.assertLogs("sema.import_yed", level="ERROR"):
            self.assertEqual(self.read_pairs(), [])

    def test_diagram_builds_ontology_with_disjoint_parent_and_shared_child(self):
        self.node("n0", "ByColor")
        self.node("n1", "Red")
        self.node("n2", "Blue")
        self.node("n3", "Warm")
        self.edge("n0", "n1", ("none", "standard"))
        self.edge("n0", "n2", ("none", "standard"))
        self.edge("n1", "n3", ("standard", "none"))

        ontology = import_pairs(self.read_pairs())

        self.assertTrue(ontology["ByColor"].disjoint_children)
        self.assertFalse(ontology["Warm"].disjoint_children)
        self.assertIs(ontology["Red"].parents[0], ontology["ByColor"])
        self.assertIs(ontology["Red"].parents[1], ontology["Warm"])
        self.assertEqual(
            ontology["ByColor"].children, (ontology["Red"], ontology["Blue"])
        )

    def test_graphml_direction_without_arrow_metadata(self):
        self.node("n0", "Parent")
        self.node("n1", "Child")
        self.edge("n0", "n1")
        self.edge("n1", "n0", directed="false")
        self.edge("n1", "n0", directed="0")
        undirected = ET.SubElement(self.root, f"{G}graph", edgedefault="undirected")
        self.edge("n1", "n0", graph=undirected)
        self.edge("n1", "n0", directed="1", graph=undirected)

        self.assertEqual(self.read_pairs(), [("Parent", "Child"), ("Child", "Parent")])

    def test_duplicate_node_and_all_its_edges_are_skipped(self):
        self.node("n0", "Parent")
        self.node("n1", "Child")
        self.node("n2", " Parent ")
        self.node("n3", "Other")
        self.edge("n0", "n1")
        self.edge("n2", "n3")
        self.edge("n1", "n2")

        with self.assertLogs("sema.import_yed", level="ERROR") as logs:
            pairs = self.read_pairs()

        self.assertEqual(pairs, [("Parent", "Child")])
        self.assertEqual(len(logs.output), 1)
        self.assertIn("Parent", logs.output[0])
        self.assertIn("n2", logs.output[0])

    def test_isolated_duplicate_does_not_claim_a_connected_name(self):
        self.node("annotation", "Parent")
        self.node("parent", "Parent")
        self.node("child", "Child")
        self.edge("parent", "child")

        with self.assertNoLogs("sema.import_yed", level="ERROR"):
            self.assertEqual(self.read_pairs(), [("Parent", "Child")])

    def test_edges_can_precede_nodes_and_self_loops_are_connections(self):
        self.edge("n0", "n0")
        self.node("n0", "Self")

        self.assertEqual(self.read_pairs(), [("Self", "Self")])

    def test_nested_graph_labels_do_not_name_the_group(self):
        group = ET.SubElement(self.graph, f"{G}node", id="group")
        nested = ET.SubElement(group, f"{G}graph", edgedefault="directed")
        self.node("n0", "Parent", graph=nested)
        self.node("n1", "Child", graph=nested)
        self.edge("n0", "n1", graph=nested)
        self.edge("group", "n0")

        with self.assertLogs("sema.import_yed", level="ERROR"):
            self.assertEqual(self.read_pairs(), [("Parent", "Child")])

    def test_unlabeled_connected_nodes_are_logged_and_skipped(self):
        self.node("n0", "Parent")
        self.node("n1", " ")
        self.node("n2", None)
        self.edge("n0", "n1")
        self.edge("n2", "n0")

        with self.assertLogs("sema.import_yed", level="ERROR") as logs:
            self.assertEqual(self.read_pairs(), [])
        self.assertEqual(len(logs.output), 2)

    def test_empty_graph(self):
        self.assertEqual(self.read_pairs(), [])

    def test_invalid_xml_and_non_graphml_are_rejected(self):
        self.path.write_text("<graphml", encoding="utf-8")
        with self.assertRaises(ET.ParseError):
            import_yed(self.path)
        self.path.write_text("<unrelated />", encoding="utf-8")
        with self.assertRaises(ValueError):
            import_yed(self.path)


if __name__ == "__main__":
    unittest.main()
