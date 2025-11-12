from src.envi_exporter import save_hypercube_for_scyven
from doctor_interfaces.biomarker_doctor_interface import EnhancedDoctorInterface
import cv2
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import messagebox
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use Agg backend for non-interactive plotting

# Import modules with clean organized structure


class EnhancedGUIInterface(EnhancedDoctorInterface):
    """
    Enhanced GUI Interface that extends the original EnhancedDoctorInterface
    with modern UI while preserving ALL original functionality.

    ACTUALLY FIXED: Preview sizing, recapture, and biomarker popups
    """

    def __init__(self, root, xml_path=None):
        """Initialize the enhanced GUI interface."""
        # Store parameters before calling super().__init__
        self.xml_path = xml_path

        # Enhanced UI color scheme (matching HTML design)
        self.COLORS = {
            'primary_blue': '#2c5aa0',
            'success_green': '#10b981',
            'warning_orange': '#f59e0b',
            'purple_accent': '#8b5cf6',
            'white': '#ffffff',
            'light_gray': '#f8fafc',
            'border_gray': '#e5e7eb',
            'text_dark': '#1f2937',
            'text_gray': '#6b7280'
        }

        # Enhanced UI state management
        self.current_step = 1
        self.calibration_state = 'not_started'  # not_started, in_progress, completed
        self.calibration_progress = 0  # 0=not started, 1=dark ref, 2=white ref, 3=completed
        self.image_captured = False
        self.live_preview_mode = 'rgb'  # rgb, melanin, hemoglobin, erythema

        # Initialize the original enhanced doctor interface
        # This will call DoctorInterface.__init__ which sets up camera, preprocessor, etc.
        super().__init__(root, xml_path)

        # Update window title and geometry
        self.root.title("BioSpectraX Analyzer(Clinician)")
        # Start maximized
        try:
            self.root.state('zoomed')   # Windows / some Linux
        except:
            w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")

        # Store original GUI creation method
        self.original_create_gui = super().create_gui

        # Replace the GUI with enhanced version
        self.create_enhanced_interface()

        # Check if references are already loaded (from original auto-load)
        if self.white_ref is not None and self.dark_ref is not None:
            self.calibration_state = 'completed'
            self.calibration_progress = 3
            self.update_calibration_status()

        # Start live preview automatically
        self.root.after(2000, self.start_live_preview)

        print("Enhanced GUI interface initialized successfully")

    def create_enhanced_interface(self):
        """Create the enhanced interface layout while preserving original functionality."""
        # Clear existing interface
        for widget in self.root.winfo_children():
            widget.destroy()

        # Main container
        main_container = tk.Frame(self.root, bg=self.COLORS['light_gray'])
        main_container.pack(fill=tk.BOTH, expand=True)

        # Header
        self.create_header(main_container)

        # Main content area
        content_frame = tk.Frame(main_container, bg=self.COLORS['light_gray'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Configure grid
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=2)
        content_frame.grid_columnconfigure(2, weight=1)
        content_frame.grid_rowconfigure(0, weight=1)

        # Create three columns
        self.create_left_column(content_frame)
        self.create_center_column(content_frame)
        self.create_right_column(content_frame)

        # Footer
        self.create_footer(main_container)

        # Start camera connection (from original code)
        self.root.after(1000, self.connect_camera)

    def create_header(self, parent):
        """Create the header with step indicators."""
        header_frame = tk.Frame(
            parent, bg=self.COLORS['white'], relief='solid', borderwidth=1)
        header_frame.pack(fill=tk.X, padx=0, pady=0)

        # Header content
        header_content = tk.Frame(header_frame, bg=self.COLORS['white'])
        header_content.pack(fill=tk.X, padx=30, pady=20)

        # Title
        title_label = tk.Label(header_content,
                               text="BioSpectraX Analyzer-Clinician Interface",
                               font=('Segoe UI', 20, 'bold'),
                               fg=self.COLORS['text_dark'],
                               bg=self.COLORS['white'])
        title_label.pack(side=tk.LEFT)

        # Step indicators
        steps_frame = tk.Frame(header_content, bg=self.COLORS['white'])
        steps_frame.pack(side=tk.RIGHT)

        # Step 1
        self.step1_frame = tk.Frame(steps_frame, bg=self.COLORS['primary_blue'],
                                    relief='solid', borderwidth=2, cursor='hand2')
        self.step1_frame.pack(side=tk.LEFT, padx=5)

        step1_label = tk.Label(self.step1_frame,
                               text="1\nCalibration",
                               font=('Segoe UI', 10, 'bold'),
                               fg='white',
                               bg=self.COLORS['primary_blue'],
                               justify=tk.CENTER)
        step1_label.pack(padx=15, pady=8)

        # Step 2
        self.step2_frame = tk.Frame(steps_frame, bg=self.COLORS['border_gray'],
                                    relief='solid', borderwidth=2, cursor='hand2')
        self.step2_frame.pack(side=tk.LEFT, padx=5)

        step2_label = tk.Label(self.step2_frame,
                               text="2\nCapture",
                               font=('Segoe UI', 10, 'bold'),
                               fg=self.COLORS['text_gray'],
                               bg=self.COLORS['border_gray'],
                               justify=tk.CENTER)
        step2_label.pack(padx=15, pady=8)

        # Step 3
        self.step3_frame = tk.Frame(steps_frame, bg=self.COLORS['border_gray'],
                                    relief='solid', borderwidth=2, cursor='hand2')
        self.step3_frame.pack(side=tk.LEFT, padx=5)

        step3_label = tk.Label(self.step3_frame,
                               text="3\nAnalysis",
                               font=('Segoe UI', 10, 'bold'),
                               fg=self.COLORS['text_gray'],
                               bg=self.COLORS['border_gray'],
                               justify=tk.CENTER)
        step3_label.pack(padx=15, pady=8)

        # Bind click events for step navigation
        self.step1_frame.bind("<Button-1>", lambda e: self.go_to_step(1))
        step1_label.bind("<Button-1>", lambda e: self.go_to_step(1))
        self.step2_frame.bind("<Button-1>", lambda e: self.go_to_step(2))
        step2_label.bind("<Button-1>", lambda e: self.go_to_step(2))
        self.step3_frame.bind("<Button-1>", lambda e: self.go_to_step(3))
        step3_label.bind("<Button-1>", lambda e: self.go_to_step(3))

    def create_left_column(self, parent):
        """Create the left column with calibration controls."""
        left_frame = tk.Frame(
            parent, bg=self.COLORS['white'], relief='solid', borderwidth=1)
        left_frame.grid(row=0, column=0, sticky='nsew', padx=(0, 10), pady=0)

        # Column header
        header_label = tk.Label(left_frame,
                                text="Calibration Setup",
                                font=('Segoe UI', 14, 'bold'),
                                fg=self.COLORS['text_dark'],
                                bg=self.COLORS['white'])
        header_label.pack(pady=15)

        # Status indicators
        status_frame = tk.Frame(left_frame, bg=self.COLORS['white'])
        status_frame.pack(fill=tk.X, padx=20, pady=10)

        # Calibration status
        cal_status_frame = tk.Frame(status_frame, bg=self.COLORS['white'])
        cal_status_frame.pack(fill=tk.X, pady=2)

        self.cal_status_indicator = tk.Label(cal_status_frame,
                                             text="●",
                                             font=('Arial', 12),
                                             fg=self.COLORS['border_gray'],
                                             bg=self.COLORS['white'])
        self.cal_status_indicator.pack(side=tk.LEFT)

        self.cal_status_text = tk.Label(cal_status_frame,
                                        text="Not Calibrated",
                                        font=('Segoe UI', 9),
                                        fg=self.COLORS['text_dark'],
                                        bg=self.COLORS['white'])
        self.cal_status_text.pack(side=tk.LEFT, padx=(5, 0))

        # Capture status
        capture_status_frame = tk.Frame(status_frame, bg=self.COLORS['white'])
        capture_status_frame.pack(fill=tk.X, pady=2)

        self.capture_status_indicator = tk.Label(capture_status_frame,
                                                 text="●",
                                                 font=('Arial', 12),
                                                 fg=self.COLORS['border_gray'],
                                                 bg=self.COLORS['white'])
        self.capture_status_indicator.pack(side=tk.LEFT)

        self.capture_status_text = tk.Label(capture_status_frame,
                                            text="No Image",
                                            font=('Segoe UI', 9),
                                            fg=self.COLORS['text_dark'],
                                            bg=self.COLORS['white'])
        self.capture_status_text.pack(side=tk.LEFT, padx=(5, 0))

        # Analysis status
        analysis_status_frame = tk.Frame(status_frame, bg=self.COLORS['white'])
        analysis_status_frame.pack(fill=tk.X, pady=2)

        self.analysis_status_indicator = tk.Label(analysis_status_frame,
                                                  text="●",
                                                  font=('Arial', 12),
                                                  fg=self.COLORS['border_gray'],
                                                  bg=self.COLORS['white'])
        self.analysis_status_indicator.pack(side=tk.LEFT)

        self.analysis_status_text = tk.Label(analysis_status_frame,
                                             text="Waiting",
                                             font=('Segoe UI', 9),
                                             fg=self.COLORS['text_dark'],
                                             bg=self.COLORS['white'])
        self.analysis_status_text.pack(side=tk.LEFT, padx=(5, 0))

        # Calibration state display
        self.cal_state_frame = tk.Frame(left_frame, bg=self.COLORS['white'])
        self.cal_state_frame.pack(fill=tk.X, padx=20, pady=0)

        # Initial calibration required message
        self.update_calibration_display()

        # Calibration options
        self.cal_options_frame = tk.Frame(left_frame, bg=self.COLORS['white'])
        self.cal_options_frame.pack(fill=tk.X, padx=20, pady=0)

        # New calibration option
        new_cal_frame = tk.Frame(self.cal_options_frame, bg='#f0f9ff',
                                 relief='solid', borderwidth=2, cursor='hand2')
        new_cal_frame.pack(fill=tk.X, pady=2)

        new_cal_label = tk.Label(new_cal_frame,
                                 text="New Calibration\nFresh setup",
                                 font=('Segoe UI', 9),
                                 fg='#1e40af',
                                 bg='#f0f9ff',
                                 justify=tk.CENTER)
        new_cal_label.pack(pady=8)

        # Load previous option
        load_cal_frame = tk.Frame(self.cal_options_frame, bg='#f8fafc',
                                  relief='solid', borderwidth=2, cursor='hand2')
        load_cal_frame.pack(fill=tk.X, pady=2)

        load_cal_label = tk.Label(load_cal_frame,
                                  text="Load Previous\nUse existing",
                                  font=('Segoe UI', 9),
                                  fg=self.COLORS['text_dark'],
                                  bg='#f8fafc',
                                  justify=tk.CENTER)
        load_cal_label.pack(pady=8)

        # Bind click events
        def on_new_cal_click(event):
            self.select_calibration_option('new')

        def on_load_cal_click(event):
            self.select_calibration_option('load')

        new_cal_frame.bind("<Button-1>", on_new_cal_click)
        new_cal_label.bind("<Button-1>", on_new_cal_click)
        load_cal_frame.bind("<Button-1>", on_load_cal_click)
        load_cal_label.bind("<Button-1>", on_load_cal_click)

        # Live preview mode selection - USE ORIGINAL RADIO BUTTONS
        preview_mode_frame = tk.Frame(left_frame, bg=self.COLORS['white'])
        preview_mode_frame.pack(fill=tk.X, padx=20, pady=20)

        preview_mode_label = tk.Label(preview_mode_frame,
                                      text="Live Preview Mode",
                                      font=('Segoe UI', 11, 'bold'),
                                      fg=self.COLORS['text_dark'],
                                      bg=self.COLORS['white'])
        preview_mode_label.pack(anchor='w', pady=(0, 10))

        # Preview mode radio buttons - USE ORIGINAL VARIABLE
        preview_modes = [
            ('RGB Preview', 'rgb'),
            ('Melanin Preview', 'melanin'),
            ('Hemoglobin Preview', 'hemoglobin'),
            ('Erythema Preview', 'erythema')
        ]

        for text, value in preview_modes:
            radio = tk.Radiobutton(preview_mode_frame,
                                   text=text,
                                   variable=self.preview_mode_var,  # Use original variable
                                   value=value,
                                   font=('Segoe UI', 9),
                                   fg=self.COLORS['text_dark'],
                                   bg=self.COLORS['white'],
                                   command=self.on_live_preview_mode_change)
            radio.pack(anchor='w', padx=5, pady=2)

    def create_center_column(self, parent):
        """Create the center column with preview container."""
        center_frame = tk.Frame(
            parent, bg=self.COLORS['white'], relief='solid', borderwidth=1)
        center_frame.grid(row=0, column=1, sticky='nsew', padx=10, pady=0)

        # Preview header
        header_frame = tk.Frame(center_frame, bg=self.COLORS['white'])
        header_frame.pack(fill=tk.X, padx=20, pady=15)

        self.preview_title = tk.Label(header_frame,
                                      text="Live RGB Preview",
                                      font=('Segoe UI', 16, 'bold'),
                                      fg=self.COLORS['success_green'],
                                      bg=self.COLORS['white'])
        self.preview_title.pack()

        # Mode badge
        self.mode_badge = tk.Label(header_frame,
                                   text="RGB",
                                   font=('Segoe UI', 9, 'bold'),
                                   fg='white',
                                   bg=self.COLORS['primary_blue'],
                                   relief='flat',
                                   padx=8, pady=4)
        self.mode_badge.pack(pady=(5, 0))

        # Preview instruction (initially hidden)
        self.preview_instruction = tk.Label(center_frame,
                                            text="Please cover the camera lens completely to capture dark reference",
                                            font=('Segoe UI', 10, 'bold'),
                                            fg='#92400e',
                                            bg='#fef3c7',
                                            relief='solid', borderwidth=2)
        # Don't pack initially - will be shown when needed

        # Preview area container
        preview_container = tk.Frame(center_frame, bg=self.COLORS['white'])
        preview_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # Full preview (for calibration) - use original raw_canvas
        self.full_preview_frame = tk.Frame(
            preview_container, bg='black', relief='solid', borderwidth=2)
        self.full_preview_frame.pack(fill=tk.BOTH, expand=True)

        # Replace original raw_canvas with enhanced version
        self.raw_canvas = tk.Canvas(self.full_preview_frame, bg='black')
        self.raw_canvas.pack(fill=tk.BOTH, expand=True)

        # Split preview (for capture/analysis) - initially hidden
        self.split_preview_frame = tk.Frame(
            preview_container, bg=self.COLORS['white'])

        # ACTUALLY FIXED: Live preview MUCH larger (80%), captured image smaller (20%)
        # Configure the split frame with proper weights
        self.split_preview_frame.grid_columnconfigure(
            0, weight=4)  # Live preview gets 80%
        self.split_preview_frame.grid_columnconfigure(
            1, weight=1)  # Captured gets 20%
        self.split_preview_frame.grid_rowconfigure(0, weight=1)

        # Left side - Live preview (MUCH LARGER - 80%)
        live_side = tk.Frame(self.split_preview_frame,
                             bg='black', relief='solid', borderwidth=2)
        live_side.grid(row=0, column=0, sticky='nsew', padx=(0, 5))

        self.split_live_canvas = tk.Canvas(live_side, bg='black')
        self.split_live_canvas.pack(fill=tk.BOTH, expand=True)

        # Right side - Captured image (MUCH SMALLER - 20%)
        captured_side = tk.Frame(
            self.split_preview_frame, bg='black', relief='solid', borderwidth=2)
        captured_side.grid(row=0, column=1, sticky='nsew', padx=(5, 0))

        self.analysis_canvas = tk.Canvas(captured_side, bg='black')
        self.analysis_canvas.pack(fill=tk.BOTH, expand=True)

        # Patient input
        patient_frame = tk.Frame(center_frame, bg=self.COLORS['white'])
        patient_frame.pack(fill=tk.X, padx=20, pady=10)

        patient_label = tk.Label(patient_frame,
                                 text="Patient Name:",
                                 font=('Segoe UI', 9),
                                 fg=self.COLORS['text_gray'],
                                 bg=self.COLORS['white'])
        patient_label.pack(anchor='w')

        self.patient_entry = tk.Entry(patient_frame,
                                      font=('Segoe UI', 11),
                                      relief='solid', borderwidth=2,
                                      width=30)
        self.patient_entry.pack(pady=(2, 0))
        self.patient_entry.insert(0, "John Doe")

        # Capture controls
        capture_frame = tk.Frame(center_frame, bg=self.COLORS['white'])
        capture_frame.pack(pady=20)

        self.main_action_btn = tk.Button(capture_frame,
                                         text="CAPTURE SKIN IMAGE",
                                         font=('Segoe UI', 12, 'bold'),
                                         bg=self.COLORS['success_green'],
                                         fg='white',
                                         relief='flat',
                                         padx=35, pady=15,
                                         # keep same bg on click
                                         activebackground=self.COLORS['success_green'],
                                         activeforeground='white',          # keep text white on click
                                         state='normal' if self.calibration_state == 'completed' else 'disabled',
                                         command=self.perform_main_action)
        self.main_action_btn.pack()

        # Capture status
        self.capture_status = tk.Label(center_frame,
                                       text="Ready for capture" if self.calibration_state == 'completed' else "Complete calibration first to enable capture",
                                       font=('Segoe UI', 9),
                                       fg=self.COLORS['text_gray'],
                                       bg=self.COLORS['white'])
        self.capture_status.pack(pady=(0, 20))

    def create_right_column(self, parent):
        """Create the right column with analysis maps."""
        right_frame = tk.Frame(
            parent, bg=self.COLORS['white'], relief='solid', borderwidth=1)
        right_frame.grid(row=0, column=2, sticky='nsew', padx=(10, 0), pady=0)

        # Column header
        header_label = tk.Label(right_frame,
                                text="Post-Capture Analysis",
                                font=('Segoe UI', 14, 'bold'),
                                fg=self.COLORS['text_dark'],
                                bg=self.COLORS['white'])
        header_label.pack(pady=15)

        # Analysis maps
        maps_frame = tk.Frame(right_frame, bg=self.COLORS['white'])
        maps_frame.pack(fill=tk.X, padx=20, pady=10)

        # Map buttons
        self.map_buttons = {}

        maps = [
            ('RGB View', 'rgb', '#D8BFD8'),  # thistle
            ('Melanin Map', 'melanin', '#F4A460'),  # sandybrown
            ('Hemoglobin Map', 'hemoglobin', '#FA8072'),  # salmon
            ('Live Perfusion Map', 'erythema', '#FF6347'),  # tomato
            ('Nerve Visualization', 'nerve', self.COLORS['purple_accent'])
        ]

        for text, map_type, color in maps:
            btn = tk.Button(maps_frame,
                            text=text,
                            # Bold text for better visibility
                            font=('Segoe UI', 10, 'bold'),
                            bg=color,  # Use the specified color
                            fg='white',  # White text for contrast
                            relief='solid',
                            borderwidth=2,
                            padx=15, pady=10,
                            state='disabled',
                            command=lambda mt=map_type: self.open_map_popup(mt))
            btn.pack(fill=tk.X, pady=3)
            self.map_buttons[map_type] = btn

        # Analysis status
        self.analysis_status_label = tk.Label(right_frame,
                                              text="Waiting for capture",
                                              font=('Segoe UI', 9),
                                              fg=self.COLORS['text_gray'],
                                              bg=self.COLORS['white'])
        self.analysis_status_label.pack(pady=20)

        # Add custom equations section
        self.add_custom_equations_section(right_frame)

    def create_footer(self, parent):
        """Create the footer with workflow status."""
        footer_frame = tk.Frame(
            parent, bg=self.COLORS['white'], relief='solid', borderwidth=1)
        footer_frame.pack(fill=tk.X, padx=0, pady=0)

        # Footer content
        footer_content = tk.Frame(footer_frame, bg=self.COLORS['white'])
        footer_content.pack(fill=tk.X, padx=30, pady=15)

        # Workflow status
        initial_status = "Step 1 of 3: Complete calibration to proceed"
        if self.calibration_state == 'completed':
            initial_status = "Step 2 of 3: Capture skin image"

        self.workflow_status = tk.Label(footer_content,
                                        text=initial_status,
                                        font=('Segoe UI', 11),
                                        fg=self.COLORS['text_dark'],
                                        bg=self.COLORS['white'])
        self.workflow_status.pack(side=tk.LEFT)

        # Action buttons
        buttons_frame = tk.Frame(footer_content, bg=self.COLORS['white'])
        buttons_frame.pack(side=tk.RIGHT)

        save_btn = tk.Button(buttons_frame,
                             text="💾 Save",
                             font=('Segoe UI', 9),
                             bg=self.COLORS['border_gray'],
                             fg=self.COLORS['text_dark'],
                             relief='flat',
                             padx=10, pady=6,
                             command=self.save_rgb_and_hypercube)  # Use original method
        save_btn.pack(side=tk.LEFT, padx=(0, 5))

        folder_btn = tk.Button(buttons_frame,
                               text="📁 Open Folder",
                               font=('Segoe UI', 9),
                               bg=self.COLORS['border_gray'],
                               fg=self.COLORS['text_dark'],
                               relief='flat',
                               padx=10, pady=6,
                               command=self.open_project_folder)
        folder_btn.pack(side=tk.LEFT)

    def open_project_folder(self):
        """Open the project folder in file explorer."""
        try:
            import subprocess
            import platform

            if platform.system() == "Windows":
                subprocess.Popen(f'explorer "{self.base_dir}"')
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", self.base_dir])
            else:  # Linux
                subprocess.Popen(["xdg-open", self.base_dir])
        except Exception as e:
            print(f"Error opening folder: {e}")

    # FIXED: Override the problematic method to work with enhanced GUI
    def update_biomarker_buttons_state(self):
        """FIXED: Override original method to prevent radio button errors."""
        try:
            # Check if we have both references
            if self.white_ref is not None and self.dark_ref is not None:
                self.biomarker_buttons_enabled = True
                print("Biomarker buttons enabled")
            else:
                self.biomarker_buttons_enabled = False
                print("Biomarker buttons disabled")

            # Don't try to update the original radio buttons - they don't exist in enhanced GUI
            # This prevents the TclError that was causing crashes

        except Exception as e:
            print(f"Error in update_biomarker_buttons_state: {e}")

    # FIXED: Override progress bar method to prevent errors
    def show_progress(self, show):
        """FIXED: Override to prevent progress bar errors in enhanced GUI."""
        try:
            # Enhanced GUI doesn't have progress bar, so just print status
            if show:
                print("Processing...")
            else:
                print("Processing complete")
        except Exception as e:
            print(f"Error in show_progress: {e}")

    # Enhanced workflow methods
    def select_calibration_option(self, option):
        """Handle calibration option selection."""
        print(f"Selected calibration option: {option}")
        if option == 'new':
            self.start_calibration_process()
        elif option == 'load':
            self.load_previous_calibration()

    def start_calibration_process(self):
        """Start the calibration process."""
        print("Starting calibration process...")
        self.calibration_progress = 1
        self.calibration_state = 'in_progress'
        self.show_calibration_step()
        self.update_calibration_display()

    def show_calibration_step(self):
        """Show the current calibration step."""
        if self.calibration_progress == 1:
            self.preview_instruction.configure(
                text="Please cover the camera lens completely to capture dark reference")
            self.preview_instruction.pack(fill=tk.X, padx=20, pady=10)
            self.main_action_btn.configure(
                text="CAPTURE DARK REFERENCE", state='normal')
            self.capture_status.configure(text="Step 1 of 2: Dark reference")
        elif self.calibration_progress == 2:
            self.preview_instruction.configure(
                text="Please place a white surface 30cm away from the camera")
            self.main_action_btn.configure(text="CAPTURE WHITE REFERENCE")
            self.capture_status.configure(text="Step 2 of 2: White reference")

    def perform_main_action(self):
        """Perform the main action based on current state."""
        if self.calibration_progress == 1:
            print("Capturing dark reference...")
            try:
                self.capture_dark()  # Use original method
                print("Dark reference captured")
            except Exception as e:
                print(f"Error capturing dark reference: {e}")

            self.calibration_progress = 2
            self.show_calibration_step()

        elif self.calibration_progress == 2:
            print("Capturing white reference...")
            try:
                self.capture_white()  # Use original method
                print("White reference captured")
            except Exception as e:
                print(f"Error capturing white reference: {e}")

            self.complete_calibration()

        elif self.calibration_state == 'completed':
            print("Capturing skin image...")
            try:
                # ACTUALLY FIXED: Ensure capture works and button stays enabled
                self.capture_object()  # Use original method
                self.on_image_captured()
            except Exception as e:
                print(f"Error capturing skin image: {e}")

    def complete_calibration(self):
        """Complete the calibration process."""
        print("Calibration completed!")
        self.calibration_state = 'completed'
        self.calibration_progress = 3

        # Update UI
        self.preview_instruction.pack_forget()
        self.main_action_btn.configure(
            text="CAPTURE SKIN IMAGE", state='normal')
        self.capture_status.configure(text="Ready for capture")

        # Update status indicators
        self.update_calibration_status()

        # Switch to split preview mode
        self.switch_to_split_preview()

        # Auto-advance to step 2 after 1 second
        self.root.after(1000, lambda: self.auto_advance_to_step(2))

    def switch_to_split_preview(self):
        """Switch from full preview to split preview mode."""
        # Hide full preview
        self.full_preview_frame.pack_forget()

        # Show split preview
        self.split_preview_frame.pack(fill=tk.BOTH, expand=True)

        # Update preview title
        self.preview_title.configure(text="🎥 Live Preview + Last Capture")

    def auto_advance_to_step(self, step_number):
        """Automatically advance to the next step."""
        print(f"Auto-advancing to step {step_number}")
        self.go_to_step(step_number)

    def go_to_step(self, step_number):
        """Navigate to a specific step."""
        print(f"Going to step {step_number}")
        self.current_step = step_number

        # Update step indicators
        self.update_step_indicators(step_number)

        # Update workflow status
        if step_number == 1:
            self.workflow_status.configure(
                text="Step 1 of 3: Complete calibration to proceed")
            # Show full preview
            if hasattr(self, 'split_preview_frame'):
                self.split_preview_frame.pack_forget()
            self.full_preview_frame.pack(fill=tk.BOTH, expand=True)
            self.preview_title.configure(text="Live RGB Preview")
        elif step_number == 2:
            self.workflow_status.configure(
                text="Step 2 of 3: Capture skin image")
            # Show split preview if calibrated
            if self.calibration_state == 'completed':
                self.switch_to_split_preview()
                # ACTUALLY FIXED: Reset capture button for recapture
                self.main_action_btn.configure(
                    text="CAPTURE SKIN IMAGE", state='normal')
                self.capture_status.configure(text="Ready for capture")
        elif step_number == 3:
            self.workflow_status.configure(
                text="Step 3 of 3: Analyze captured image")

    def update_step_indicators(self, current_step):
        """Update the visual state of step indicators."""
        steps = [self.step1_frame, self.step2_frame, self.step3_frame]

        for i, step_frame in enumerate(steps, 1):
            if i < current_step:
                # Completed step
                step_frame.configure(bg=self.COLORS['success_green'])
            elif i == current_step:
                # Active step
                if i == 1:
                    color = self.COLORS['primary_blue']
                elif i == 2:
                    color = self.COLORS['primary_blue']
                else:
                    color = self.COLORS['warning_orange']
                step_frame.configure(bg=color)
            else:
                # Disabled step
                step_frame.configure(bg=self.COLORS['border_gray'])

    def on_live_preview_mode_change(self):
        """Handle live preview mode change."""
        self.live_preview_mode = self.preview_mode_var.get()
        print(f"Live preview mode changed to: {self.live_preview_mode}")

        self.update_live_preview_display()

        # Call original method to update preview if it exists
        try:
            if hasattr(self, 'on_preview_mode_change'):
                self.on_preview_mode_change()
        except Exception as e:
            print(f"Error calling original preview mode change: {e}")

    def update_live_preview_display(self):
        """Update the live preview display based on current mode."""
        mode_names = {
            'rgb': 'RGB',
            'melanin': 'Melanin',
            'hemoglobin': 'Hemoglobin',
            'erythema': 'Erythema'
        }

        mode_colors = {
            'rgb': self.COLORS['primary_blue'],
            'melanin': '#8b4513',
            'hemoglobin': '#dc2626',
            'erythema': '#ef4444'
        }

        mode_name = mode_names[self.live_preview_mode]
        mode_color = mode_colors[self.live_preview_mode]

        # Update title and badge
        if self.current_step == 1:
            self.preview_title.configure(text=f"🎥 Live {mode_name} Preview")
        else:
            self.preview_title.configure(
                text=f"🎥 Live {mode_name} Preview + Last Capture")
        self.mode_badge.configure(text=mode_name, bg=mode_color)

    def start_live_preview(self):
        """Start the live preview using original method."""
        try:
            if hasattr(self, 'start_preview'):
                self.start_preview()
                print("Live preview started successfully")
        except Exception as e:
            print(f"Error starting live preview: {e}")

    def on_image_captured(self):
        """ACTUALLY FIXED: Update UI after successful image capture."""
        print("Image captured successfully!")
        self.image_captured = True

        # Update status indicators
        self.capture_status_indicator.configure(
            fg=self.COLORS['success_green'])
        self.capture_status_text.configure(text="Image Captured")

        # Enable analysis controls with colorful backgrounds
        button_colors = {
            'rgb': '#D8BFD8',      # thistle
            'melanin': '#F4A460',   # sandybrown
            'hemoglobin': '#FA8072',  # salmon
            'erythema': '#FF6347',   # tomato
            'nerve': self.COLORS['purple_accent']
        }

        for map_type, btn in self.map_buttons.items():
            color = button_colors.get(map_type, self.COLORS['white'])
            btn.configure(state='normal', bg=color, fg='white',
                          font=('Segoe UI', 10, 'bold'))

        self.analysis_status_indicator.configure(
            fg=self.COLORS['success_green'])
        self.analysis_status_text.configure(text="Ready for analysis")
        self.analysis_status_label.configure(text="Ready for analysis")

        # Enable custom equation buttons
        self.enable_custom_equation_buttons()

        # ACTUALLY FIXED: Keep capture button enabled for recapture AND generate biomarker data
        self.main_action_btn.configure(
            text="CAPTURE ANOTHER IMAGE", state='normal')
        self.capture_status.configure(text="Ready for another capture")

        # ACTUALLY FIXED: Generate biomarker maps immediately after capture
        self.root.after(500, self.generate_biomarker_maps_after_capture)

        # Auto-advance to step 3 after 1 second
        self.root.after(1000, lambda: self.auto_advance_to_step(3))

    def generate_biomarker_maps_after_capture(self):
        """CHROMOPHORE ANALYSIS: Generate chromophore maps using absorbance-based analysis."""
        try:
            print("Generating chromophore maps after capture...")

            # Ensure we have the white/dark corrected hypercube
            if not hasattr(self, 'hypercube') or self.hypercube is None:
                print("No hypercube available for chromophore analysis")
                return

            # Use biomarker analyzer for chromophore analysis
            if hasattr(self, 'biomarker_analyzer') and self.biomarker_analyzer is not None:
                print("Using chromophore analysis on white/dark corrected hypercube...")

                # Generate chromophore maps using absorbance-based analysis
                try:
                    chromophore_results = self.biomarker_analyzer.calculate_chromophore_maps(
                        self.hypercube)

                    # Extract individual maps
                    individual_maps = chromophore_results['individual_maps']
                    composite_maps = chromophore_results['composite_maps']

                    # Store composite maps for popup display
                    if 'Composite Melanin' in composite_maps:
                        self.melanin_map = composite_maps['Composite Melanin']
                        print("Composite Melanin map generated successfully")
                    else:
                        self.melanin_map = None
                        print("Composite Melanin map not available")

                    if 'Composite Hemoglobin' in composite_maps:
                        self.hemoglobin_map = composite_maps['Composite Hemoglobin']
                        print("Composite Hemoglobin map generated successfully")
                    else:
                        self.hemoglobin_map = None
                        print("Composite Hemoglobin map not available")

                    # For erythema, use traditional calculation (not part of chromophore analysis)
                    try:
                        self.redness_map = self.biomarker_analyzer.calculate_erythema_index(
                            self.hypercube)
                        print("Erythema map generated successfully")
                    except Exception as e:
                        print(f"Error generating erythema map: {e}")
                        self.redness_map = None

                    # Store chromophore analysis results for advanced popups
                    self.chromophore_individual_maps = individual_maps
                    self.chromophore_composite_maps = composite_maps
                    # Individual scale
                    self.chromophore_scale = chromophore_results['scale']
                    # Composite scales
                    self.composite_scales = chromophore_results['composite_scales']
                    self.chromophore_mask = chromophore_results['mask']

                    print(f"Chromophore analysis completed!")
                    print(
                        f"Generated {len(individual_maps)} individual maps and {len(composite_maps)} composite maps")
                    print(f"Data-driven scale: {chromophore_results['scale']}")

                except Exception as e:
                    print(f"Error in chromophore analysis: {e}")
                    import traceback
                    traceback.print_exc()

                    # Fallback to traditional biomarker analysis
                    print("Falling back to traditional biomarker analysis...")
                    try:
                        self.melanin_map = self.biomarker_analyzer.calculate_melanin_map(
                            self.hypercube)
                        self.hemoglobin_map = self.biomarker_analyzer.calculate_hemoglobin_map(
                            self.hypercube)
                        self.redness_map = self.biomarker_analyzer.calculate_erythema_index(
                            self.hypercube)
                        print("✓ Fallback biomarker maps generated")
                    except Exception as fallback_e:
                        print(f"Fallback also failed: {fallback_e}")
                        self.melanin_map = None
                        self.hemoglobin_map = None
                        self.redness_map = None

            else:
                print("Biomarker analyzer not available")

        except Exception as e:
            print(f"Error in generate_biomarker_maps_after_capture: {e}")
            import traceback
            traceback.print_exc()

    def load_previous_calibration(self):
        """Load previous calibration."""
        print("Loading previous calibration...")

        # Use original method to load references
        self.try_load_references()

        # Check if references were loaded
        if self.white_ref is not None and self.dark_ref is not None:
            print("Dark reference loaded")
            print("White reference loaded")
            self.complete_calibration()
        else:
            messagebox.showinfo("No Previous Calibration",
                                "No previous calibration found. Please perform new calibration.")
            self.start_calibration_process()

    def update_calibration_display(self):
        """Update calibration display to show current state."""
        # Clear calibration state frame
        for widget in self.cal_state_frame.winfo_children():
            widget.destroy()

        if self.calibration_state == 'completed':
            # References loaded
            cal_loaded_frame = tk.Frame(self.cal_state_frame,
                                        bg='#f0fdf4', relief='solid', borderwidth=2)
            cal_loaded_frame.pack(fill=tk.X, pady=2)

            cal_loaded_label = tk.Label(cal_loaded_frame,
                                        text="References Loaded\nReady for capture",
                                        font=('Segoe UI', 9, 'bold'),
                                        fg='#166534',
                                        bg='#f0fdf4',
                                        justify=tk.CENTER)
            cal_loaded_label.pack(pady=12)
        elif self.calibration_state == 'in_progress':
            # Calibration in progress
            cal_progress_frame = tk.Frame(self.cal_state_frame,
                                          bg='#fef3c7', relief='solid', borderwidth=2)
            cal_progress_frame.pack(fill=tk.X, pady=5)

            progress_text = f"🔄 Calibration in Progress\nStep {self.calibration_progress} of 2"
            cal_progress_label = tk.Label(cal_progress_frame,
                                          text=progress_text,
                                          font=('Segoe UI', 9, 'bold'),
                                          fg='#92400e',
                                          bg='#fef3c7',
                                          justify=tk.CENTER)
            cal_progress_label.pack(pady=12)
        else:
            # Initial calibration required message
            cal_required_frame = tk.Frame(self.cal_state_frame,
                                          bg='#fef3c7', relief='solid', borderwidth=2)
            cal_required_frame.pack(fill=tk.X, pady=5)

            cal_required_label = tk.Label(cal_required_frame,
                                          text="Calibration Required\nSetup camera references",
                                          font=('Segoe UI', 9, 'bold'),
                                          fg='#92400e',
                                          bg='#fef3c7',
                                          justify=tk.CENTER)
            cal_required_label.pack(pady=8)

    def update_calibration_status(self):
        """Update calibration status indicators."""
        if self.calibration_state == 'completed':
            self.cal_status_indicator.configure(
                fg=self.COLORS['success_green'])
            self.cal_status_text.configure(text="Calibrated")
        elif self.calibration_state == 'in_progress':
            self.cal_status_indicator.configure(
                fg=self.COLORS['warning_orange'])
            self.cal_status_text.configure(text="In Progress")
        else:
            self.cal_status_indicator.configure(
                fg=self.COLORS['warning_orange'])
            self.cal_status_text.configure(text="Not Calibrated")

    def open_map_popup(self, map_type):
        """ACTUALLY FIXED: Open analysis map popup window with REAL biomarker data."""
        print(f"Opening popup for {map_type} map")

        # Get the appropriate map data using original methods
        map_data = None

        if map_type == 'rgb':
            # RGB view - use the captured RGB image
            if hasattr(self, 'rgb_image_display') and self.rgb_image_display is not None:
                map_data = self.rgb_image_display
            elif hasattr(self, 'object_image') and self.object_image is not None:
                # Convert object image to RGB for display
                try:
                    map_data = self.create_rgb_visualization(self.object_image)
                except Exception as e:
                    print(f"Error creating RGB visualization: {e}")

        elif map_type == 'melanin':
            # ACTUALLY FIXED: Use the generated melanin map
            if hasattr(self, 'melanin_map') and self.melanin_map is not None:
                map_data = self.melanin_map
                print("Using generated melanin map for popup")
            else:
                print("No melanin map available - generating now...")
                self.generate_biomarker_maps_after_capture()
                if hasattr(self, 'melanin_map') and self.melanin_map is not None:
                    map_data = self.melanin_map

        elif map_type == 'hemoglobin':
            # ACTUALLY FIXED: Use the generated hemoglobin map
            if hasattr(self, 'hemoglobin_map') and self.hemoglobin_map is not None:
                map_data = self.hemoglobin_map
                print("Using generated hemoglobin map for popup")
            else:
                print("No hemoglobin map available - generating now...")
                self.generate_biomarker_maps_after_capture()
                if hasattr(self, 'hemoglobin_map') and self.hemoglobin_map is not None:
                    map_data = self.hemoglobin_map

        elif map_type == 'erythema':
            # ACTUALLY FIXED: Use the generated erythema map
            if hasattr(self, 'redness_map') and self.redness_map is not None:
                map_data = self.redness_map
                print("Using generated erythema map for popup")
            else:
                print("No erythema map available - generating now...")
                self.generate_biomarker_maps_after_capture()
                if hasattr(self, 'redness_map') and self.redness_map is not None:
                    map_data = self.redness_map
                else:
                    print("Failed to generate erythema map - using fallback")
                    map_data = None

        # Create popup window with real data (or None for error display)
        popup = AnalysisMapPopup(self.root, map_type, self, map_data)
        popup.show()

    # Override original display methods to work with enhanced UI
    def _display_image_on_canvas(self, image_data, canvas, is_raw_mosaic=False):
        """Override original display method to work with enhanced UI."""
        if not canvas.winfo_exists():
            return

        # Call original method
        super()._display_image_on_canvas(image_data, canvas, is_raw_mosaic)

        # Also update split canvas if in split mode
        if hasattr(self, 'split_live_canvas') and canvas == self.raw_canvas and self.current_step > 1:
            try:
                # Copy the image to split canvas
                if hasattr(self, 'raw_photo_image'):
                    canvas_w = self.split_live_canvas.winfo_width()
                    canvas_h = self.split_live_canvas.winfo_height()
                    if canvas_w > 1 and canvas_h > 1:
                        self.split_live_canvas.delete("all")
                        self.split_live_canvas.create_image(canvas_w//2, canvas_h//2,
                                                            image=self.raw_photo_image, anchor=tk.CENTER)
            except Exception as e:
                print(f"Error updating split canvas: {e}")

    def add_custom_equations_section(self, parent):
        """Add custom equations section from researcher interface."""
        try:
            # Import equation transfer functionality
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(__file__)))
            from equation_transfer import EquationTransfer

            self.equation_transfer = EquationTransfer()

            # Custom equations header
            custom_header = tk.Label(parent,
                                     text="Custom Equations",
                                     font=('Segoe UI', 12, 'bold'),
                                     fg=self.COLORS['text_dark'],
                                     bg=self.COLORS['white'])
            custom_header.pack(pady=(20, 10))

            # Refresh button
            refresh_frame = tk.Frame(parent, bg=self.COLORS['white'])
            refresh_frame.pack(fill=tk.X, padx=20, pady=5)

            refresh_btn = tk.Button(refresh_frame,
                                    text="Refresh Equations",
                                    font=('Segoe UI', 9),
                                    bg=self.COLORS['primary_blue'],
                                    fg='white',
                                    relief='solid',
                                    borderwidth=1,
                                    padx=10, pady=5,
                                    command=self.refresh_custom_equations)
            refresh_btn.pack(fill=tk.X)

            # Frame for custom equation buttons
            self.custom_equations_frame = tk.Frame(
                parent, bg=self.COLORS['white'])
            self.custom_equations_frame.pack(fill=tk.X, padx=20, pady=5)

            # Load available equations
            self.refresh_custom_equations()

        except Exception as e:
            print(f"Error adding custom equation controls: {e}")

    def refresh_custom_equations(self):
        """Refresh the list of available custom equations."""
        try:
            # Clear existing buttons and button list
            for widget in self.custom_equations_frame.winfo_children():
                widget.destroy()

            # Clear the button list to avoid stale references
            self.custom_equation_buttons = []

            # Get available equations
            equations = self.equation_transfer.get_available_equations()

            if not equations:
                no_eq_label = tk.Label(self.custom_equations_frame,
                                       text="No custom equations available.\nUse researcher interface to create equations.",
                                       font=('Segoe UI', 8),
                                       fg=self.COLORS['text_gray'],
                                       bg=self.COLORS['white'])
                no_eq_label.pack(pady=10)
                return

            # Create buttons for each equation (limit to 5 most recent)
            for i, equation_data in enumerate(equations[:5]):
                equation_name = equation_data['equation_name']
                equation = equation_data['equation']
                colormap = equation_data.get('colormap', 'viridis')
                description = equation_data.get('description', '')

                print(f"DEBUG: Creating button for equation: {equation_name}")
                print(f"DEBUG: Equation: {equation}")
                print(f"DEBUG: Colormap: {colormap}")

                # Create button with equation name
                btn_text = f"🧮 {equation_name}"

                # Create command function
                def make_command(eq, name, cmap, desc, eq_id):
                    def command():
                        print(f"DEBUG: Button clicked for equation: {name}")
                        self.apply_custom_equation(eq, name, cmap, desc, eq_id)
                    return command

                btn = tk.Button(self.custom_equations_frame,
                                text=btn_text,
                                font=('Segoe UI', 9),
                                bg='#E6F3FF',  # Light blue background
                                fg=self.COLORS['text_dark'],
                                relief='solid',
                                borderwidth=1,
                                padx=10, pady=5,
                                state='disabled',  # Initially disabled until capture
                                command=make_command(equation, equation_name, colormap, description, equation_data['equation_id']))
                btn.pack(fill=tk.X, pady=1)

                print(f"DEBUG: Button created with text: {btn_text}")

                # Store button reference for enabling/disabling
                self.custom_equation_buttons.append(btn)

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
            print(f"DEBUG: Custom equation button clicked: {equation_name}")
            print(f"DEBUG: Checking hypercube availability...")

            if self.hypercube is None:
                print("DEBUG: No hypercube available")
                messagebox.showerror(
                    "Error", "No hyperspectral image captured.\nPlease capture an image first.")
                return

            print(f"DEBUG: Hypercube shape: {self.hypercube.shape}")
            print(f"DEBUG: Checking biomarker_analyzer availability...")

            if not hasattr(self, 'biomarker_analyzer') or self.biomarker_analyzer is None:
                print("DEBUG: biomarker_analyzer not available, creating new one...")
                from biomarker_analyzer import BiomarkerAnalyzer
                self.biomarker_analyzer = BiomarkerAnalyzer()

            print(
                f"DEBUG: biomarker_analyzer available: {self.biomarker_analyzer}")
            print(f"Applying custom equation: {equation_name}")
            print(f"Equation: {equation}")
            print(f"Colormap: {colormap}")

            # Apply the custom equation using biomarker analyzer
            result_map = self.biomarker_analyzer.apply_custom_equation(
                self.hypercube, equation, equation_name, colormap
            )

            print(
                f"DEBUG: Result map shape: {result_map.shape if result_map is not None else 'None'}")

            if result_map is None:
                print("DEBUG: Failed to apply equation")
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

            # Show in popup window (using the existing popup system)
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
        """Show custom equation results in a clean popup window."""
        try:
            # Create popup window
            popup = tk.Toplevel(self.root)
            popup.title(f"Custom Analysis: {equation_name}")
            popup.geometry("800x700")  # Optimized size for clean layout
            popup.configure(bg='white')
            popup.grab_set()

            # Main frame
            main_frame = tk.Frame(popup, bg='white')
            main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

            # Analysis canvas - centered and clean
            analysis_canvas = tk.Canvas(
                main_frame, bg='white', highlightthickness=0)
            analysis_canvas.pack(fill=tk.BOTH, expand=True)

            # Convert PIL image to PhotoImage and display centered
            photo = ImageTk.PhotoImage(visualization)

            # Center the image in the canvas
            def center_image():
                canvas_width = analysis_canvas.winfo_width()
                canvas_height = analysis_canvas.winfo_height()
                if canvas_width > 1 and canvas_height > 1:
                    analysis_canvas.delete("all")
                    x = canvas_width // 2
                    y = canvas_height // 2
                    analysis_canvas.create_image(x, y, image=photo)

            # Initial centering and bind to resize events
            popup.after(100, center_image)
            analysis_canvas.bind('<Configure>', lambda e: center_image())
            analysis_canvas.image = photo  # Keep a reference

            # Add hover functionality for pixel values
            self.setup_custom_popup_hover(analysis_canvas, result_map, popup)

            # Close button at bottom
            close_btn = tk.Button(main_frame, text="Close", command=popup.destroy,
                                  font=('Segoe UI', 12), bg='lightgray', padx=20, pady=5)
            close_btn.pack(pady=(10, 0))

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

    def enable_custom_equation_buttons(self):
        """Enable custom equation buttons after image capture."""
        try:
            print("DEBUG: Attempting to enable custom equation buttons...")
            if hasattr(self, 'custom_equation_buttons') and self.custom_equation_buttons:
                print(
                    f"DEBUG: Found {len(self.custom_equation_buttons)} custom equation buttons")
                valid_buttons = []
                for i, btn in enumerate(self.custom_equation_buttons):
                    try:
                        # Check if button is still valid
                        btn_text = btn['text']
                        btn.config(state='normal')
                        valid_buttons.append(btn)
                        print(f"DEBUG: Enabled button {i}: {btn_text}")
                    except tk.TclError as e:
                        print(f"DEBUG: Button {i} is no longer valid: {e}")
                        continue
                # Update the list to only contain valid buttons
                self.custom_equation_buttons = valid_buttons
            else:
                print("DEBUG: No custom_equation_buttons found or list is empty")
        except Exception as e:
            print(f"Error enabling custom equation buttons: {e}")
            import traceback
            traceback.print_exc()

    def disable_custom_equation_buttons(self):
        """Disable custom equation buttons when no image is captured."""
        try:
            if hasattr(self, 'custom_equation_buttons'):
                for btn in self.custom_equation_buttons:
                    btn.config(state='disabled')
        except Exception as e:
            print(f"Error disabling custom equation buttons: {e}")

# Popup window class for analysis maps


class AnalysisMapPopup:
    """Popup window for displaying analysis maps with interactive controls."""

    def __init__(self, parent, map_type, main_interface, map_data=None):
        """Initialize the popup window."""
        self.parent = parent
        self.map_type = map_type
        self.main_interface = main_interface
        self.map_data = map_data

        # Map configurations
        self.map_configs = {
            'rgb': {
                'title': 'RGB Image View',
                'icon': '',
                'description': 'RGB Color Image',
                'subtitle': 'Standard color representation',
                'color': '#2c5aa0'
            },
            'melanin': {
                'title': 'Melanin Map Analysis',
                'icon': '',
                'description': 'Melanin Concentration Map',
                'subtitle': 'Showing melanin distribution in skin tissue',
                'color': '#8b4513'
            },
            'hemoglobin': {
                'title': 'Hemoglobin Map Analysis',
                'icon': '',
                'description': 'Hemoglobin Distribution Map',
                'subtitle': 'Showing blood vessel and circulation patterns',
                'color': '#dc2626'
            },
            'erythema': {
                'title': 'Live Perfusion Map Analysis',
                'icon': '',
                'description': 'Live Perfusion Map',
                'subtitle': 'Showing blood flow and perfusion patterns',
                'color': '#ef4444'
            },
            'nerve': {
                'title': 'Nerve Visualization Analysis',
                'icon': '',
                'description': 'Nerve Fiber Distribution',
                'subtitle': 'Showing nerve fiber patterns and density',
                'color': '#8b5cf6'
            }
        }

        self.config = self.map_configs[map_type]
        self.transparency = 50  # Default transparency

        # Create popup window
        self.popup = None

    def show(self):
        """Show the popup window."""
        # Create toplevel window
        self.popup = tk.Toplevel(self.parent)
        self.popup.title(self.config['title'])
        self.popup.geometry("1000x800")  # Increased from 800x600
        self.popup.configure(bg='white')
        self.popup.resizable(True, True)

        # Make popup modal
        self.popup.transient(self.parent)
        self.popup.grab_set()

        # Center the popup
        self.center_popup()

        # Create popup content
        self.create_popup_content()

        # Handle close event
        self.popup.protocol("WM_DELETE_WINDOW", self.close_popup)

    def center_popup(self):
        """Center the popup window on the parent."""
        self.popup.update_idletasks()

        # Get parent window position and size
        parent_x = self.parent.winfo_x()
        parent_y = self.parent.winfo_y()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        # Calculate popup position - ENHANCED: Use actual 1000x800 size
        popup_width = 1000
        popup_height = 800
        x = parent_x + (parent_width - popup_width) // 2
        y = parent_y + (parent_height - popup_height) // 2

        self.popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")

    def create_popup_content(self):
        """Create the popup window content."""
        # Header
        header_frame = tk.Frame(self.popup, bg='white',
                                relief='solid', borderwidth=1)
        header_frame.pack(fill=tk.X, padx=0, pady=0)

        # Header content
        header_content = tk.Frame(header_frame, bg='white')
        header_content.pack(fill=tk.X, padx=20, pady=15)

        # Title
        title_label = tk.Label(header_content,
                               text=self.config['title'],
                               font=('Segoe UI', 16, 'bold'),
                               fg=self.config['color'],
                               bg='white')
        title_label.pack(side=tk.LEFT)

        # Close button
        close_btn = tk.Button(header_content,
                              text="×",
                              font=('Arial', 16, 'bold'),
                              fg='#6b7280',
                              bg='white',
                              relief='flat',
                              width=3, height=1,
                              command=self.close_popup)
        close_btn.pack(side=tk.RIGHT)

        # Main content area
        main_frame = tk.Frame(self.popup, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Analysis canvas
        canvas_frame = tk.Frame(main_frame, bg='black',
                                relief='solid', borderwidth=2)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.analysis_canvas = tk.Canvas(
            canvas_frame, bg='black', cursor='crosshair')
        self.analysis_canvas.pack(fill=tk.BOTH, expand=True)

        # ENHANCED: Add hover functionality for pixel information
        self.analysis_canvas.bind('<Motion>', self.on_mouse_move)
        self.analysis_canvas.bind('<Leave>', self.on_mouse_leave)
        self.tooltip = None  # For pixel information tooltip

        # ACTUALLY FIXED: Display data if available
        if self.map_data is not None:
            print(f"Displaying real {self.map_type} data in popup")
            self.display_real_analysis()
        else:
            print(f"No {self.map_type} data available - showing placeholder")
            self.display_placeholder()

        # Controls
        controls_frame = tk.Frame(
            self.popup, bg='#f8fafc', relief='solid', borderwidth=1)
        controls_frame.pack(fill=tk.X, padx=0, pady=0)

        controls_content = tk.Frame(controls_frame, bg='#f8fafc')
        controls_content.pack(fill=tk.X, padx=20, pady=15)

        # ENHANCED: Add transparency control (compact design)
        transparency_frame = tk.Frame(controls_content, bg='#f8fafc')
        transparency_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        transparency_label = tk.Label(transparency_frame, text="Transparency:",
                                      font=('Segoe UI', 9), bg='#f8fafc', fg='#374151')
        transparency_label.pack(side=tk.LEFT, padx=(0, 5))

        self.transparency_var = tk.IntVar(value=50)
        self.transparency_scale = tk.Scale(transparency_frame, from_=0, to=100,
                                           orient=tk.HORIZONTAL, variable=self.transparency_var,
                                           font=('Segoe UI', 8), bg='#f8fafc', fg='#374151',
                                           length=150, width=15, sliderlength=20,
                                           command=self.on_transparency_change)
        self.transparency_scale.pack(side=tk.LEFT, padx=(0, 5))

        self.transparency_value_label = tk.Label(transparency_frame, text="50%",
                                                 font=('Segoe UI', 9), bg='#f8fafc', fg='#374151')
        self.transparency_value_label.pack(side=tk.LEFT)

        # Save button
        save_btn = tk.Button(controls_content,
                             text="💾 Save Map",
                             font=('Segoe UI', 9),
                             bg='#10b981',
                             fg='white',
                             relief='flat',
                             padx=12, pady=6,
                             command=self.save_map)
        save_btn.pack(side=tk.RIGHT)

    def display_real_analysis(self):
        """CHROMOPHORE ANALYSIS: Display chromophore data with professional visualization."""
        try:
            print(f"Converting {self.map_type} data for display...")

            # Check if we have chromophore analysis results for enhanced visualization
            if (hasattr(self.main_interface, 'chromophore_scale') and
                hasattr(self.main_interface, 'chromophore_mask') and
                    self.map_type in ['melanin', 'hemoglobin']):

                print(f"Using chromophore visualization for {self.map_type}")

                # Get chromophore analysis parameters - ENHANCED: Use composite-specific scale
                composite_name = f"Composite {self.map_type.title()}"
                if (hasattr(self.main_interface, 'composite_scales') and
                        composite_name in self.main_interface.composite_scales):
                    # Use composite scale
                    scale = self.main_interface.composite_scales[composite_name]
                    print(
                        f"Using composite-specific scale for {composite_name}: {scale}")
                else:
                    scale = self.main_interface.chromophore_scale  # Fallback to individual scale
                    print(f"Using individual chromophore scale: {scale}")

                mask = self.main_interface.chromophore_mask

                # Create professional chromophore visualization
                map_name = f"Composite {self.map_type.title()}"
                colormap = 'jet'  # Use jet colormap like in the original analysis

                # Use the biomarker analyzer's chromophore visualization
                if hasattr(self.main_interface, 'biomarker_analyzer'):
                    pil_image = self.main_interface.biomarker_analyzer.create_chromophore_visualization(
                        self.map_data, map_name, colormap, scale, mask
                    )

                    if pil_image is not None:
                        # Resize for canvas - ENHANCED: Larger canvas size
                        canvas_width = 900  # Increased from 760
                        canvas_height = 600  # Increased from 400
                        pil_image = pil_image.resize(
                            (canvas_width, canvas_height), Image.Resampling.LANCZOS)

                        # Convert to PhotoImage
                        self.analysis_photo = ImageTk.PhotoImage(pil_image)

                        # Display on canvas
                        self.analysis_canvas.create_image(canvas_width//2, canvas_height//2,
                                                          image=self.analysis_photo, anchor=tk.CENTER)

                        print(
                            f"Successfully displayed {self.map_type} chromophore analysis")
                        return
                    else:
                        print(
                            "Chromophore visualization failed, falling back to standard display")
                else:
                    print(
                        "Biomarker analyzer not available, falling back to standard display")

            # Fallback to standard visualization
            print(f"Using standard visualization for {self.map_type}")

            # Convert to displayable format
            if isinstance(self.map_data, Image.Image):
                pil_image = self.map_data
                print("Data is already PIL Image")
            elif isinstance(self.map_data, np.ndarray):
                print(
                    f"Converting numpy array: shape={self.map_data.shape}, dtype={self.map_data.dtype}")

                # Handle different array formats
                if len(self.map_data.shape) == 3:
                    # Multi-channel image
                    if self.map_data.shape[2] == 3:
                        # RGB image
                        if self.map_data.dtype != np.uint8:
                            normalized = cv2.normalize(
                                self.map_data, None, 0, 255, cv2.NORM_MINMAX)
                            pil_image = Image.fromarray(
                                normalized.astype(np.uint8))
                        else:
                            pil_image = Image.fromarray(self.map_data)
                    else:
                        # Take first channel for display
                        single_channel = self.map_data[:, :, 0]
                        normalized = cv2.normalize(
                            single_channel, None, 0, 255, cv2.NORM_MINMAX)
                        pil_image = Image.fromarray(
                            normalized.astype(np.uint8))
                elif len(self.map_data.shape) == 2:
                    # Single channel image - apply colormap for biomarker visualization
                    if self.map_type in ['melanin', 'hemoglobin', 'erythema']:
                        # Apply appropriate colormap
                        import matplotlib.pyplot as plt
                        import matplotlib.cm as cm

                        # Normalize data
                        normalized_data = cv2.normalize(
                            self.map_data, None, 0, 1, cv2.NORM_MINMAX, dtype=cv2.CV_32F)

                        # Apply colormap
                        if self.map_type == 'melanin':
                            cmap = cm.copper  # Brown tones for melanin
                        elif self.map_type == 'hemoglobin':
                            cmap = cm.Reds   # Red tones for blood
                        else:  # erythema
                            # Red tones for perfusion (consistent with live preview)
                            cmap = cm.Reds

                        colored_data = cmap(normalized_data)
                        rgb_data = (colored_data[:, :, :3]
                                    * 255).astype(np.uint8)
                        pil_image = Image.fromarray(rgb_data)
                    else:
                        # Grayscale for other types
                        normalized = cv2.normalize(
                            self.map_data, None, 0, 255, cv2.NORM_MINMAX)
                        pil_image = Image.fromarray(
                            normalized.astype(np.uint8))
                else:
                    print(f"Unsupported array shape: {self.map_data.shape}")
                    self.display_placeholder()
                    return

                print("Successfully converted numpy array to PIL Image")
            else:
                print(f"Unsupported data type: {type(self.map_data)}")
                self.display_placeholder()
                return

            # Resize for canvas - ENHANCED: Larger canvas size
            canvas_width = 900  # Increased from 760
            canvas_height = 600  # Increased from 400
            pil_image = pil_image.resize(
                (canvas_width, canvas_height), Image.Resampling.LANCZOS)

            # ENHANCED: RGB Overlay System - Generate composite image
            composite_image = self.create_rgb_overlay(pil_image)

            # Convert to PhotoImage
            self.analysis_photo = ImageTk.PhotoImage(composite_image)

            # Display on canvas
            self.analysis_canvas.create_image(canvas_width//2, canvas_height//2,
                                              image=self.analysis_photo, anchor=tk.CENTER)

            print(f"Successfully displayed {self.map_type} analysis data")

        except Exception as e:
            print(f"Error displaying real analysis: {e}")
            import traceback
            traceback.print_exc()
            self.display_placeholder()

    def display_placeholder(self):
        """Display placeholder content when no real data is available."""
        self.analysis_canvas.create_text(450, 300,  # Updated for larger canvas (900x600)
                                         text=f"{self.config['icon']} {self.config['description']}\n{self.config['subtitle']}\n\nNo analysis data available",
                                         fill='white',
                                         font=('Segoe UI', 14),
                                         justify=tk.CENTER)

    def save_map(self):
        """Save the current analysis map."""
        print(f"Saving {self.map_type} map")

        if self.map_data is not None:
            try:
                # Save using original interface's save methods
                if hasattr(self.main_interface, 'save_rgb_and_hypercube'):
                    self.main_interface.save_rgb_and_hypercube()
                    messagebox.showinfo("Map Saved",
                                        f"{self.config['description']} has been saved")
                else:
                    messagebox.showinfo("Save", "Map data processed")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save map: {e}")
        else:
            messagebox.showwarning("No Data", "No analysis data to save.")

    def on_mouse_move(self, event):
        """Handle mouse movement for pixel information display."""
        try:
            # Get canvas coordinates relative to canvas widget
            canvas_x = self.analysis_canvas.canvasx(event.x)
            canvas_y = self.analysis_canvas.canvasy(event.y)

            # Calculate pixel coordinates in the image - FIXED: Proper coordinate mapping
            canvas_width = 900
            canvas_height = 600

            # Only show tooltip if cursor is within the image area
            if 0 <= canvas_x <= canvas_width and 0 <= canvas_y <= canvas_height:
                # Convert canvas coordinates to image pixel coordinates
                if hasattr(self, 'map_data') and self.map_data is not None:
                    img_height, img_width = self.map_data.shape[:2]

                    # FIXED: Proper coordinate scaling
                    pixel_x = int((canvas_x / canvas_width) * img_width)
                    pixel_y = int((canvas_y / canvas_height) * img_height)

                    # Ensure pixel coordinates are within image bounds
                    pixel_x = max(0, min(pixel_x, img_width - 1))
                    pixel_y = max(0, min(pixel_y, img_height - 1))

                    # Get pixel value from original map data
                    if len(self.map_data.shape) == 2:  # Grayscale/single channel
                        pixel_value = self.map_data[pixel_y, pixel_x]
                        tooltip_text = f"({pixel_x}, {pixel_y})\nValue: {pixel_value:.4f}"
                    elif len(self.map_data.shape) == 3:  # Multi-channel
                        # Single channel stored as 3D
                        if self.map_data.shape[2] == 1:
                            pixel_value = self.map_data[pixel_y, pixel_x, 0]
                            tooltip_text = f"({pixel_x}, {pixel_y})\nValue: {pixel_value:.4f}"
                        else:  # RGB or multi-channel
                            pixel_value = self.map_data[pixel_y, pixel_x]
                            if len(pixel_value) == 3:  # RGB
                                tooltip_text = f"({pixel_x}, {pixel_y})\nRGB: ({pixel_value[0]:.0f}, {pixel_value[1]:.0f}, {pixel_value[2]:.0f})"
                            else:
                                tooltip_text = f"({pixel_x}, {pixel_y})\nValue: {pixel_value}"

                    self.show_tooltip(event.x_root, event.y_root, tooltip_text)
                else:
                    # No map data - show canvas coordinates only
                    tooltip_text = f"Canvas: ({int(canvas_x)}, {int(canvas_y)})"
                    self.show_tooltip(event.x_root, event.y_root, tooltip_text)
            else:
                # Cursor outside image area
                self.hide_tooltip()

        except Exception as e:
            print(f"Error in mouse move handler: {e}")

    def on_mouse_leave(self, event):
        """Handle mouse leaving canvas."""
        self.hide_tooltip()

    def show_tooltip(self, x, y, text):
        """Show tooltip with pixel information."""
        self.hide_tooltip()  # Hide any existing tooltip

        self.tooltip = tk.Toplevel(self.popup)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x+10}+{y+10}")

        label = tk.Label(self.tooltip, text=text,
                         background='yellow', foreground='black',
                         font=('Segoe UI', 9), padx=5, pady=2)
        label.pack()

    def hide_tooltip(self):
        """Hide the tooltip."""
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

    def on_transparency_change(self, value):
        """Handle transparency slider change."""
        try:
            # Update transparency value label
            self.transparency_value_label.config(text=f"{value}%")

            # Regenerate display with new transparency
            if hasattr(self, 'map_data') and self.map_data is not None:
                self.display_real_analysis()

        except Exception as e:
            print(f"Error updating transparency: {e}")

    def create_rgb_overlay(self, biomarker_image):
        """Create RGB base with biomarker overlay using transparency."""
        try:
            # Generate RGB base from hypercube
            rgb_base = self.generate_rgb_base()

            # If no RGB base available, return biomarker image as-is
            if rgb_base is None:
                return biomarker_image

            # Ensure both images are same size
            biomarker_image = biomarker_image.resize(
                rgb_base.size, Image.Resampling.LANCZOS)

            # Convert to RGBA for blending
            if rgb_base.mode != 'RGBA':
                rgb_base = rgb_base.convert('RGBA')
            if biomarker_image.mode != 'RGBA':
                biomarker_image = biomarker_image.convert('RGBA')

            # Get transparency value (0-100) and convert to alpha (0-255)
            transparency = self.transparency_var.get()
            alpha = int((transparency / 100.0) * 255)

            # Create overlay with transparency
            overlay = Image.new('RGBA', rgb_base.size, (0, 0, 0, 0))
            overlay.paste(biomarker_image, (0, 0))

            # Apply alpha to overlay
            overlay_array = np.array(overlay)
            overlay_array[:, :, 3] = alpha  # Set alpha channel
            overlay = Image.fromarray(overlay_array)

            # Composite the images
            composite = Image.alpha_composite(rgb_base, overlay)

            # Convert back to RGB for display
            return composite.convert('RGB')

        except Exception as e:
            print(f"Error creating RGB overlay: {e}")
            return biomarker_image  # Return original on error

    def generate_rgb_base(self):
        """Generate RGB base image from hypercube."""
        try:
            # Get hypercube from main interface
            if hasattr(self.main_interface, 'hypercube') and self.main_interface.hypercube is not None:
                hypercube = self.main_interface.hypercube

                # Use standard RGB bands (adjust indices as needed)
                # Assuming bands 15, 9, 2 for RGB (or similar)
                if hypercube.shape[0] >= 16:  # Ensure we have enough bands
                    red_band = hypercube[15, :,
                                         :] if hypercube.shape[0] > 15 else hypercube[-1, :, :]
                    green_band = hypercube[9, :,
                                           :] if hypercube.shape[0] > 9 else hypercube[hypercube.shape[0]//2, :, :]
                    blue_band = hypercube[2, :,
                                          :] if hypercube.shape[0] > 2 else hypercube[0, :, :]

                    # Normalize each band
                    red_norm = cv2.normalize(
                        red_band, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
                    green_norm = cv2.normalize(
                        green_band, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
                    blue_norm = cv2.normalize(
                        blue_band, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

                    # Stack to create RGB
                    rgb_array = np.stack(
                        [red_norm, green_norm, blue_norm], axis=2)

                    return Image.fromarray(rgb_array)

            return None

        except Exception as e:
            print(f"Error generating RGB base: {e}")
            return None

    def on_transparency_change(self, value):
        """Handle transparency slider change."""
        try:
            # Update transparency value label
            self.transparency_value_label.config(text=f"{value}%")

            # Refresh display with new transparency
            if hasattr(self, 'analysis_photo') and self.map_data is not None:
                self.refresh_display()

        except Exception as e:
            print(f"Error in transparency change: {e}")

    def refresh_display(self):
        """Refresh the display with current transparency settings."""
        try:
            # Clear canvas
            self.analysis_canvas.delete("all")

            # Redisplay with current settings
            self.display_real_analysis()

        except Exception as e:
            print(f"Error refreshing display: {e}")

    def close_popup(self):
        """Close the popup window."""
        if self.popup:
            self.popup.grab_release()
            self.popup.destroy()
            self.popup = None

# Main entry point


def main():
    """Main entry point for the enhanced GUI interface."""
    try:
        # Create root window
        root = tk.Tk()

        # Create and run the enhanced GUI interface
        interface = EnhancedGUIInterface(root)

        # Run the interface
        root.mainloop()

    except Exception as e:
        print(f"Error running enhanced GUI interface: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
