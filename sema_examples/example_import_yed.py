"""Load the yEd ontology and export its pairs to ``yed_ontology.txt``.

Run from the project root: python -m sema_examples.example_import_yed
"""

from sema.import_pairs import import_pairs
from sema.import_yed import import_yed
from sema.export_pairs_file import export_pairs_file


def main():
    pairs = import_yed(r"F:\2025_gamedev\semantical\yed_ontology.graphml")
    export_pairs_file(pairs, "yed_ontology.txt")
    ontology = import_pairs(pairs)
    ontology.recalc_all_children_refs()
    ontology.print_all()


if __name__ == "__main__":
    main()
