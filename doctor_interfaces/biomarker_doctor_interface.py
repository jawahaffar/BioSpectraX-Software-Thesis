from src.biomarker_analyzer import BiomarkerAnalyzer
from doctor_interfaces.basic_doctor_interface import DoctorInterface
from PIL import ImageTk
import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use Agg backend for non-interactive plotting


class EnhancedDoctorInterface(DoctorInterface):
    """Enhanced Doctor Interface with Biomarker Analysis and Pixel Hover."""

    def __init__(self, root, xml_path=None):
        """
        Initialize the enhanced doctor interface.

        Args:
            root (tk.Tk): Root window.
            xml_path (str, optional): Path to camera XML configuration file.
        """
        # Initialize the base class
        super().__init__(root, xml_path)

        # Update window title
        self.root.title("Enhanced Skin Analysis with Biomarker Mapping")

        # Create biomarker analyzer
        self.biomarker_analyzer = BiomarkerAnalyzer()

        # Additional instance variables for biomarker analysis
        self.melanin_map = None
        self.hemoglobin_map = None
        self.redness_map = None
        self.current_post_capture_view = "rgb"  # Post-capture view mode

        # Pixel hover variables
        self.current_displayed_map = None  # The currently displayed map for hover
        self.hover_label = None

        # Create directory for biomarker maps
        self.biomarker_dir = os.path.join(self.base_dir, "biomarker_maps")
        os.makedirs(self.biomarker_dir, exist_ok=True)

        # Add biomarker analysis controls to the GUI
        self.add_post_capture_controls()

        # Add custom equation controls
        self.add_custom_equation_controls()

        # Add pixel hover functionality
        self.setup_pixel_hover()

    def add_post_capture_controls(self):
        """Add post-capture biomarker analysis controls to the GUI."""
        # Find the right frame (control panel)
        main_frame = self.root.nametowidget(self.root.winfo_children()[0])
        # Right frame is the control panel
        right_frame = main_frame.winfo_children()[1]

        # Add post-capture biomarker controls
        post_capture_frame = ttk.LabelFrame(
            right_frame, text="Post-Capture Analysis")
        post_capture_frame.pack(fill=tk.X, padx=5, pady=5)

        # Post-capture view mode selection
        self.post_capture_mode_var = tk.StringVar(value="rgb")

        ttk.Label(post_capture_frame, text="View Mode:").grid(
            row=0, column=0, padx=5, pady=2, sticky="w")

        self.rgb_post_radio = ttk.Radiobutton(post_capture_frame, text="RGB",
                                              variable=self.post_capture_mode_var,
                                              value="rgb", command=self.on_post_capture_mode_change)
        self.rgb_post_radio.grid(row=1, column=0, padx=5, pady=2, sticky="w")

        self.hemoglobin_post_radio = ttk.Radiobutton(post_capture_frame, text="Hemoglobin",
                                                     variable=self.post_capture_mode_var,
                                                     value="hemoglobin", command=self.on_post_capture_mode_change)
        self.hemoglobin_post_radio.grid(
            row=2, column=0, padx=5, pady=2, sticky="w")

        self.melanin_post_radio = ttk.Radiobutton(post_capture_frame, text="Melanin",
                                                  variable=self.post_capture_mode_var,
                                                  value="melanin", command=self.on_post_capture_mode_change)
        self.melanin_post_radio.grid(
            row=3, column=0, padx=5, pady=2, sticky="w")

        self.erythema_post_radio = ttk.Radiobutton(post_capture_frame, text="Erythema",
                                                   variable=self.post_capture_mode_var,
                                                   value="erythema", command=self.on_post_capture_mode_change)
        self.erythema_post_radio.grid(
            row=4, column=0, padx=5, pady=2, sticky="w")

        # Generate biomarker maps button
        ttk.Button(post_capture_frame, text="Generate Biomarker Maps",
                   command=self.generate_all_biomarker_maps).grid(row=5, column=0, padx=5, pady=5, sticky="ew")

        # Back to live preview button
        ttk.Button(post_capture_frame, text="Back to Live Preview",
                   command=self.back_to_live_preview).grid(row=6, column=0, padx=5, pady=5, sticky="ew")

        # Initially disable post-capture controls
        self.update_post_capture_controls_state(False)

    def setup_pixel_hover(self):
        """Setup pixel hover functionality for the analysis canvas."""
        # Bind mouse motion to the analysis canvas
        self.analysis_canvas.bind("<Motion>", self.on_mouse_motion)
        self.analysis_canvas.bind("<Leave>", self.on_mouse_leave)

        # Create hover label
        self.hover_label = tk.Label(self.root, text="", bg="yellow", fg="black",
                                    font=("Arial", 10), relief=tk.SOLID, borderwidth=1)

    def on_mouse_motion(self, event):
        """Handle mouse motion over analysis canvas for pixel hover."""
        if self.current_displayed_map is None:
            return

        # Get canvas dimensions
        canvas_width = self.analysis_canvas.winfo_width()
        canvas_height = self.analysis_canvas.winfo_height()

        # Get mouse position relative to canvas
        x, y = event.x, event.y

        # Get the displayed image dimensions
        map_height, map_width = self.current_displayed_map.shape[:2]

        # Calculate the actual pixel coordinates in the map
        # Account for image scaling and centering
        if canvas_width > 1 and canvas_height > 1:
            # Calculate scale factor (same as in _display_image_on_canvas)
            scale = min(canvas_width / map_width, canvas_height / map_height)
            new_width = int(map_width * scale)
            new_height = int(map_height * scale)

            # Calculate offset for centering
            x_offset = (canvas_width - new_width) // 2
            y_offset = (canvas_height - new_height) // 2

            # Check if mouse is within the image bounds
            if (x >= x_offset and x < x_offset + new_width and
                    y >= y_offset and y < y_offset + new_height):

                # Convert to image coordinates
                img_x = int((x - x_offset) / scale)
                img_y = int((y - y_offset) / scale)

                # Ensure coordinates are within bounds
                if (0 <= img_x < map_width and 0 <= img_y < map_height):
                    # Get pixel intensity
                    if len(self.current_displayed_map.shape) == 2:
                        # Grayscale map
                        intensity = self.current_displayed_map[img_y, img_x]
                    else:
                        # RGB map - use average of RGB values
                        intensity = np.mean(
                            self.current_displayed_map[img_y, img_x])

                    # Show hover label
                    self.show_hover_label(
                        event.x_root, event.y_root, f"{intensity:.3f}")
                    return

        # Hide hover label if not over image
        self.hide_hover_label()

    def on_mouse_leave(self, event):
        """Handle mouse leaving the analysis canvas."""
        self.hide_hover_label()

    def show_hover_label(self, x, y, text):
        """Show hover label with pixel intensity."""
        self.hover_label.config(text=text)
        self.hover_label.place(
            x=x-self.root.winfo_rootx()+10, y=y-self.root.winfo_rooty()-20)

    def hide_hover_label(self):
        """Hide hover label."""
        self.hover_label.place_forget()

    def update_post_capture_controls_state(self, enabled):
        """Update the state of post-capture controls."""
        state = "normal" if enabled else "disabled"
        self.hemoglobin_post_radio.configure(state=state)
        self.melanin_post_radio.configure(state=state)
        self.erythema_post_radio.configure(state=state)

    def on_post_capture_mode_change(self):
        """Handle post-capture mode change."""
        new_mode = self.post_capture_mode_var.get()
        self.current_post_capture_view = new_mode
        self.update_status(f"Switched to {new_mode} post-capture view")

        # Update display
        self.update_post_capture_display()

    def update_post_capture_display(self):
        """Update the post-capture display based on current mode."""
        if self.current_post_capture_view == "rgb" and self.rgb_image_display is not None:
            self.queue.put(lambda: self._display_image_on_canvas(
                self.rgb_image_display, self.analysis_canvas))
            self.current_displayed_map = None  # No hover for RGB
        elif self.current_post_capture_view == "hemoglobin" and self.hemoglobin_map is not None:
            self.display_biomarker_map(self.hemoglobin_map, "plasma")
        elif self.current_post_capture_view == "melanin" and self.melanin_map is not None:
            self.display_biomarker_map(self.melanin_map, "magma")
        elif self.current_post_capture_view == "erythema" and self.redness_map is not None:
            self.display_biomarker_map(self.redness_map, "Reds")
        else:
            # Map not available, show message
            self.queue.put(lambda: self._display_message_on_canvas(
                f"{self.current_post_capture_view.title()} map not available. Generate biomarker maps first.",
                self.analysis_canvas
            ))
            self.current_displayed_map = None

    def display_biomarker_map(self, biomarker_map, colormap_name):
        """Display a biomarker map with the specified colormap."""
        try:
            # Use simple colormap application for all biomarkers (same as live preview)
            colored_image = self._apply_colormap(biomarker_map, colormap_name)
            display_image = (colored_image * 255).astype(np.uint8)

            # Store the original map for hover functionality
            self.current_displayed_map = biomarker_map

            # Display the image
            self.queue.put(lambda: self._display_image_on_canvas(
                display_image, self.analysis_canvas))

        except Exception as e:
            print(f"Error displaying biomarker map: {e}")
            self.current_displayed_map = None

    def _display_message_on_canvas(self, message, canvas):
        """Display a text message on the canvas."""
        if not canvas.winfo_exists():
            return
        canvas.delete("all")
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        canvas.create_text(canvas_width//2, canvas_height//2, text=message,
                           fill="white", font=("Arial", 12), width=canvas_width-20)

    def generate_all_biomarker_maps(self):
        """Generate all biomarker maps from the current hypercube."""
        if self.hypercube is None:
            messagebox.showerror(
                "Error", "No processed hypercube available. Please capture and process an image first.")
            return

        if self.white_ref is None or self.dark_ref is None:
            messagebox.showerror(
                "Error", "White and Dark references are required for biomarker analysis.")
            return

        try:
            self.update_status("Generating biomarker maps...")

            # Use the properly processed hypercube (with white/dark correction + circular mask)
            # instead of raw data for ALL biomarkers
            self.melanin_map = self.biomarker_analyzer.calculate_melanin_map(
                self.hypercube)
            self.hemoglobin_map = self.biomarker_analyzer.calculate_hemoglobin_map(
                self.hypercube)
            self.redness_map = self.biomarker_analyzer.calculate_redness_map(
                self.hypercube)

            # Enable post-capture controls
            self.update_post_capture_controls_state(True)

            # Update display
            self.update_post_capture_display()

            self.update_status("Biomarker maps generated successfully")

        except Exception as e:
            messagebox.showerror(
                "Error", f"Failed to generate biomarker maps: {e}")
            self.update_status(f"Error generating biomarker maps: {e}")

    def back_to_live_preview(self):
        """Switch back to live preview mode."""
        # Reset post-capture view to RGB
        self.post_capture_mode_var.set("rgb")
        self.current_post_capture_view = "rgb"

        # Disable post-capture controls
        self.update_post_capture_controls_state(False)

        # Clear analysis canvas
        self.analysis_canvas.delete("all")
        self.analysis_canvas.create_text(
            200, 150, text="Live Preview Mode", fill="white", font=("Arial", 12))

        # Clear current displayed map
        self.current_displayed_map = None

        self.update_status("Switched back to live preview mode")

    def process_image(self):
        """Override process_image to automatically switch to post-capture mode."""
        # Call parent process_image
        super().process_image()

        # If processing was successful and we're in biomarker preview mode,
        # automatically generate biomarker maps and switch to post-capture analysis
        if self.hypercube is not None and self.preview_mode != "rgb":
            # Generate biomarker maps
            self.generate_all_biomarker_maps()

            # Switch to the corresponding post-capture view
            if self.preview_mode == "hemoglobin":
                self.post_capture_mode_var.set("hemoglobin")
            elif self.preview_mode == "melanin":
                self.post_capture_mode_var.set("melanin")
            elif self.preview_mode == "erythema":
                self.post_capture_mode_var.set("erythema")

            self.current_post_capture_view = self.preview_mode
            self.update_post_capture_display()

    def add_custom_equation_controls(self):
        """Add custom equation controls from researcher interface."""
        try:
            # Import equation transfer functionality
            sys.path.append(os.path.dirname(os.path.dirname(__file__)))
            from equation_transfer import EquationTransfer

            self.equation_transfer = EquationTransfer()

            # Find the post-capture frame
            main_frame = self.root.nametowidget(self.root.winfo_children()[0])
            # Right frame is the control panel
            right_frame = main_frame.winfo_children()[1]

            # Add custom equations frame
            custom_eq_frame = ttk.LabelFrame(
                right_frame, text="Custom Equations from Researcher")
            custom_eq_frame.pack(fill=tk.X, padx=5, pady=5)

            # Refresh button to check for new equations
            refresh_btn = ttk.Button(custom_eq_frame, text="Refresh Equations",
                                     command=self.refresh_custom_equations)
            refresh_btn.pack(fill=tk.X, padx=5, pady=2)

            # Frame for custom equation buttons
            self.custom_equations_frame = tk.Frame(custom_eq_frame)
            self.custom_equations_frame.pack(fill=tk.X, padx=5, pady=5)

            # Load available equations
            self.refresh_custom_equations()

        except Exception as e:
            print(f"Error adding custom equation controls: {e}")

    def refresh_custom_equations(self):
        """Refresh the list of available custom equations."""
        try:
            # Clear existing buttons
            for widget in self.custom_equations_frame.winfo_children():
                widget.destroy()

            # Get available equations
            equations = self.equation_transfer.get_available_equations()

            if not equations:
                no_eq_label = tk.Label(self.custom_equations_frame,
                                       text="No custom equations available.\nUse researcher interface to create equations.",
                                       fg="gray")
                no_eq_label.pack(pady=10)
                return

            # Create buttons for each equation
            for i, equation_data in enumerate(equations):
                equation_name = equation_data['equation_name']
                equation = equation_data['equation']
                colormap = equation_data.get('colormap', 'viridis')
                description = equation_data.get('description', '')

                # Create button with equation name and colormap info
                btn_text = f"🧮 {equation_name}"
                if colormap != 'viridis':
                    btn_text += f" ({colormap})"

                btn = tk.Button(self.custom_equations_frame,
                                text=btn_text,
                                command=lambda eq=equation, name=equation_name, cmap=colormap, desc=description, eq_id=equation_data['equation_id']:
                                self.apply_custom_equation(
                                    eq, name, cmap, desc, eq_id),
                                bg='lightblue',
                                fg='black',
                                font=('Segoe UI', 9),
                                relief='raised',
                                bd=2)
                btn.pack(fill=tk.X, padx=2, pady=1)

                # Add tooltip with equation details
                self.create_tooltip(
                    btn, f"Equation: {equation}\nColormap: {colormap}\nDescription: {description}")

            print(f"Loaded {len(equations)} custom equations")

        except Exception as e:
            print(f"Error refreshing custom equations: {e}")

    def create_tooltip(self, widget, text):
        """Create a tooltip for a widget."""
        def on_enter(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            label = tk.Label(tooltip, text=text, background="lightyellow",
                             relief="solid", borderwidth=1, font=("Arial", 9))
            label.pack()
            widget.tooltip = tooltip

        def on_leave(event):
            if hasattr(widget, 'tooltip'):
                widget.tooltip.destroy()
                del widget.tooltip

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def apply_custom_equation(self, equation, equation_name, colormap, description, equation_id):
        """Apply a custom equation to the captured hypercube."""
        try:
            if self.hypercube is None:
                messagebox.showerror(
                    "Error", "No hyperspectral image captured.\nPlease capture an image first.")
                return

            print(f"Applying custom equation: {equation_name}")
            print(f"Equation: {equation}")
            print(f"Colormap: {colormap}")

            # Apply the custom equation using biomarker analyzer
            result_map = self.biomarker_analyzer.apply_custom_equation(
                self.hypercube, equation, equation_name, colormap
            )

            if result_map is None:
                messagebox.showerror(
                    "Error", f"Failed to apply equation: {equation_name}")
                return

            # Create professional visualization
            visualization = self.biomarker_analyzer.create_custom_visualization(
                result_map, equation_name, colormap, "Custom Analysis"
            )

            if visualization is None:
                messagebox.showerror(
                    "Error", f"Failed to create visualization for: {equation_name}")
                return

            # Show in popup window
            self.show_custom_equation_popup(
                visualization, equation_name, equation, colormap, description, result_map)

            # Mark equation as used
            self.equation_transfer.mark_equation_used(equation_id)

            self.update_status(f"Applied custom equation: {equation_name}")

        except Exception as e:
            print(f"Error applying custom equation '{equation_name}': {e}")
            messagebox.showerror(
                "Error", f"Error applying custom equation:\n{e}")

    def show_custom_equation_popup(self, visualization, equation_name, equation, colormap, description, result_map):
        """Show custom equation results in a popup window."""
        try:
            # Create popup window
            popup = tk.Toplevel(self.root)
            popup.title(f"Custom Analysis: {equation_name}")
            popup.geometry("1000x800")
            popup.configure(bg='white')
            popup.grab_set()

            # Main frame
            main_frame = tk.Frame(popup, bg='white')
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            # Title and info frame
            info_frame = tk.Frame(main_frame, bg='white')
            info_frame.pack(fill=tk.X, pady=(0, 10))

            title_label = tk.Label(info_frame, text=f"Custom Analysis: {equation_name}",
                                   font=('Segoe UI', 16, 'bold'), bg='white')
            title_label.pack()

            equation_label = tk.Label(info_frame, text=f"Equation: {equation}",
                                      font=('Segoe UI', 10), bg='white', fg='blue')
            equation_label.pack()

            colormap_label = tk.Label(info_frame, text=f"Colormap: {colormap}",
                                      font=('Segoe UI', 10), bg='white', fg='green')
            colormap_label.pack()

            if description:
                desc_label = tk.Label(info_frame, text=f"Description: {description}",
                                      font=('Segoe UI', 10), bg='white', fg='gray')
                desc_label.pack()

            # Analysis canvas
            analysis_canvas = tk.Canvas(
                main_frame, bg='white', width=900, height=600)
            analysis_canvas.pack(pady=10)

            # Convert PIL image to PhotoImage and display
            photo = ImageTk.PhotoImage(visualization)
            analysis_canvas.create_image(450, 300, image=photo)
            analysis_canvas.image = photo  # Keep a reference

            # Add hover functionality for pixel values
            self.setup_custom_popup_hover(analysis_canvas, result_map, popup)

            # Close button
            close_btn = tk.Button(main_frame, text="Close", command=popup.destroy,
                                  font=('Segoe UI', 12), bg='lightgray')
            close_btn.pack(pady=10)

        except Exception as e:
            print(f"Error showing custom equation popup: {e}")

    def setup_custom_popup_hover(self, canvas, result_map, popup):
        """Setup hover functionality for custom equation popup."""
        try:
            # Create tooltip label
            tooltip_label = tk.Label(popup, text="", bg="lightyellow",
                                     relief="solid", borderwidth=1, font=("Arial", 9))

            def on_mouse_move(event):
                try:
                    # Get canvas coordinates
                    canvas_x = canvas.canvasx(event.x)
                    canvas_y = canvas.canvasy(event.y)

                    # Convert to image coordinates (assuming image is centered)
                    img_height, img_width = result_map.shape[:2]
                    canvas_width = canvas.winfo_width()
                    canvas_height = canvas.winfo_height()

                    # Calculate image position on canvas (centered)
                    img_x = int((canvas_x - (canvas_width - img_width) / 2))
                    img_y = int((canvas_y - (canvas_height - img_height) / 2))

                    # Check if coordinates are within image bounds
                    if 0 <= img_x < img_width and 0 <= img_y < img_height:
                        pixel_value = result_map[img_y, img_x]
                        tooltip_text = f"Position: ({img_x}, {img_y})\nValue: {pixel_value:.3f}"

                        # Update tooltip
                        tooltip_label.config(text=tooltip_text)
                        tooltip_label.place(x=event.x_root - popup.winfo_rootx() + 10,
                                            y=event.y_root - popup.winfo_rooty() + 10)
                        tooltip_label.lift()
                    else:
                        tooltip_label.place_forget()

                except Exception as e:
                    print(f"Error in hover: {e}")

            def on_mouse_leave(event):
                tooltip_label.place_forget()

            canvas.bind('<Motion>', on_mouse_move)
            canvas.bind('<Leave>', on_mouse_leave)
            canvas.configure(cursor='crosshair')

        except Exception as e:
            print(f"Error setting up custom popup hover: {e}")
