#!/usr/bin/env python3
"""
Main System Launcher for Hyperspectral Analysis System

This is the primary entry point for the entire system.
It starts with the role-based login interface and provides
access to all system components based on user authentication.

Usage:
    python launch_main_system.py [--debug]
    
Features:
- Role-based authentication (Doctor, Researcher, Programmer)
- Admin privileges for programmers
- Automatic interface launching based on role
- Secure access control
"""

import sys
import argparse
import tkinter as tk
from pathlib import Path


def main():
    """Main entry point for the Hyperspectral Analysis System."""

    print("=" * 70)
    print("Hyperspectral Analysis System - Main Launcher")
    print("=" * 70)
    print()

    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Hyperspectral Analysis System')
    parser.add_argument('--debug', action='store_true',
                        help='Enable debug mode')
    parser.add_argument('--version', action='version',
                        version='Hyperspectral Analysis System v1.0')
    args = parser.parse_args()

    # Set up paths
    script_dir = Path(__file__).parent.absolute()
    parent_dir = script_dir.parent  # Go up one level to the main project directory

    # Add parent directory to Python path
    sys.path.insert(0, str(parent_dir))

    print("Initializing system...")
    print(f"Project directory: {parent_dir}")
    print()

    # Check required dependencies
    print("Checking system dependencies...")
    required_modules = [
        'tkinter', 'subprocess', 'pathlib', 'os', 'sys'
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

    print("✅ All system dependencies available")
    print()

    # Check project structure
    print("Verifying project structure...")
    required_dirs = [
        'main_launchers',
        'doctor_interfaces',
        'researcher_interfaces',
        'login_interfaces'
    ]

    missing_dirs = []
    for dir_name in required_dirs:
        dir_path = parent_dir / dir_name
        if not dir_path.exists():
            missing_dirs.append(dir_name)

    if missing_dirs:
        print(f"Missing directories: {', '.join(missing_dirs)}")
        print("Some features may not be available.")
    else:
        print("Project structure verified")

    print()

    try:
        # Import the login interface
        print("Loading authentication system...")
        from login_interfaces.login_interface import LoginInterface
        print("Authentication system loaded successfully")

        print()
        print("System Features:")
        print("Role-based authentication (Doctor, Researcher, Programmer)")
        print("Admin privileges for programmers")
        print("Secure access control")
        print("Automatic interface launching")
        print("Professional login interface")
        print()

        print("Available Roles:")
        print(" Doctor - Access to medical analysis interface")
        print("Researcher - Access to research tools and data")
        print("Programmer - Access to code navigator and admin tools")
        print()

        print("Starting authentication system...")

        # Create root window
        root = tk.Tk()

        # Set application icon (if available)
        try:
            # You can add an icon file here later
            # root.iconbitmap('icon.ico')
            pass
        except:
            pass

        # Create login interface
        print("Creating login interface...")
        login_app = LoginInterface(root)

        print("Login interface created successfully")
        print()

        print("System ready - Please log in to continue")
        print("=" * 70)

        # Run the application
        root.mainloop()

        print("System shutdown complete.")
        return 0

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure the login_interfaces package is available.")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1

    except Exception as e:
        print(f"❌ System error: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
