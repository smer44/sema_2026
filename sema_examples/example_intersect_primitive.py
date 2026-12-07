"""Run with ``python -m sema_examples.example_intersect_primitive``."""

from sema.intersect_primitive import (
    EMPTY,
    intersect_interval,
    intersect_primitive_deep,
    intersect_primitive_shallow,
    is_primitive_pair,
    is_subset_primitive,
    simplify_set,
)


def generated_example() -> None:
    interval = ("..", 1, 5)
    narrower = ("..", 2, 3)

    print("is_primitive_pair")
    print("Interval and number", is_primitive_pair(interval, 3))  # True
    print("Entity reference and number", is_primitive_pair(":Sensor", 3))  # False

    print("\nintersect_primitive_shallow")
    print("Equal numbers", intersect_primitive_shallow(4.0, 4))  # 4.0
    disjoint = intersect_primitive_shallow(4, 5)
    print("Different numbers", disjoint)  # ('empty',)
    print("Shared EMPTY result", disjoint is EMPTY)  # True
    print("Unrestricted and literal", intersect_primitive_shallow(None, "manual"))  # manual
    print("Number inside the interval", intersect_primitive_shallow(interval, 3))  # 3
    print("Number outside the interval", intersect_primitive_shallow(interval, 6))  # ('empty',)

    print("\nintersect_interval")
    # The N suffix restricts the result to integers.
    integer_overlap = intersect_interval(("..N", 1, 5), (">", 2.5))
    print("Integer overlap", integer_overlap)  # ('..N', 3, 5)
    # The final two flags say whether the lower and upper bounds are included.
    real_overlap = intersect_interval((">", 1), interval)
    print("Real overlap with an open lower bound", real_overlap)  # ('..', 1, 5, False, True)

    print("\nintersect_primitive_deep")
    choices = ("or", 2, interval, "manual")
    print("Alternatives with a number", intersect_primitive_deep(choices, 3))  # ('or', 3)
    # The surviving interval covers the separate intersection at 2.
    allowed = ("or", "manual", ("..", 2, 4))
    overlap = intersect_primitive_deep(choices, allowed)
    print("Two sets of alternatives", overlap)  # ('or', 'manual', ('..', 2, 4))
    try:
        intersect_primitive_deep([1, 2], 2)
    except TypeError as error:
        print("Unsupported list raises", type(error).__name__)  # TypeError

    print("\nis_subset_primitive")
    # The first argument is the containing constraint.
    print("1 through 5 contains 2 through 3", is_subset_primitive(interval, narrower))  # True
    print("2 through 3 contains 1 through 5", is_subset_primitive(narrower, interval))  # False

    print("\nsimplify_set")
    # Flatten the nested alternatives and drop the subset, duplicate, and EMPTY.
    alternatives = ("or", interval, narrower, ("or", "manual", "manual", EMPTY))
    print("Simplified alternatives", simplify_set(alternatives))  # ('or', ('..', 1, 5), 'manual')

def my_example():
    interval = ("..N", 1, 5)
    narrower = ("..", 2, 3)
    value = 4.5
    example_set = ("or", interval, narrower, value)
    print("Simplified alternatives", simplify_set(example_set))

    print("Intersect N 1..5 and 2..3",  intersect_primitive_deep(interval, narrower))

    big = (">" , 10)
    small = ("<=" , 5)
    big_or_small = ("or", big, small)
    intever_value =  ("..N", 5, 7)

    print("Intersect big or small and value: ", intersect_primitive_deep(big_or_small, intever_value))

    # Inclusive bounds keep both endpoints. The N suffix restricts the result to integers.

    intever_interval2 = ("..N", 7, 9)

    print("Intersect intervals producing an integer 5..7 vs 7..9 : ", intersect_primitive_deep(intever_value, intever_interval2))

    real_interval = ("<=", 7)
    real_interval2 = (">=", 7)

    print("Intersect real intervals producing one value : ",          intersect_primitive_deep(real_interval, real_interval2))



if __name__ == "__main__":
    #generated_example()
    my_example()

