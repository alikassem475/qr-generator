"""Step 5b: putting the data bits into the QR code (Person 4's part, written by Ali).

The 26 codewords from step 4 make 208 bits. They go into every cell that isn't
reserved, starting in the bottom right corner and working in strips two
columns wide. The first strip goes up, the next one comes down, and so on.
In each strip the right column gets filled before the left one. Column 6 is the
vertical timing pattern so it gets skipped completely.

Version 1 has exactly 208 free cells, so there are no remainder bits.

Based on https://www.thonky.com/qr-code-tutorial/module-placement-matrix
"""

import logging

logger = logging.getLogger(__name__)

TIMING_COLUMN = 6


def get_bits(codewords):
    """Join the codewords into one string of bits, 8 bits each."""
    return "".join(format(codeword, "08b") for codeword in codewords)


def zigzag_order(reserved):
    """Return (row, col) for every free cell, in the order the bits go in."""
    size = len(reserved)
    order = []
    col = size - 1
    going_up = True

    while col > 0:
        if col == TIMING_COLUMN:
            col -= 1    # jump over the timing column

        if going_up:
            rows = range(size - 1, -1, -1)
        else:
            rows = range(size)

        for row in rows:
            for c in [col, col - 1]:
                if not reserved[row][c]:
                    order.append((row, c))

        going_up = not going_up
        col -= 2
    return order


def place_data(grid, reserved, final_codewords):
    """Put the final message bits into the grid and return the new grid."""
    logger.info("STEP 5b - Data placement")
    bits = get_bits(final_codewords)
    order = zigzag_order(reserved)
    if len(bits) > len(order):
        raise ValueError(f"{len(bits)} bits won't fit in {len(order)} free cells")

    # any cells left over get 0s (this doesn't happen for version 1)
    remainder = len(order) - len(bits)
    bits += "0" * remainder

    new_grid = grid.copy()
    for (row, col), bit in zip(order, bits):
        new_grid[row, col] = int(bit)

    logger.info("Placed %d bits into %d free cells (%d remainder bits)",
                len(bits) - remainder, len(order), remainder)
    logger.info("First cells filled: %s", order[:8])
    logger.info("Last cells filled: %s", order[-8:])
    logger.info("Grid after placing the data (1 = black, 0 = white):")
    logger.info("%s", grid_to_text(new_grid))
    return new_grid


def grid_to_text(grid, reserved=None):
    """Turn a grid into rows of 0s and 1s so it can be printed or logged.

    If reserved is given, reserved cells show as '.' so the data cells stand out.
    """
    lines = []
    for row in range(len(grid)):
        cells = []
        for col in range(len(grid[row])):
            if reserved is not None and reserved[row][col]:
                cells.append(".")
            else:
                cells.append(str(grid[row][col]))
        lines.append(f"{row:2}  " + " ".join(cells))
    return "\n".join(lines)
