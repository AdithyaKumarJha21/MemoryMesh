"""Report the active project runtime without changing it."""
from __future__ import annotations

import platform
import shutil
import sys

print(f"Python executable: {sys.executable}")
print(f"Python version: {sys.version.splitlines()[0]}")
print(f"Architecture: {platform.architecture()[0]}")
print(f"Node executable: {shutil.which('node') or 'not found'}")
