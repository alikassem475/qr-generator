

from __future__ import annotations

import logging
import sys

import numpy as np
from reedsolo import RSCodec

from data_encoding import (DATA_CODEWORDS, DEMO_STRINGS, EncodingError,
                           encode_text, get_user_text)
# added by Ali for steps 5-7
from data_placement import grid_to_text, place_data
from grid_patterns import build_fixed_patterns
from masking_format import apply_mask_and_format

EC_CODEWORDS = 7                                # 1-L has 7 error-correction codewords
TOTAL_CODEWORDS = DATA_CODEWORDS + EC_CODEWORDS  # 26

log = logging.getLogger("main")


# error correction 

def make_ec_codewords(data_codewords: list[int]) -> list[int]:
    """Use reedsolo to make the 7 error-correction codewords for the 19 data codewords."""
    log.info("STEP 3 - Error correction")
    if len(data_codewords) != DATA_CODEWORDS:
        raise ValueError(f"Expected {DATA_CODEWORDS} data codewords, got {len(data_codewords)}.")

    # reedsolo's defaults (GF(256), polynomial 0x11D, generator root 2) are the ones QR uses.
    # encode() returns the data followed by the error-correction bytes.
    encoded = RSCodec(EC_CODEWORDS).encode(bytes(data_codewords))
    ec = list(encoded[DATA_CODEWORDS:])

    log.info("  Reed-Solomon      : %d error-correction codewords from %d data codewords",
             EC_CODEWORDS, DATA_CODEWORDS)
    log.info("  EC codewords      : %s", ec)
    log.info("  EC codewords (bin): %s", _binary(ec))
    return ec


# Step 4: final message 

def make_final_message(data_codewords: list[int], ec_codewords: list[int]) -> list[int]:
    """Join the error-correction codewords after the data codewords (26 in total)."""
    log.info("STEP 4 - Final message")
    final = list(data_codewords) + list(ec_codewords)
    if len(final) != TOTAL_CODEWORDS:
        raise ValueError(f"Final message has {len(final)} codewords, expected {TOTAL_CODEWORDS}.")

    log.info("  Structure         : %d data + %d error correction = %d codewords", len(data_codewords), len(ec_codewords), len(final))
    log.info("  Final codewords   : %s", final)
    log.info("  Final message     : %s", _binary(final))
    return final


# Running everything in order

def run_pipeline(text: str) -> np.ndarray | None:
    """Run steps 1-7 on one text. Returns the finished grid, or None if it can't be encoded."""
    log.info("Input: %r", text)
    try:
        result = encode_text(text)                          # steps 1 + 2 
    except EncodingError as err:
        log.info("")
        log.info("Result: could not encode. %s", err)
        return None

    ec = make_ec_codewords(result.codewords)                # step 3
    final = make_final_message(result.codewords, ec)        # step 4

    # steps 5-7 (added by Ali)
    grid, reserved = build_fixed_patterns()                 # step 5a
    log_fixed_patterns(grid, reserved)
    grid = place_data(grid, reserved, final)                # step 5b
    grid = apply_mask_and_format(grid, reserved)            # steps 6 + 7
    log.info("")
    log.info("Result: the finished QR code as a numeric array (1 = black, 0 = white)")
    log.info("%s", grid)
    return grid


def log_fixed_patterns(grid, reserved):
    """Log step 5a, because grid_patterns.py doesn't log anything. (added by Ali)"""
    log.info("STEP 5a - Fixed patterns")
    log.info("Finder patterns, separators, timing patterns and the dark module:")
    log.info("%s", grid_to_text(grid))
    log.info("Reserved cells (1 = data can't go here):")
    log.info("%s", grid_to_text(reserved.astype(int)))
    log.info("Free cells left for the data: %d", (~reserved).sum())


def run_to_file(text: str, filename: str, title: str) -> np.ndarray | None:
    """Run the pipeline, sending all log output to the screen and to `filename`."""
    root = logging.getLogger()
    file_handler = logging.FileHandler(filename, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(message)s"))
    root.addHandler(file_handler)
    try:
        log.info("========== %s ==========", title)
        return run_pipeline(text)
    finally:
        root.removeHandler(file_handler)
        file_handler.close()


def _binary(codewords: list[int]) -> str:
    return " ".join(format(c, "08b") for c in codewords)


def main() -> None:
    # Everything logged by data_encoding  and by this file goes to the screen;
    # run_to_file() adds a file as well.
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    args = sys.argv[1:]

    if args:
        text = get_user_text() if args[0] == "--input" else args[0]
        run_to_file(text, "demo_custom.txt", "Custom string")
        print("\nSaved to demo_custom.txt")
        return

    for number, text in enumerate(DEMO_STRINGS, start=1):
        run_to_file(text, f"demo_{number}.txt", f"String {number}")
        print()
    print("Saved demo_1.txt to demo_5.txt")


if __name__ == "__main__":
    main()
