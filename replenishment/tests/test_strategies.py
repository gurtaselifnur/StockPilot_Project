from django.test import SimpleTestCase

from replenishment.strategies import FixedQuantityStrategy, LeadTimeStrategy


class StrategyTests(SimpleTestCase):

    def test_tc_elf_01_formula_example(self):
        """TC-ELF-01 → FR-28: minimum 100, kullanılabilir 80, günlük çıkış 10, termin 7 → 90."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 80, 10, 7), 90)

    def test_tc_elf_02_result_is_never_negative(self):
        """TC-ELF-02 → FR-28: stok çok fazlaysa öneri 0 olur, negatif olmaz."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 500, 0, 7), 0)

    def test_tc_elf_03_fraction_is_rounded_up(self):
        """TC-ELF-03 → FR-28: küsuratlı sonuç yukarı yuvarlanır (100 + 1.5×7 − 80 = 30.5 → 31)."""
        strategy = LeadTimeStrategy()
        self.assertEqual(strategy.calculate(100, 80, 1.5, 7), 31)

    def test_tc_elf_04_changing_strategy_changes_quantity(self):
        """TC-ELF-04 → FR-28: aynı veriyle farklı strateji farklı miktar hesaplar."""
        self.assertEqual(LeadTimeStrategy().calculate(100, 80, 10, 7), 90)
        self.assertEqual(FixedQuantityStrategy(250).calculate(100, 80, 10, 7), 250)
        