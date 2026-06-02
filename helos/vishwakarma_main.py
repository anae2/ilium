# -*- coding: utf-8 -*-
"""
Vishwakarma Architect Launcher — Fix for Windows Unicode console
"""
import sys
import os

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Now import and run the actual launcher
from vishwakarma_launcher import main

if __name__ == "__main__":
    main()
