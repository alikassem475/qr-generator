import unittest

from data_placement import get_bits, place_data, zigzag_order
from grid_patterns import build_fixed_patterns


class DataPlacementTests(unittest.TestCase):
    def setUp(self):
        self.grid, self.reserved = build_fixed_patterns()
        self.order = zigzag_order(self.reserved)

    def test_there_are_208_free_cells(self):
        # 26 codewords x 8 bits = 208, so every free cell gets one bit
        self.assertEqual(len(self.order), 208)
        self.assertEqual(len(set(self.order)), 208)

    def test_starts_in_bottom_right_going_up(self):
        self.assertEqual(self.order[:4], [(20, 20), (20, 19), (19, 20), (19, 19)])

    def test_second_strip_comes_back_down(self):
        # the first strip stops at row 9 (above it is reserved), so the
        # second strip starts at row 9 and goes down to row 20
        strip = [cell for cell in self.order if cell[1] in (17, 18)]
        self.assertEqual(strip[0], (9, 18))
        self.assertEqual(strip[-1], (20, 17))

    def test_skips_reserved_cells_and_timing_column(self):
        for row, col in self.order:
            self.assertFalse(self.reserved[row][col])
            self.assertNotEqual(col, 6)

    def test_bits_go_in_the_right_order(self):
        codewords = list(range(26))
        grid = place_data(self.grid, self.reserved, codewords)
        read_back = "".join(str(grid[row][col]) for row, col in self.order)
        self.assertEqual(read_back, get_bits(codewords))

    def test_original_grid_is_not_changed(self):
        before = self.grid.copy()
        place_data(self.grid, self.reserved, [255] * 26)
        self.assertTrue((self.grid == before).all())

    def test_too_many_codewords_gives_an_error(self):
        with self.assertRaises(ValueError):
            place_data(self.grid, self.reserved, [0] * 27)


if __name__ == "__main__":
    unittest.main()
