"""Steps 6 and 7: masking and format information (Person 5's part, written by Ali).

Step 6, masking: we only use mask pattern 0, which flips a data cell when
(row + column) is even. Reserved cells never get masked.

Step 7, format information: a 15-bit string worked out from the error
correction level and the mask number.
  1. level bits (L = 01) + mask bits (0 = 000) gives 5 bits
  2. add ten 0s on the end and divide by the generator 10100110111 using XOR
  3. stick the 10-bit remainder on the end of the 5 bits
  4. XOR all 15 bits with 101010000010010
It goes in twice: around the top left finder pattern, and split between the
bottom left and top right finder patterns.

Based on https://www.thonky.com/qr-code-tutorial/data-masking
and https://www.thonky.com/qr-code-tutorial/format-version-information
"""

import logging

import numpy as np

from data_placement import grid_to_text

logger = logging.getLogger(__name__)

ECC_LEVELS = {"L": "01", "M": "00", "Q": "11", "H": "10"}
GENERATOR = "10100110111"
FORMAT_MASK = "101010000010010"

# only mask 0 is needed for stage 1, but the others could be added here
MASKS = {
    0: lambda row, col: (row + col) % 2 == 0,
}

# where each of the 15 format bits goes (bit 0 is the leftmost one)
TOP_LEFT_POSITIONS = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
                      (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
SPLIT_POSITIONS = [(20, 8), (19, 8), (18, 8), (17, 8), (16, 8), (15, 8), (14, 8),
                   (8, 13), (8, 14), (8, 15), (8, 16), (8, 17), (8, 18), (8, 19), (8, 20)]


def make_mask(reserved, mask=0):
    """Return a grid with a 1 on every data cell that the mask flips."""
    rows, cols = np.indices(reserved.shape)
    flip = MASKS[mask](rows, cols)
    return (flip & ~reserved).astype(np.uint8)


def apply_mask(grid, reserved, mask=0):
    """Step 6: flip the data cells picked by the mask and return the new grid."""
    if mask not in MASKS:
        raise ValueError(f"mask {mask} isn't supported yet")
    mask_grid = make_mask(reserved, mask)
    masked = grid ^ mask_grid    # XOR flips every cell where the mask has a 1

    logger.info("STEP 6 - Data masking")
    logger.info("Mask pattern %d: flip a data cell when (row + column) %% 2 == 0", mask)
    logger.info("%d of the %d data cells get flipped", mask_grid.sum(), (~reserved).sum())
    logger.info("Before masking ('.' = reserved cell, not masked):")
    logger.info("%s", grid_to_text(grid, reserved))
    logger.info("Mask pattern (1 = flip):")
    logger.info("%s", grid_to_text(mask_grid, reserved))
    logger.info("After masking:")
    logger.info("%s", grid_to_text(masked, reserved))
    return masked


def get_format_string(ecc_level="L", mask=0):
    """Step 7: work out the 15-bit format string for an error correction level and mask."""
    if ecc_level not in ECC_LEVELS:
        raise ValueError(f"unknown error correction level {ecc_level!r}")
    if mask < 0 or mask > 7:
        raise ValueError(f"mask has to be between 0 and 7, not {mask}")

    logger.info("STEP 7 - Format information")
    mask_bits = format(mask, "03b")
    start = ECC_LEVELS[ecc_level] + mask_bits
    logger.info("Level %s (%s) + mask %d (%s) = %s",
                ecc_level, ECC_LEVELS[ecc_level], mask, mask_bits, start)

    # polynomial division: keep XOR-ing with the generator (padded with 0s to
    # the same length) until there are 10 bits or fewer left
    bits = (start + "0" * 10).lstrip("0")
    while len(bits) > 10:
        divisor = GENERATOR + "0" * (len(bits) - len(GENERATOR))
        result = format(int(bits, 2) ^ int(divisor, 2), f"0{len(bits)}b")
        logger.info("  %s XOR %s = %s", bits, divisor, result)
        bits = result.lstrip("0")
    remainder = bits.zfill(10)
    logger.info("Remainder (error correction bits): %s", remainder)

    combined = start + remainder
    format_string = format(int(combined, 2) ^ int(FORMAT_MASK, 2), "015b")
    logger.info("%s XOR %s = %s", combined, FORMAT_MASK, format_string)
    return format_string


def place_format_string(grid, format_string):
    """Write the 15 format bits into both places and return the new grid."""
    if len(format_string) != 15:
        raise ValueError(f"format string should be 15 bits, not {len(format_string)}")
    new_grid = grid.copy()
    for i, bit in enumerate(format_string):
        row, col = TOP_LEFT_POSITIONS[i]
        new_grid[row, col] = int(bit)
        row, col = SPLIT_POSITIONS[i]
        new_grid[row, col] = int(bit)
    logger.info("Format string written next to the top left finder and split "
                "between the bottom left and top right finders")
    return new_grid


def apply_mask_and_format(grid, reserved, ecc_level="L", mask=0):
    """Steps 6 and 7 together. This is the function gui.py and main.py call."""
    masked = apply_mask(grid, reserved, mask)
    final = place_format_string(masked, get_format_string(ecc_level, mask))
    logger.info("Finished QR code (1 = black, 0 = white):")
    logger.info("%s", grid_to_text(final))
    return final
