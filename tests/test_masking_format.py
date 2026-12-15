import unittest

from grid_patterns import build_fixed_patterns
from main import run_pipeline
from masking_format import (SPLIT_POSITIONS, TOP_LEFT_POSITIONS, apply_mask,
                            get_format_string, make_mask, place_format_string)

# what 'known' should look like at version 1, level L, mask 0 in byte mode
# (checked against the reference QR in the brief)
KNOWN_QR = [
    "111111100101101111111",
    "100000100111001000001",
    "101110101101101011101",
    "101110100101001011101",
    "101110100010101011101",
    "100000100000101000001",
    "111111101010101111111",
    "000000001101100000000",
    "111011111111011000100",
    "011001000010001000111",
    "001101111000100010011",
    "011100011110001000001",
    "001101100100101010000",
    "000000001111010100111",
    "111111101111011101011",
    "100000101101110110000",
    "101110101011011101011",
    "101110100000001100010",
    "101110101010100011001",
    "100000101110001110010",
    "111111101010101100011",
]


class MaskTests(unittest.TestCase):
    def setUp(self):
        self.grid, self.reserved = build_fixed_patterns()

    def test_mask_0_only_flips_data_cells_where_row_plus_col_is_even(self):
        mask = make_mask(self.reserved, 0)
        for row in range(21):
            for col in range(21):
                should_flip = not self.reserved[row][col] and (row + col) % 2 == 0
                self.assertEqual(bool(mask[row][col]), should_flip)

    def test_reserved_cells_stay_the_same(self):
        masked = apply_mask(self.grid, self.reserved)
        self.assertTrue((masked[self.reserved] == self.grid[self.reserved]).all())

    def test_masking_twice_undoes_it(self):
        twice = apply_mask(apply_mask(self.grid, self.reserved), self.reserved)
        self.assertTrue((twice == self.grid).all())


class FormatStringTests(unittest.TestCase):
    def test_level_l_mask_0(self):
        self.assertEqual(get_format_string("L", 0), "111011111000100")

    def test_other_levels_match_thonkys_table(self):
        self.assertEqual(get_format_string("M", 0), "101010000010010")
        self.assertEqual(get_format_string("H", 7), "000100000111011")

    def test_bad_level_or_mask_gives_an_error(self):
        with self.assertRaises(ValueError):
            get_format_string("X", 0)
        with self.assertRaises(ValueError):
            get_format_string("L", 8)

    def test_format_string_is_in_both_places(self):
        grid, _ = build_fixed_patterns()
        bits = get_format_string("L", 0)
        grid = place_format_string(grid, bits)
        for positions in (TOP_LEFT_POSITIONS, SPLIT_POSITIONS):
            self.assertEqual("".join(str(grid[row][col]) for row, col in positions), bits)


class WholeQRTests(unittest.TestCase):
    def test_known_matches_the_reference(self):
        grid = run_pipeline("known")
        self.assertEqual(["".join(str(cell) for cell in row) for row in grid], KNOWN_QR)

    def test_unsupported_text_gives_no_grid(self):
        self.assertIsNone(run_pipeline("From α to ɷ..."))


if __name__ == "__main__":
    unittest.main()
