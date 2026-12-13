"""
gui.py
======
Stage 2 - PyQt6 interface for the QR code generator.   Run:  python gui.py

This is the ONLY file for the GUI. It does not modify data_encoding.py or main.py;
it imports from them:

    data_encoding.encode_text, EncodingError      steps 1+2   (Person 1, done)
    main.make_ec_codewords, make_final_message    steps 3+4   (Person 2, done)

Steps that are NOT written yet are imported in the "TEAMMATE PLACEHOLDERS" block below.
Until a teammate's function exists, Generate reports clearly what is still missing
instead of crashing. When their code is ready, nothing in this file needs changing
except (if their names differ) the import line in that block.

Data protection: all processing is local. The text is never written to disk,
logged or sent anywhere; the only file written is the PNG the user chooses to save.
"""

from __future__ import annotations

import logging
import re
import sys
import unicodedata

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                             QMainWindow, QMessageBox, QPushButton, QTabWidget,
                             QTextBrowser, QVBoxLayout, QWidget)

# --- Finished parts (imported, not copied) -------------------------------------
from data_encoding import EncodingError, encode_text
from main import make_ec_codewords, make_final_message

# =============================================================================
# TEAMMATE PLACEHOLDERS - parts of the QR generator that are not written yet.
# Each import is wrapped so the GUI still opens while the part is missing.
# To plug a part in: create the module/function with the name and contract
# below (or edit the import line to match their real module and function name).
# =============================================================================

# Step 5a - Person 3.  Module: grid_patterns.py
#   build_fixed_patterns() -> (grid, reserved)
#     grid:     21x21 numpy int array with finder/separator/timing/dark-module/format-area set
#     reserved: 21x21 numpy bool array, True for every cell data must NOT be written to
try:
    from grid_patterns import build_fixed_patterns
except ImportError:
    build_fixed_patterns = None

# Step 5b - Person 4.  Module: data_placement.py
#   place_data(grid, reserved, final_codewords) -> grid
#     writes the 208 bits (26 codewords) in the zigzag order, skipping reserved cells
try:
    from data_placement import place_data
except ImportError:
    place_data = None

# Steps 6+7 - Person 5.  Module: masking_format.py
#   apply_mask_and_format(grid, reserved) -> grid
#     applies mask 0 to data cells only, then writes the 15-bit format information
try:
    from masking_format import apply_mask_and_format
except ImportError:
    apply_mask_and_format = None

# Safety warnings are owned by this file (see check_input_warning below).

# The encoder and main.py log the user's text for the Stage 1 demo files.
# The GUI must never print it, so give those loggers a handler that discards it.
for _name in ("data_encoding", "main"):
    _log = logging.getLogger(_name)
    _log.addHandler(logging.NullHandler())
    _log.propagate = False


class QRInputError(ValueError):
    """The user's text can't be encoded. The message is plain English, safe to show."""


class PartsNotWrittenError(RuntimeError):
    """Raised when a teammate's stage is not available yet. Lists what is missing."""


# --------------------------------------------------------------- input safety
_LINK = re.compile(
    r"(https?://|ftp://|www\.)|\b[\w-]+\.(com|net|org|io|co|uk|ly|gl|me|app|dev|xyz|info|"
    r"ru|cn|tk|top|link|click|zip)\b",
    re.IGNORECASE,
)


def find_invalid_character(text: str):
    """Return (1-based position, character) of the first invisible control/format
    character (tab, newline, zero-width space...), or None.

    Blocked rather than silently removed, so the code always holds exactly what
    the user can see.
    """
    for pos, ch in enumerate(text, start=1):
        if unicodedata.category(ch) in ("Cc", "Cf"):
            return pos, ch
    return None


def check_input_warning(text: str) -> str | None:
    """Return a phishing / content warning if the text looks risky to share, else None."""
    warnings = []
    if _LINK.search(text):
        warnings.append(
            "This looks like a web link. Anyone who scans this code will be taken to it, "
            "so only share links you trust and have checked. Scammers use QR codes to "
            'send people to fake login or payment pages ("quishing").'
        )
    if text != text.strip():
        warnings.append("Your text starts or ends with a space; it is included in the code.")
    return " ".join(warnings) or None


# ------------------------------------------------------------ pipeline wiring
def generate_qr_grid(text: str) -> np.ndarray:
    """Text in, finished 21x21 grid out (1 = black, 0 = white).

    Raises QRInputError (fixable by the user) or PartsNotWrittenError (a teammate's
    stage is missing).
    """
    bad = find_invalid_character(text)
    if bad:
        pos, ch = bad
        raise QRInputError(f"Character {pos} is an invisible control character "
                           f"(code {ord(ch):#06x}) and isn't allowed. Remove it and try again.")
    try:
        encoded = encode_text(text)                                  # steps 1 + 2
    except EncodingError as err:
        raise QRInputError(str(err)) from err

    ec = make_ec_codewords(encoded.codewords)                        # step 3
    final_codewords = make_final_message(encoded.codewords, ec)      # step 4

    missing = [name for name, fn in (
        ("build_fixed_patterns (step 5a, Person 3)", build_fixed_patterns),
        ("place_data (step 5b, Person 4)", place_data),
        ("apply_mask_and_format (steps 6+7, Person 5)", apply_mask_and_format),
    ) if fn is None]
    if missing:
        raise PartsNotWrittenError(
            f"Steps 1-4 worked ({len(final_codewords)} codewords ready), but these parts "
            "are not written yet: " + "; ".join(missing) + ".")

    grid, reserved = build_fixed_patterns()                          # step 5a
    grid = place_data(grid, reserved, final_codewords)               # step 5b
    return apply_mask_and_format(grid, reserved)                     # steps 6 + 7


MAX_BYTES = 17
QUIET_ZONE = 4   # white border in modules (the QR standard requires at least 4)

PRIVACY_NOTICE = ("Privacy: everything is processed on this computer. Your text is not stored, "
                  "logged or sent anywhere. Only scan QR codes from sources you trust.")

INFORMATION_HTML = """
<h2>How this QR code generator works</h2>

<h3>How to use it</h3>
<ol>
<li>Type up to 17 characters in the text box (letters, numbers and symbols from the
Latin-1 set, such as <i>known</i> or <i>~&iexcl;256_-_aA&amp;&ntilde;</i>).</li>
<li>Press <b>Generate</b> (or Enter). The QR code appears on screen.</li>
<li>Press <b>Save as PNG</b> to keep it, or <b>Clear</b> to remove the text and the code.</li>
<li>Scan the screen with a phone camera or QR app. Keep the white border around the code.</li>
</ol>

<h3>How the information is modelled</h3>
<p>Your text is converted to bytes using ISO-8859-1, the QR default for byte mode. The bytes
are packed into 19 data codewords: a mode indicator (0100), an 8-bit character count, the
data, a terminator, and alternating pad bytes. Seven Reed-Solomon error-correction codewords
(level L, made with the <code>reedsolo</code> library) are added, giving 26 codewords. These
are placed in a 21&times;21 numpy array in the standard zigzag order around the finder, timing
and format patterns, mask pattern 0 is applied, and the format information is added.
In the array 1 means a black module and 0 a white one. Matplotlib draws that array as square
black and white modules with a 4-module white border.</p>

<h3>How your input is managed (sanitisation and error handling)</h3>
<ul>
<li><b>Empty input</b> is refused with a message.</li>
<li><b>Unsupported characters</b> (anything outside ISO-8859-1, such as &alpha;) are refused and the
message names the character and its position.</li>
<li><b>Too much text</b> (over 17 bytes) is refused and the message says how many characters
to remove. A live counter under the text box shows your usage.</li>
<li><b>Invisible control characters</b> (tabs, line breaks, zero-width characters) are refused
rather than silently removed, so the code always holds exactly what you can see.</li>
<li>Text is never run as a command, opened as a file or used to build a file name.
It is only turned into bytes and into black and white squares.</li>
<li>If anything fails, the previous QR code stays on screen and a red message explains why.
Saving handles cancelled dialogs, invalid names and write errors without crashing.</li>
</ul>

<h3>How data integrity is ensured</h3>
<ul>
<li>Reed-Solomon error correction lets scanners recover the message even if part of the code
is damaged or dirty.</li>
<li>The 15-bit format information is calculated from the error-correction level and mask
pattern, with its own error-correcting code, and written in both places the standard requires.</li>
<li>The size is checked against the Version 1-L limit (17 bytes) before encoding begins.</li>
</ul>

<h3>Data protection</h3>
<ul>
<li>All processing happens locally. There are no network connections, accounts, cookies or
analytics.</li>
<li>Your text is held in memory only while the program is open. It is not saved, logged or
sent. The only file created is the PNG you choose to save, at the place you choose.</li>
<li>A QR code is not encrypted: anyone who can see or scan it can read the text. Do not put
passwords, bank details or other private information in one.</li>
</ul>

<h3>Risks and phishing</h3>
<ul>
<li><b>&quot;Quishing&quot;:</b> scammers put QR codes on posters, parking meters, emails and
fake letters that lead to fake login or payment pages. A QR code hides its destination until
it is scanned.</li>
<li>Before you scan: check the source is genuine, that a sticker has not been placed over
another code, and read the link your phone shows before opening it.</li>
<li>Never enter passwords or card details on a page you reached from an unexpected code.</li>
<li>If you create a code containing a web link, only use links you trust and tell people where
it goes. This app shows a warning whenever your text looks like a link.</li>
</ul>
"""


# --------------------------------------------------------------------- rendering
def draw_qr(ax, grid: np.ndarray) -> None:
    """Draw the grid: 1 = black, 0 = white, square modules, no axes, white 4-module border."""
    padded = np.pad(grid, QUIET_ZONE, constant_values=0)
    ax.clear()
    ax.imshow(padded, cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
    ax.set_axis_off()


def save_png(grid: np.ndarray, path: str) -> None:
    """Write the QR code to a PNG file at `path` (raises OSError/ValueError on failure)."""
    fig = Figure(figsize=(4, 4), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    draw_qr(ax, grid)
    fig.savefig(path, format="png", dpi=300, facecolor="white")


# --------------------------------------------------------------------------- app
class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("QR Code Generator")
        self.resize(480, 720)
        self.grid_data: np.ndarray | None = None   # last successfully generated grid

        tabs = QTabWidget()
        tabs.addTab(self._build_generator_tab(), "Generator")
        tabs.addTab(self._build_information_tab(), "Information")
        self.setCentralWidget(tabs)

    # ---- layout ----
    def _build_generator_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        intro = QLabel("Type text or a short link (up to 17 characters), then press Generate.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        row = QHBoxLayout()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Text to encode")
        self.entry.setAccessibleName("Text to encode")
        self.entry.textChanged.connect(self.on_text_changed)
        self.entry.returnPressed.connect(self.on_generate)
        self.generate_btn = QPushButton("Generate")
        self.generate_btn.clicked.connect(self.on_generate)
        row.addWidget(self.entry)
        row.addWidget(self.generate_btn)
        layout.addLayout(row)

        self.counter = QLabel(f"0 / {MAX_BYTES} characters")
        layout.addWidget(self.counter)

        self.fig = Figure(figsize=(4, 4), facecolor="white")
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_axis_off()
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMinimumSize(300, 300)
        layout.addWidget(self.canvas, stretch=1)

        buttons = QHBoxLayout()
        self.save_btn = QPushButton("Save as PNG")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.on_save)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.on_clear)
        buttons.addWidget(self.save_btn)
        buttons.addWidget(self.clear_btn)
        layout.addLayout(buttons)

        self.status = QLabel("Ready.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.warning = QLabel()
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet("background:#fef3c7; color:#78350f; border:1px solid #f59e0b;"
                                   "border-radius:4px; padding:6px;")
        self.warning.hide()
        layout.addWidget(self.warning)

        privacy = QLabel(PRIVACY_NOTICE)
        privacy.setWordWrap(True)
        privacy.setStyleSheet("color:#4b5563; font-size:11px;")
        layout.addWidget(privacy)
        return page

    def _build_information_tab(self) -> QWidget:
        browser = QTextBrowser()
        browser.setHtml(INFORMATION_HTML)
        return browser

    # ---- helpers ----
    def set_status(self, message: str, error: bool = False) -> None:
        self.status.setStyleSheet("color:#b91c1c; font-weight:bold;" if error else "")
        self.status.setText(message)

    def show_warning(self, message: str | None) -> None:
        self.warning.setText("\u26a0 " + message if message else "")
        self.warning.setVisible(bool(message))

    # ---- events ----
    def on_text_changed(self, text: str) -> None:
        over = len(text) > MAX_BYTES
        self.counter.setStyleSheet("color:#b91c1c;" if over else "")
        self.counter.setText(f"{len(text)} / {MAX_BYTES} characters")
        self.show_warning(check_input_warning(text))   # warn while typing, before sharing

    def on_generate(self) -> None:
        text = self.entry.text()
        try:
            grid = generate_qr_grid(text)
        except QRInputError as err:
            self.set_status(str(err), error=True)   # keep the previous QR on screen
            return
        except PartsNotWrittenError as err:         # teammates' stages not plugged in yet
            self.set_status(str(err))
            return
        except Exception as err:                    # unexpected bug: never crash the window
            self.set_status(f"Something went wrong while generating the code: {err}", error=True)
            return

        self.grid_data = grid
        draw_qr(self.ax, grid)
        self.canvas.draw()
        self.save_btn.setEnabled(True)
        self.set_status("QR code generated. Hold a phone camera up to the screen to scan it.")

    def on_save(self) -> None:
        if self.grid_data is None:
            self.set_status("Generate a QR code first.", error=True)
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save QR code", "qrcode.png",
                                              "PNG image (*.png)")
        if not path:                                 # dialog cancelled
            self.set_status("Save cancelled.")
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        try:
            save_png(self.grid_data, path)
        except (OSError, ValueError) as err:
            self.set_status(f"Couldn't save the file: {err}", error=True)
            QMessageBox.warning(self, "Save failed", f"Couldn't save the file:\n{err}")
            return
        self.set_status(f"Saved to {path}")

    def on_clear(self) -> None:
        self.entry.clear()
        self.ax.clear()
        self.ax.set_axis_off()
        self.canvas.draw()
        self.grid_data = None
        self.save_btn.setEnabled(False)
        self.set_status("Cleared.")
        self.entry.setFocus()


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
