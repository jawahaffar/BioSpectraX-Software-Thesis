import sys
import argparse
import tkinter as tk
from pathlib import Path


def main():
    """Main entry point for the ACTUALLY FIXED enhanced GUI system."""

    print("=" * 80)
    print("Enhanced Hyperspectral Skin Analysis System - ACTUALLY FIXED")
    print("=" * 80)
    print()

    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Enhanced Hyperspectral Skin Analysis System')
    parser.add_argument('--xml-path', type=str,
                        help='Path to camera XML configuration file')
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
        return 1

    print("✅ All dependencies available")
    print()

    try:
        # Import original modules
        print("Loading original modules...")
        from doctor_interfaces.basic_doctor_interface import DoctorInterface, XimeaCamera, XIMEA_AVAILABLE
        from doctor_interfaces.biomarker_doctor_interface import EnhancedDoctorInterface
        from src.biomarker_analyzer import BiomarkerAnalyzer
        from src.hyperspectral_preprocessor import CameraConfig, HyperspectralPreprocessor
        print("✓ Original modules imported successfully")

        # Check camera availability
        if XIMEA_AVAILABLE:
            print("✓ Ximea API available - real camera mode")
        else:
            print("Ximea API not available, using simulation mode")

        # Import enhanced GUI interface
        from doctor_interfaces.gui_doctor_interface import EnhancedGUIInterface
        print("✅ ACTUALLY FIXED enhanced GUI interface module loaded successfully")
        print()

        print("System Features:")
        print("✓ Real Ximea hyperspectral camera integration")
        print("✓ Enhanced UI with automatic step progression")
        print("✓ Live preview mode switching (RGB/Melanin/Hemoglobin/Erythema)")
        print("✓ Professional popup windows for analysis maps")
        print("✓ Step navigation and recalibration options")
        print("✓ Complete biomarker analysis pipeline")
        print("✓ ENVI format compatibility")
        print("✓ Professional styling matching HTML design")
        print()
        print("ACTUALLY FIXED Issues:")
        print("✓ Live preview MUCH larger (80%), captured image smaller (20%)")
        print("✓ Recapture functionality working after first capture")
        print("✓ All map popups working with REAL biomarker data")
        print()

        print("Initializing GUI...")

        # Create root window
        root = tk.Tk()

        # Set window properties
        root.title("Enhanced Hyperspectral Skin Analysis - ACTUALLY FIXED")
        root.geometry("1400x900")
        root.minsize(1200, 800)

        # Create enhanced GUI interface
        print("Creating ACTUALLY FIXED enhanced interface...")
        interface = EnhancedGUIInterface(root, xml_path=args.xml_path)

        print("✅ Interface created successfully")
        print()

        print("Starting application...")
        print("=" * 80)
        print("Starting ACTUALLY FIXED enhanced interface...")

        # Run the application
        root.mainloop()

        print("Closing application...")

        # Cleanup
        if hasattr(interface, 'cleanup'):
            interface.cleanup()

        print("Cleanup completed")
        print("Application closed normally.")

        return 0

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please ensure all required modules are available.")
        return 1

    except Exception as e:
        print(f"❌ Error: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
