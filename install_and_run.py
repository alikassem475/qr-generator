"""Installs the packages in requirements.txt and then opens the QR generator.

Run it with the run button in VS Code, or with: python install_and_run.py
"""

import os
import subprocess
import sys

folder = os.path.dirname(os.path.abspath(__file__))
requirements = os.path.join(folder, "requirements.txt")
install = [sys.executable, "-m", "pip", "install", "-r", requirements]

print("Installing packages for", sys.executable)
try:
    subprocess.check_call(install)
except subprocess.CalledProcessError:
    # if a normal install isn't allowed (e.g. no admin rights), install just for this user
    print("That didn't work, trying again with --user")
    subprocess.check_call(install + ["--user"])

os.chdir(folder)
sys.path.insert(0, folder)
import gui  # noqa: E402  (has to come after the packages are installed)

print("Opening the QR Code Generator...")
gui.main()
