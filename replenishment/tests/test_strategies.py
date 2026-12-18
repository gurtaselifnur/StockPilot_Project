from django.test import SimpleTestCase

from replenishment.strategies import FixedQuantityStrategy, LeadTimeStrategy


class StrategyTests(SimpleTestCase):

    def test_tc_elf_01_formula_example(self):
        """TC-ELF-01 → FR-28: minimum 100, available 80, daily issue 10, lead time 7 → 90."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 80, 10, 7), 90)

    def test_tc_elf_06_result_is_never_negative(self):
        """TC-ELF-06 → FR-28: if there is plenty of stock the result is 0, never negative."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 500, 0, 7), 0)

    def test_tc_elf_07_fraction_is_rounded_up(self):
        """TC-ELF-07 → FR-28: a fractional result is rounded up (100 + 1.5×7 − 80 = 30.5 → 31)."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 80, 1.5, 7), 31)

    def test_tc_elf_03_changing_strategy_changes_quantity(self):
        """TC-ELF-03 → FR-28: with the same data, a different strategy calculates a different quantity."""
        self.assertEqual(LeadTimeStrategy().calculate(100, 80, 10, 7), 90)
        self.assertEqual(FixedQuantityStrategy(250).calculate(100, 80, 10, 7), 250)
