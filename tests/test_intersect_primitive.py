import unittest

from sema.intersect_primitive import (
    EMPTY,
    intersect_interval,
    intersect_primitive_deep,
    intersect_primitive_shallow,
    is_primitive_pair,
    simplify_set,
)
from sema.recursive_functions import intersect_deep, is_subset_primitive


class IntersectPrimitiveTests(unittest.TestCase):
    def test_is_primitive_pair_checks_for_references(self):
        self.assertTrue(is_primitive_pair(("..", 1, 2), 1))
        self.assertFalse(is_primitive_pair(":Robot", 1))
        self.assertFalse(is_primitive_pair("Robot", ":Robot"))

    def test_shallow_intersects_equal_scalars_and_returns_empty_for_mismatches(self):
        left = 4.0
        self.assertIs(intersect_primitive_shallow(left, 4), left)
        self.assertEqual(intersect_primitive_shallow(4, 5), EMPTY)
        self.assertEqual(intersect_primitive_shallow("red", "red"), "red")
        self.assertEqual(intersect_primitive_shallow("red", "blue"), EMPTY)
        self.assertEqual(intersect_primitive_shallow(None, "red"), "red")
        self.assertEqual(EMPTY, ("empty",))

    def test_shallow_preserves_the_numeric_operand_inside_an_interval(self):
        interval = ("<N", 5)
        number = 4.0
        self.assertIs(intersect_primitive_shallow(interval, number), number)
        self.assertIs(intersect_primitive_shallow(number, interval), number)
        self.assertEqual(intersect_primitive_shallow(interval, 4.5), EMPTY)
        self.assertEqual(intersect_primitive_shallow(interval, 5), EMPTY)

    def test_bounded_open_interval_can_be_intersected_again(self):
        interval = intersect_primitive_shallow((">", 0), ("..", 0, 5))
        self.assertEqual(interval, ("..", 0, 5, False, True))
        self.assertEqual(intersect_primitive_deep(interval, 0), EMPTY)
        self.assertEqual(intersect_primitive_deep(interval, 2), 2)
        self.assertEqual(intersect_primitive_deep(interval, 5), 5)
        self.assertEqual(intersect_primitive_deep(interval, 6), EMPTY)

    def test_inclusive_real_intervals_preserve_endpoints(self):
        upper = ("<=", 1.5)
        lower = (">=", 1.5)
        self.assertEqual(intersect_interval(upper, ("<=", 3)), upper)
        self.assertEqual(intersect_interval(lower, (">=", 0)), lower)
        self.assertEqual(intersect_interval(upper, ("<", 1.5)), ("<", 1.5))
        self.assertEqual(intersect_interval(lower, (">", 1.5)), (">", 1.5))
        self.assertEqual(intersect_interval(lower, upper), 1.5)
        self.assertEqual(intersect_primitive_shallow(upper, 1.5), 1.5)
        self.assertEqual(intersect_primitive_shallow(lower, 1.5), 1.5)

    def test_inclusive_integer_intervals_round_fractional_bounds(self):
        cases = (("<=N", 4, 5), (">=N", 5, 4))
        for operator, inside, outside in cases:
            with self.subTest(operator=operator):
                interval = (operator, 4.5)
                self.assertEqual(intersect_primitive_shallow(interval, inside), inside)
                self.assertIs(intersect_primitive_shallow(interval, outside), EMPTY)
                self.assertIs(intersect_primitive_shallow(interval, 4.5), EMPTY)
        self.assertEqual(intersect_interval((">=N", 2), ("<=N", 4)), ("..N", 2, 4))
        self.assertEqual(intersect_primitive_shallow(("<=N", 4), 4), 4)
        self.assertEqual(intersect_primitive_shallow((">=N", 2), 2), 2)

    def test_boolean_intersections_reject_concrete_non_boolean_operands(self):
        for other in (0, 1.0, float("inf"), "true", ("<=", 3), ("..", 3, 2)):
            with self.subTest(other=other):
                with self.assertRaises(TypeError):
                    intersect_primitive_shallow(True, other)
                with self.assertRaises(TypeError):
                    intersect_primitive_shallow(other, True)
        with self.assertRaises(TypeError):
            intersect_interval((">=N", 2), False)
        with self.assertRaises(TypeError):
            intersect_primitive_deep(("or", True), ("or", True, 1))
        with self.assertRaises(TypeError):
            intersect_deep(True, 1)

    def test_boolean_intersections_preserve_boolean_and_special_values(self):
        self.assertIs(intersect_primitive_deep(True, True), True)
        self.assertIs(intersect_primitive_deep(True, False), EMPTY)
        self.assertIs(intersect_primitive_deep(None, False), False)
        self.assertIs(intersect_primitive_deep(True, EMPTY), EMPTY)
        self.assertEqual(simplify_set(("or", True, 1)), ("or", True, 1))
        self.assertFalse(is_subset_primitive(True, 1))

    def test_deep_rejects_unsupported_containers_even_in_unmatched_options(self):
        for invalid in ([], set(), {}):
            with self.subTest(container=type(invalid)):
                with self.assertRaises(TypeError):
                    intersect_primitive_deep(1, invalid)
                with self.assertRaises(TypeError):
                    intersect_primitive_deep(("or", 1, ("or", invalid)), EMPTY)

    def test_deep_intersects_each_right_option_with_all_left_options(self):
        left = ("or", "red", ("or", "green", "blue"))
        right = ("or", "blue", "red", "green", "yellow")
        self.assertEqual(
            intersect_primitive_deep(left, right), ("or", "blue", "red", "green")
        )

    def test_deep_removes_earlier_subsets_and_skips_later_subsets(self):
        covering = ("..", 1, 3)
        left = ("or", 2, 8, covering, 1)
        self.assertEqual(
            intersect_primitive_deep(left, ("..", 0, 10)), ("or", 8, covering)
        )
        self.assertEqual(
            intersect_primitive_deep(("or", 2, covering), ("or", 2, ("..", 0, 4))),
            ("or", covering),
        )

    def test_deep_returns_reusable_empty_and_preserves_legacy_empty(self):
        result = intersect_primitive_deep(("or", 1, 2), ("or", 3, 4))
        self.assertIs(result, EMPTY)
        self.assertIs(intersect_primitive_deep(result, 1), EMPTY)
        self.assertEqual(intersect_deep(1, 2), set())
        self.assertTrue(is_subset_primitive(a=("..", 1, 3), b=2))


if __name__ == "__main__":
    unittest.main()
