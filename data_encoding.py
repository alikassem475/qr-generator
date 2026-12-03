"""
data_encoding.py
================
Stage 1, Steps 1 and 2 of the QR generator: data analysis and data encoding.
Author: Ali Kassem (Person 1)

Turns the user's text into the 19 data codewords that a Version 1, level L
QR code needs. The next step (error correction, Person 2) passes these
codewords to reedsolo to get the 7 error-correction codewords.

Follows Thonky's QR Code Tutorial:
    Step 1, data analysis:  https://www.thonky.com/qr-code-tutorial/data-analysis
    Step 2, data encoding:  https://www.thonky.com/qr-code-tutorial/data-encoding
    Capacity (17 bytes):    https://www.thonky.com/qr-code-tutorial/character-capacities
    Codewords (19 data):    https://www.thonky.com/qr-code-tutorial/error-correction-table

How the rest of the group uses this module:

    from data_encoding import encode_text, EncodingError

    try:
        result = encode_text(user_text)
    except EncodingError as err:
        print(err)                  # plain-English reason, safe to show the user
    else:
        result.codewords            # list of 19 ints (0-255) -> reedsolo

Logging: every step is written to the logger named "data_encoding" at INFO
level. Whoever runs the program (the main script) decides where that output
goes, for example the screen or demo_1.txt ... demo_5.txt.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from itertools import cycle, islice
from typing import NoReturn

logger = logging.getLogger(__name__)

# --- Fixed values for Version 1, error-correction level L, byte mode ---------
CHARSET = "iso-8859-1"      # QR standard default character set for byte mode
MODE_INDICATOR = "0100"     # 4-bit mode indicator for byte mode
COUNT_BITS = 8              # character count indicator length (versions 1-9, byte mode)
MAX_BYTES = 17              # byte-mode capacity of a 1-L code
DATA_CODEWORDS = 19         # number of data codewords in a 1-L code
TOTAL_DATA_BITS = DATA_CODEWORDS * 8        # 152 bits
MAX_TERMINATOR_BITS = 4
PAD_BYTES = ("11101100", "00010001")        # 236 and 17, used in turn to fill space

# The five strings the brief asks us to demonstrate
DEMO_STRINGS = (
    "known",
    "We've succeeded!",
    "~¡256_-_aA&ñ",
    "From α to ɷ...",
    "Sugarplum_Fairy_Nightmare",
)


class EncodingError(ValueError):
    """Raised when text can't be encoded. The message is written for the user."""


@dataclass
class EncodedData:
    """Everything produced by steps 1 and 2, kept together for logging and later steps."""

    text: str               # the original input
    data_bytes: bytes       # the input as ISO-8859-1 bytes
    bit_string: str         # the full 152-bit data string
    codewords: list[int]    # the 19 data codewords as integers 0-255


# --- Step 0: input ------------------------------------------------------------

def get_user_text(prompt: str = "Enter text to encode: ") -> str:
    """Ask the user for text at the command line."""
    return input(prompt)


# --- Step 1: data analysis ----------------------------------------------------

def analyse_text(text: str) -> bytes:
    """Check that the text fits a Version 1-L byte-mode QR code.

    Returns the text as ISO-8859-1 bytes. Raises EncodingError with a
    plain-English reason if the text is empty, contains characters outside
    ISO-8859-1, or is longer than 17 bytes.
    """
    logger.info("STEP 1 - Data analysis")
    logger.info("  Input text        : %r", text)
    logger.info("  Length            : %d characters", len(text))

    if not text:
        _fail(1, "No text entered. Type something to encode.")

    # ISO-8859-1 covers exactly the first 256 Unicode code points (U+0000 to U+00FF)
    unsupported = [(pos, ch) for pos, ch in enumerate(text, start=1) if ord(ch) > 0xFF]
    if unsupported:
        listed = ", ".join(f"'{ch}' (character {pos})" for pos, ch in unsupported)
        verb = "isn't" if len(unsupported) == 1 else "aren't"
        _fail(1, f"{listed} {verb} supported. Only ISO-8859-1 (Latin-1) characters "
                 "can be encoded in byte mode.")
    logger.info("  Character set     : all characters are in ISO-8859-1, so byte mode is used")

    data = text.encode(CHARSET)
    logger.info("  Bytes (hex)       : %s", " ".join(f"{b:02X}" for b in data))

    if len(data) > MAX_BYTES:
        extra = len(data) - MAX_BYTES
        _fail(1, f"Text is {extra} character{'s' if extra > 1 else ''} too long "
                 f"({len(data)} entered, max {MAX_BYTES}).")
    logger.info("  Capacity          : %d of %d bytes used (Version 1, level L)",
                len(data), MAX_BYTES)
    return data


# --- Step 2: data encoding ----------------------------------------------------

def build_bit_string(data: bytes) -> str:
    """Build the 152-bit data string for a Version 1-L byte-mode QR code.

    Order: mode indicator, character count, data, terminator, zero bits up to
    a multiple of 8, then alternating pad bytes until there are 152 bits.
    """
    if len(data) > MAX_BYTES:
        raise EncodingError(f"{len(data)} bytes won't fit (max {MAX_BYTES}).")

    logger.info("STEP 2 - Data encoding")

    count = format(len(data), f"0{COUNT_BITS}b")
    data_bits = "".join(format(byte, "08b") for byte in data)
    bits = MODE_INDICATOR + count + data_bits
    logger.info("  Mode indicator    : %s (byte mode)", MODE_INDICATOR)
    logger.info("  Character count   : %s (%d, as %d bits)", count, len(data), COUNT_BITS)
    logger.info("  Data bits         : %s", _group(data_bits))
    logger.info("  Bits so far       : %d of %d", len(bits), TOTAL_DATA_BITS)

    # Up to four 0s, fewer if there isn't room
    terminator = "0" * min(MAX_TERMINATOR_BITS, TOTAL_DATA_BITS - len(bits))
    bits += terminator
    logger.info("  Terminator        : %s (%d bits)", terminator or "none", len(terminator))

    # Zero bits until the length is a multiple of 8
    byte_padding = "0" * (-len(bits) % 8)
    bits += byte_padding
    logger.info("  Pad to byte       : %d zero bits added", len(byte_padding))

    # Alternate 11101100 and 00010001 until the string is full
    pad_count = (TOTAL_DATA_BITS - len(bits)) // 8
    pad_bytes = "".join(islice(cycle(PAD_BYTES), pad_count))
    bits += pad_bytes
    logger.info("  Pad bytes         : %d added %s", pad_count,
                f"({_group(pad_bytes)})" if pad_bytes else "")

    logger.info("  Final bit string  : %d bits", len(bits))
    logger.info("    %s", _group(bits))
    return bits


def to_codewords(bits: str) -> list[int]:
    """Split a bit string into 8-bit codewords and return them as integers."""
    return [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]


# --- Entry point for the rest of the group --------------------------------------

def encode_text(text: str) -> EncodedData:
    """Run steps 1 and 2 on the user's text.

    Returns an EncodedData whose .codewords are the 19 data codewords for
    error correction. Raises EncodingError if the text can't be encoded;
    the steps completed before the failure have already been logged.
    """
    data = analyse_text(text)
    bits = build_bit_string(data)
    codewords = to_codewords(bits)
    logger.info("  Data codewords    : %s (%d codewords)", codewords, len(codewords))
    return EncodedData(text=text, data_bytes=data, bit_string=bits, codewords=codewords)


# --- Helpers ------------------------------------------------------------------

def _group(bits: str, size: int = 8) -> str:
    """Space a bit string into groups of 8 so it is easier to read in the logs."""
    return " ".join(bits[i:i + size] for i in range(0, len(bits), size))


def _fail(step: int, reason: str) -> NoReturn:
    """Log where encoding stopped, then raise EncodingError with the reason."""
    logger.error("  FAILED at step %d: %s", step, reason)
    raise EncodingError(reason)


# --- Run this file on its own to test it ----------------------------------------
#   python data_encoding.py          asks for text
#   python data_encoding.py --test   runs the five strings from the brief

def main() -> None:
    """Encode typed text (or the five demo strings with --test) and print the log."""
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    texts = DEMO_STRINGS if "--test" in sys.argv else (get_user_text(),)

    for number, text in enumerate(texts, start=1):
        print(f"\n========== String {number} ==========")
        try:
            result = encode_text(text)
        except EncodingError as err:
            print(f"Result: could not encode. {err}")
        else:
            print(f"Result: {len(result.codewords)} data codewords ready for error correction.")


if __name__ == "__main__":
    main()
