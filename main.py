"""
Imate — Image Privacy Tool
Entry point for the desktop application.

Usage:
    python main.py

Launches the GUI application for image metadata removal,
face anonymization, and privacy analysis.
"""

import sys
import os

# Ensure the project root is in the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def main():
    """Launch the Imate application."""
    # Import here to avoid circular imports
    from gui.app import ImateApp

    print("🛡️ Imate — Image Privacy Tool")
    print("Starting application...")

    app = ImateApp()
    app.mainloop()


if __name__ == "__main__":
    main()
