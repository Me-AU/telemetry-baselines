import unittest
from datetime import timedelta

from signals import MISSING, REPEATED, SLOTS, SPLIT, START, STEP, Reading, clean, source


class Cleaning(unittest.TestCase):
    def test_counts_and_timestamps(self):
        rows = list(source())
        grid, repeated = clean(rows)
        self.assertEqual(len(rows), 383)
        self.assertEqual(len(grid), SLOTS)
        self.assertEqual(len(repeated), 7)
        self.assertEqual(set(repeated), {START + i * STEP for i in REPEATED})
        self.assertEqual({t for t, x in grid.items() if x is None}, {START + i * STEP for i in MISSING})
        self.assertEqual(sum(x is not None for x in grid.values()), 376)

    def test_prefix_is_unchanged(self):
        rows = list(source())
        full, _ = clean(rows)
        prefix, _ = clean(row for row in rows if row.time < SPLIT)
        self.assertEqual([x for t, x in full.items() if t < SPLIT],
                         [x for t, x in prefix.items() if t < SPLIT])

    def test_keep_first_and_do_not_fill_gaps(self):
        records = [Reading(START, 10, 22), Reading(START, 10, 27),
                   Reading(START + 2 * STEP, 8, 19)]
        grid, _ = clean(records)
        self.assertEqual(grid[START].power_kw, 22)
        self.assertIsNone(grid[START + STEP])

    def test_off_grid(self):
        with self.assertRaisesRegex(ValueError, "off grid"):
            clean([Reading(START + timedelta(seconds=1), 55, 71)])
