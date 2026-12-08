"""Isolated synthetic checks for PH-01. No production imports or state."""
from fractions import Fraction
import unittest


UNITS = {
    "kg": ("mass", Fraction(1)),
    "t": ("mass", Fraction(1000)),
    "L": ("volume", Fraction(1)),
}


def normalize(amount, source, target):
    source_dimension, scale = UNITS[source]
    target_dimension, target_scale = UNITS[target]
    if source_dimension != target_dimension:
        raise ValueError("incompatible dimensions")
    return Fraction(amount) * scale / target_scale


def terminating(value):
    remainder = value.denominator
    for factor in (2, 5):
        while remainder % factor == 0:
            remainder //= factor
    return remainder == 1


def direct(requested, available, demand_minimum, demand_maximum):
    return 0 < requested <= available and demand_minimum <= requested <= demand_maximum


def transform(inputs, required, minimum_yield, allocated_outputs):
    if minimum_yield is None or any(inputs.get(key, 0) < value for key, value in required.items()):
        return False
    expected = inputs["primary"] * minimum_yield
    return all(amount >= 0 for amount in allocated_outputs) and sum(allocated_outputs) <= expected


class QuantityBasisTest(unittest.TestCase):
    def test_equal_normalized_quantities(self):
        self.assertEqual(normalize("9.75", "t", "kg"), Fraction("9750.0"))

    def test_source_bound(self):
        self.assertFalse(direct(1001, 1000, 100, 1200))

    def test_demand_bound(self):
        self.assertFalse(direct(999, 1000, 1000, 1500))

    def test_direct_boundary(self):
        self.assertTrue(direct(1000, 1000, 1000, 1000))

    def test_insufficient_expected_output(self):
        self.assertFalse(transform({"primary": 10000}, {"primary": 10000}, Fraction(4, 5), [8001]))

    def test_output_allocation_across_demands(self):
        self.assertTrue(transform({"primary": 10000}, {"primary": 10000}, Fraction(4, 5), [4700, 3300]))
        self.assertFalse(transform({"primary": 10000}, {"primary": 10000}, Fraction(4, 5), [4701, 3300]))

    def test_required_additional_input(self):
        self.assertFalse(transform({"primary": 10000}, {"primary": 10000, "aux": 50}, Fraction(4, 5), [8000]))

    def test_incompatible_dimension(self):
        with self.assertRaises(ValueError):
            normalize("1000", "L", "kg")

    def test_missing_conversion(self):
        with self.assertRaises(KeyError):
            normalize("1", "undocumented", "kg")

    def test_nonterminating(self):
        self.assertFalse(terminating(Fraction(1, 3)))
        self.assertTrue(terminating(Fraction(1, 40)))

    def test_unknown_yield(self):
        self.assertFalse(transform({"primary": 10000}, {"primary": 10000}, None, [8000]))

    def test_partial_and_below_expected(self):
        reserved_input = 10000
        processed_input = 4000
        planned_partial_output = processed_input * Fraction(4, 5)
        reported_partial_output = 3000
        self.assertEqual(reserved_input - processed_input, 6000)
        self.assertEqual(planned_partial_output - reported_partial_output, 200)

    def test_reconciliation_keeps_unresolved_mass(self):
        collected, delivered, accepted, rejected = 15000, 14800, 14600, 200
        self.assertEqual(accepted + rejected, delivered)
        self.assertEqual(collected - delivered, 200)
        self.assertNotEqual(collected, accepted)


if __name__ == "__main__":
    unittest.main()
