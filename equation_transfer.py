import os
import json
from datetime import datetime


class EquationTransfer:
    """Handle equation transfer from researcher to doctor"""

    def __init__(self):
        self.equations_dir = os.path.join(
            os.path.dirname(__file__), "shared_equations")
        os.makedirs(self.equations_dir, exist_ok=True)

    def convert_researcher_to_doctor_bands(self, equation):
        """
        Convert researcher band notation (B1-B16) to doctor band notation (B0-B15)

        Researcher interface uses 1-based indexing: B1, B2, ..., B16
        Doctor interface uses 0-based indexing: B0, B1, ..., B15

        This method converts B1→B0, B2→B1, ..., B16→B15
        """
        import re

        # Use regex to find all band references and replace them with placeholders first
        # This prevents cascading replacements (e.g., B16→B15, then B15→B14)

        def replace_band(match):
            band_num = int(match.group(1))  # Extract the number from B{number}
            new_band_num = band_num - 1     # Convert to 0-based indexing
            return f"BAND_PLACEHOLDER_{new_band_num}"

        # Find all B{number} patterns and replace with placeholders
        pattern = r'B(\d+)'
        equation_with_placeholders = re.sub(pattern, replace_band, equation)

        # Replace placeholders with final band notation
        final_equation = equation_with_placeholders
        for i in range(16):  # 0 to 15
            placeholder = f"BAND_PLACEHOLDER_{i}"
            final_band = f"B{i}"
            final_equation = final_equation.replace(placeholder, final_band)

        return final_equation

    def save_equation_for_doctor(self, equation, equation_name, description="", researcher_notes="", colormap="viridis"):
        """Save equation and colormap for doctor use"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        equation_id = f"{equation_name.replace(' ', '_')}_{timestamp}"

        # Convert researcher band notation (B1-B16) to doctor notation (B0-B15)
        converted_equation = self.convert_researcher_to_doctor_bands(equation)

        # Create equation package with colormap
        package = {
            "equation_id": equation_id,
            "equation_name": equation_name,
            "equation": converted_equation,  # Use converted equation
            "original_equation": equation,   # Keep original for reference
            "description": description,
            "researcher_notes": researcher_notes,
            "colormap": colormap,
            "timestamp": timestamp,
            "status": "available",
            "created_by": "researcher",
            # Flag indicating conversion was applied
            "band_conversion": "researcher_to_doctor"
        }

        # Save equation file
        equation_file = os.path.join(self.equations_dir, f"{equation_id}.json")
        with open(equation_file, 'w') as f:
            json.dump(package, f, indent=2)

        return equation_file, equation_id

    def get_available_equations(self):
        """Get list of equations available for doctor use"""
        equations = []
        try:
            if not os.path.exists(self.equations_dir):
                return equations

            for filename in os.listdir(self.equations_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.equations_dir, filename)
                    with open(filepath, 'r') as f:
                        data = json.load(f)

                    if data.get('status') == 'available':
                        equations.append(data)
        except Exception as e:
            print(f"Error loading equations: {e}")

        return sorted(equations, key=lambda x: x['timestamp'], reverse=True)

    def mark_equation_used(self, equation_id):
        """Mark equation as used by doctor"""
        try:
            filepath = os.path.join(self.equations_dir, f"{equation_id}.json")
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    data = json.load(f)

                data['last_used'] = datetime.now().isoformat()
                data['usage_count'] = data.get('usage_count', 0) + 1

                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)

                return True
        except Exception as e:
            print(f"Error marking equation as used: {e}")

        return False
