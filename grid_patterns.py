"""
grid_patterns.py
================
Stage 1, Step 5a: fixed QR function patterns (Person 3).

This implementation follows Thonky's QR Code Tutorial:
https://www.thonky.com/qr-code-tutorial/module-placement-matrix

The project creates a Version 1 QR code:
- 21 x 21 modules
- three 7 x 7 finder patterns
- one-module separators on the inward-facing sides
- horizontal and vertical timing patterns
- one dark module
- reserved format-information locations

Array coordinates are [row, column].
Grid values: 0 = light/white, 1 = dark/black.
Reserved values: True means data placement must skip that cell.
"""

import numpy as np


QR_VERSION = 1
GRID_SIZE = 21


def _draw_finder_pattern(grid: np.ndarray, reserved: np.ndarray,
                         top: int, left: int) -> None:
    """Draw a 7 x 7 finder pattern at its top-left matrix coordinate."""
    for row in range(7):
        for col in range(7):
            is_dark = (
                row == 0 or row == 6
                or col == 0 or col == 6
                or (2 <= row <= 4 and 2 <= col <= 4)
            )
            grid[top + row, left + col] = int(is_dark)
            reserved[top + row, left + col] = True

    
    
    separator_cells = []

    separator_row = top + 7 if top == 0 else top - 1
    separator_col = left + 7 if left == 0 else left - 1

    
    
    col_start = max(0, left - 1)
    col_end = min(GRID_SIZE, left + 8)
    row_start = max(0, top - 1)
    row_end = min(GRID_SIZE, top + 8)

    separator_cells.extend((separator_row, col)
                           for col in range(col_start, col_end))
    separator_cells.extend((row, separator_col)
                           for row in range(row_start, row_end))

    for row, col in separator_cells:
        grid[row, col] = 0
        reserved[row, col] = True


def _reserve_format_information(reserved: np.ndarray) -> None:
    """Reserve both 15-module format-information strips for later use."""
    
    reserved[8, 0:6] = True
    reserved[8, 7] = True
    reserved[8, 8] = True
    reserved[7, 8] = True
    reserved[0:6, 8] = True

    
    reserved[8, 13:21] = True
    reserved[14:21, 8] = True


def build_fixed_patterns() -> tuple[np.ndarray, np.ndarray]:
    """
    Return the Version 1 QR matrix and its reserved-cell map.

    Returns:
        grid: 21 x 21 uint8 array; 0 is white and 1 is black.
        reserved: 21 x 21 bool array; True marks function/reserved modules.

    Version 1 has no alignment pattern. Thonky's alignment-pattern rules
    apply from Version 2 onwards.
    """
    grid = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.uint8)
    reserved = np.zeros((GRID_SIZE, GRID_SIZE), dtype=bool)

    
    _draw_finder_pattern(grid, reserved, 0, 0)
    _draw_finder_pattern(grid, reserved, 0, GRID_SIZE - 7)
    _draw_finder_pattern(grid, reserved, GRID_SIZE - 7, 0)

    
    
    
    for position in range(8, 13):
        value = 1 if position % 2 == 0 else 0
        grid[6, position] = value
        reserved[6, position] = True
        grid[position, 6] = value
        reserved[position, 6] = True

    
    
    dark_row = 4 * QR_VERSION + 9
    dark_col = 8
    grid[dark_row, dark_col] = 1
    reserved[dark_row, dark_col] = True

    
    _reserve_format_information(reserved)

    return grid, reserved
