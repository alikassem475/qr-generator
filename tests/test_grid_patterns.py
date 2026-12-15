"""Tests for Person 3's fixed QR patterns, based on Thonky's tutorial."""

import unittest

import numpy as np

from grid_patterns import build_fixed_patterns


class FixedPatternTests(unittest.TestCase):
    def setUp(self):
        self.grid, self.reserved = build_fixed_patterns()

    def test_matrix_dimensions_and_types(self):
        self.assertEqual(self.grid.shape, (21, 21))
        self.assertEqual(self.reserved.shape, (21, 21))
        self.assertEqual(self.grid.dtype, np.uint8)
        self.assertEqual(self.reserved.dtype, np.bool_)

    def test_grid_contains_only_binary_values(self):
        self.assertTrue(np.isin(self.grid, [0, 1]).all())

    def test_three_finder_patterns(self):
        for top, left in ((0, 0), (0, 14), (14, 0)):
            finder = self.grid[top:top + 7, left:left + 7]
            
            self.assertTrue(np.all(finder[0, :] == 1))
            self.assertTrue(np.all(finder[6, :] == 1))
            self.assertTrue(np.all(finder[:, 0] == 1))
            self.assertTrue(np.all(finder[:, 6] == 1))
            
            self.assertTrue(np.all(finder[1, 1:6] == 0))
            self.assertTrue(np.all(finder[5, 1:6] == 0))
            self.assertTrue(np.all(finder[2:5, 1] == 0))
            self.assertTrue(np.all(finder[2:5, 5] == 0))
            self.assertTrue(np.all(finder[2:5, 2:5] == 1))

    def test_separators_are_only_on_inward_facing_edges(self):
        
        self.assertTrue(np.all(self.grid[7, 0:8] == 0))
        self.assertTrue(np.all(self.grid[0:8, 7] == 0))
        
        self.assertTrue(np.all(self.grid[7, 13:21] == 0))
        self.assertTrue(np.all(self.grid[0:8, 13] == 0))
        
        self.assertTrue(np.all(self.grid[13, 0:8] == 0))
        self.assertTrue(np.all(self.grid[13:21, 7] == 0))

    def test_separator_cells_are_reserved(self):
        self.assertTrue(np.all(self.reserved[7, 0:8]))
        self.assertTrue(np.all(self.reserved[0:8, 7]))
        self.assertTrue(np.all(self.reserved[7, 13:21]))
        self.assertTrue(np.all(self.reserved[0:8, 13]))
        self.assertTrue(np.all(self.reserved[13, 0:8]))
        self.assertTrue(np.all(self.reserved[13:21, 7]))

    def test_timing_patterns_alternate_and_start_and_end_dark(self):
        expected = [1, 0, 1, 0, 1]
        self.assertEqual(self.grid[6, 8:13].tolist(), expected)
        self.assertEqual(self.grid[8:13, 6].tolist(), expected)
        self.assertTrue(np.all(self.reserved[6, 8:13]))
        self.assertTrue(np.all(self.reserved[8:13, 6]))

    def test_dark_module_location(self):
        self.assertEqual(self.grid[13, 8], 1)
        self.assertTrue(self.reserved[13, 8])

    def test_both_format_information_areas_are_reserved(self):
        
        self.assertTrue(np.all(self.reserved[8, 0:6]))
        self.assertTrue(self.reserved[8, 7])
        self.assertTrue(self.reserved[8, 8])
        self.assertTrue(self.reserved[7, 8])
        self.assertTrue(np.all(self.reserved[0:6, 8]))
        
        self.assertTrue(np.all(self.reserved[8, 13:21]))
        self.assertTrue(np.all(self.reserved[14:21, 8]))

    def test_unoccupied_cells_are_available_for_data(self):
        
        self.assertFalse(self.reserved[10, 10])


if __name__ == "__main__":
    unittest.main()
