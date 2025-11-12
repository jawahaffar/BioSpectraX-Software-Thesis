#!/usr/bin/env python3
"""
Researcher Interface Launcher - Hyperspectral Skin Analysis System

This launcher starts the researcher interface for research-oriented tools and workflows.

Usage:
    python main_launchers/launch_researcher.py [--xml-path PATH] [--debug]
"""

import sys
import os
import argparse
import tkinter as tk


def main():
    """Main function to launch the researcher interface."""

    print("=" * 80)
    print("Hyperspectral Skin Analysis System - Researcher Interface")
    print("=" * 80)
    print()

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Launch Researcher Interface')
    parser.add_argument('--xml-path', type=str,
                        help='Path to camera XML configuration file')
    parser.add_argument('--debug', action='store_true',
                        help='Enable debug mode')
    args = parser.parse_args()

    # Set up paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Go up one level to the main project directory
    parent_dir = os.path.dirname(script_dir)
    sys.path.insert(0, parent_dir)

    print("Checking dependencies...")

    # Check required dependencies
    required_modules = [
        'tkinter', 'numpy', 'matplotlib', 'PIL', 'cv2'
    ]

    missing_modules = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(module)

    if missing_modules:
        print(f"❌ Missing required modules: {', '.join(missing_modules)}")
        print("Please install missing dependencies and try again.")
        print("Example: pip install opencv-python pillow matplotlib numpy")
        return 1

    print("✅ All dependencies found.")
    print()

    # Create main window
    root = tk.Tk()

    try:
        print("Loading researcher interface...")
        from researcher_interfaces.researcher_interface import ResearcherInterface

        # Create and start the researcher interface
        app = ResearcherInterface(root, args.xml_path)
        print("✅ Researcher interface loaded successfully")
        print()
        print("Interface ready. Close the window to exit.")
        print("=" * 80)

        # Start the GUI event loop
        root.mainloop()

    except ImportError as e:
        print(f"❌ Error importing researcher interface: {e}")
        print("Please check that all modules are properly installed.")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1
    except Exception as e:
        print(f"❌ Error launching researcher interface: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1

    print("Researcher interface closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
