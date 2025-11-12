import sys
import os
import argparse
import tkinter as tk
from pathlib import Path


def main():
    """Main entry point for the Code Navigator."""

    print("=" * 60)
    print("Code Navigator - Hyperspectral Analysis Project")
    print("=" * 60)
    print()

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Code Navigator Interface')
    parser.add_argument('--debug', action='store_true',
                        help='Enable debug mode')
    args = parser.parse_args()

    # Set up paths
    script_dir = Path(__file__).parent.absolute()
    parent_dir = script_dir.parent  # Go up one level to the main project directory

    # Add parent directory to Python path
    sys.path.insert(0, str(parent_dir))

    print("Checking dependencies...")

    # Check required dependencies
    required_modules = [
        'tkinter', 'ast', 'subprocess'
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
        return 1

    print("✅ All dependencies available")
    print()

    try:
        # Import the code navigator interface
        print("Loading Code Navigator interface...")
        from programmer_interfaces.code_navigator_interface import CodeNavigatorInterface
        print("✓ Code Navigator interface loaded successfully")

        print()
        print("Interface Features:")
        print("✓ Enhanced file tree with classes and functions")
        print("✓ Syntax highlighting for Python code")
        print("✓ Search functionality across all files")
        print("✓ Jump to specific line numbers")
        print("✓ Quick launcher buttons for other interfaces")
        print("✓ Smart project root detection")
        print()

        print("Initializing interface...")

        # Create root window
        root = tk.Tk()

        # Set window properties
        root.title("Code Navigator - Hyperspectral Analysis")
        root.geometry("1400x900")
        root.minsize(1200, 800)

        # Create code navigator interface
        print("Creating Code Navigator interface...")
        interface = CodeNavigatorInterface(root, project_path=str(parent_dir))

        print("✅ Interface created successfully")
        print()

        print("Starting Code Navigator...")
        print("=" * 60)

        # Run the application
        root.mainloop()

        print("Closing Code Navigator...")
        print("Application closed normally.")

        return 0

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure the programmer_interfaces package is available.")
        return 1

    except Exception as e:
        print(f"❌ Error: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
