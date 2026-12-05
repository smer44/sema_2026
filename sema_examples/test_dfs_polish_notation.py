"""Test prefix expressions with DFS.

An operator precedes its operands: ("*", ("+", 2, 3), 4) means (2 + 3) * 4.
Run with: python -m unittest sema_examples.test_dfs_polish_notation -v
"""

import unittest

from sema import Dfs


def evaluate_expression(expression):
    def children(node):
        return node[1:] if isinstance(node, tuple) else ()

    def aggregate(node, children_results):
        if isinstance(node, tuple):
            return dfs.op_aggregate_fn(node[0], children_results)
        return node

    dfs = Dfs(
        # Distinct occurrences of an operator must have distinct traversal IDs.
        node_to_id_fn=id,
        children_fn=children,
        aggregate_fn=aggregate,
        # Mathematical expressions do not have ontology disjoint-parent rules.
        continue_fn=lambda dfs, entry: True,
    )
    dfs.dfs(expression)
    return dfs.last_result()


class DfsPolishNotationTests(unittest.TestCase):
    def test_basic_operators(self):
        for expression, expected in (
            (("+", 2, 3), 5),
            (("*", 4, 5), 20),
            (("-", 9, 4), 5),
            (("/", 7, 2), 3.5),
        ):
            with self.subTest(expression=expression):
                self.assertEqual(evaluate_expression(expression), expected)

    def test_nested_expression(self):
        # (2 + 3) * (10 - 4) = 30.
        expression = ("*", ("+", 2, 3), ("-", 10, 4))
        self.assertEqual(evaluate_expression(expression), 30)

    def test_subtraction_preserves_operand_order(self):
        # 10 - (3 - 1) = 8.
        self.assertEqual(evaluate_expression(("-", 10, ("-", 3, 1))), 8)

    def test_division_preserves_operand_order(self):
        # 24 / (12 / 3) = 6.
        self.assertEqual(evaluate_expression(("/", 24, ("/", 12, 3))), 6)

    def test_repeated_operator_in_separate_branches(self):
        expression = ("+", ("+", 1, 2), ("+", 4, 8))
        self.assertEqual(evaluate_expression(expression), 15)

    def test_addition_and_multiplication_with_multiple_operands(self):
        self.assertEqual(evaluate_expression(("+", 1, 2, 3, 4)), 10)
        self.assertEqual(evaluate_expression(("*", 2, 3, 4)), 24)

    def test_negative_and_fractional_operands(self):
        expression = ("+", -3, ("*", 2.5, 4))
        self.assertEqual(evaluate_expression(expression), 7)

    def test_numeric_literal(self):
        self.assertEqual(evaluate_expression(42), 42)


if __name__ == "__main__":
    unittest.main()
