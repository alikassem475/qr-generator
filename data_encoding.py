"""Steps 1 and 2 of the QR code: data analysis and data encoding.

Takes the user's text, checks it can fit in a Version 1-L QR code in byte mode,
and turns it into the 19 data codewords that the error correction step needs.
Every step is logged so main.py can put it in the demo files.

I followed Thonky's QR code tutorial for these steps:
https://www.thonky.com/qr-code-tutorial/data-analysis
https://www.thonky.com/qr-code-tutorial/data-encoding
The 17 byte limit and the 19 codewords come from Thonky's tables:
https://www.thonky.com/qr-code-tutorial/character-capacities
https://www.thonky.com/qr-code-tutorial/error-correction-table
"""

import logging
import sys
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Version 1, error correction level L, byte mode
MODE_BYTE = "0100"
MAX_BYTES = 17                         # most a 1-L code can hold in byte mode
DATA_CODEWORDS = 19                    # 19 codewords = 152 bits
PAD_BYTES = ["11101100", "00010001"]   # 236 and 17, used one after the other

# the five strings we have to demo (from the brief)
DEMO_STRINGS = [
    "known",
    "We've succeeded!",
    "~¡256_-_aA&ñ",
    "From α to ɷ...",
    "Sugarplum_Fairy_Nightmare",
]


class EncodingError(ValueError):
    """Raised when the text can't be encoded. The message gets shown to the user."""


@dataclass
class EncodedData:
    """Everything steps 1 and 2 produce, kept together."""
    text: str
    data_bytes: bytes
    bit_string: str
    codewords: list


def get_user_text():
    """Ask the user to type the text at the command line."""
    return input("Enter text to encode: ")


def check_text(text):
    """Step 1: check the text can be encoded and return it as bytes.

    Byte mode uses ISO-8859-1 by default, which is the same as the first 256
    unicode characters, so any character with ord() above 255 can't be used.
    """
    logger.info("STEP 1 - Data analysis")
    logger.info("Input text: %r (%d characters)", text, len(text))

    if text == "":
        fail("No text entered. Type something to encode.")

    bad_chars = []
    for position, char in enumerate(text, start=1):
        if ord(char) > 255:
            bad_chars.append(f"'{char}' (character {position})")
    if bad_chars:
        verb = "isn't" if len(bad_chars) == 1 else "aren't"
        fail(f"{', '.join(bad_chars)} {verb} supported. Only ISO-8859-1 (Latin-1) "
             "characters can be encoded in byte mode.")
    logger.info("All the characters are in ISO-8859-1 so byte mode is used")

    data = text.encode("iso-8859-1")
    logger.info("Bytes (hex): %s", data.hex(" ").upper())

    if len(data) > MAX_BYTES:
        extra = len(data) - MAX_BYTES
        plural = "" if extra == 1 else "s"
        fail(f"Text is {extra} character{plural} too long ({len(data)} entered, max {MAX_BYTES}).")
    logger.info("Uses %d of the %d bytes a 1-L code can hold", len(data), MAX_BYTES)
    return data


def build_bits(data):
    """Step 2: build the 152-bit string that becomes the 19 data codewords.

    Order is: mode (4 bits), character count (8 bits), the data itself,
    the terminator, 0s up to a multiple of 8, then pad bytes until it's full.
    """
    if len(data) > MAX_BYTES:
        raise EncodingError(f"{len(data)} bytes won't fit, the max is {MAX_BYTES}.")
    logger.info("STEP 2 - Data encoding")
    total_bits = DATA_CODEWORDS * 8

    count = format(len(data), "08b")
    data_bits = "".join(format(byte, "08b") for byte in data)
    bits = MODE_BYTE + count + data_bits
    logger.info("Mode indicator: %s (byte mode)", MODE_BYTE)
    logger.info("Character count: %s (%d)", count, len(data))
    logger.info("Data: %s", split_into_bytes(data_bits))
    logger.info("Bits so far: %d out of %d", len(bits), total_bits)

    # the terminator is up to four 0s, fewer if there isn't room
    terminator = "0" * min(4, total_bits - len(bits))
    bits += terminator
    logger.info("Terminator: %d zeros", len(terminator))

    # add 0s until the length is a multiple of 8
    extra_zeros = (8 - len(bits) % 8) % 8
    bits += "0" * extra_zeros
    logger.info("Zeros added to make it a multiple of 8: %d", extra_zeros)

    # then keep adding 236 and 17 until there are 19 codewords
    pad_count = 0
    while len(bits) < total_bits:
        bits += PAD_BYTES[pad_count % 2]
        pad_count += 1
    logger.info("Pad bytes added: %d", pad_count)
    logger.info("Final bit string (%d bits): %s", len(bits), split_into_bytes(bits))
    return bits


def to_codewords(bits):
    """Cut the bit string into 8-bit codewords and turn them into numbers."""
    return [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]


def encode_text(text):
    """Run steps 1 and 2 on the text.

    Returns an EncodedData whose codewords go to the error correction step.
    Raises EncodingError if the text can't be encoded, after logging how far it got.
    """
    data = check_text(text)
    bits = build_bits(data)
    codewords = to_codewords(bits)
    logger.info("Data codewords: %s", codewords)
    return EncodedData(text, data, bits, codewords)


def split_into_bytes(bits):
    """Put a space every 8 bits so the logs are easier to read."""
    return " ".join(bits[i:i + 8] for i in range(0, len(bits), 8))


def fail(reason):
    """Log where encoding stopped and raise the error."""
    logger.error("FAILED at step 1: %s", reason)
    raise EncodingError(reason)


if __name__ == "__main__":
    # python data_encoding.py          to type your own text
    # python data_encoding.py --test   to run the five strings from the brief
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    if "--test" in sys.argv:
        texts = DEMO_STRINGS
    else:
        texts = [get_user_text()]

    for text in texts:
        print()
        try:
            result = encode_text(text)
            print(f"Done: {len(result.codewords)} codewords ready for error correction")
        except EncodingError as e:
            print("Could not encode:", e)
