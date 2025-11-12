import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import cv2
from PIL import Image, ImageTk
import os
import json
import logging
import threading
import time
import queue
import traceback
from datetime import datetime

# Import from clean organized structure
import os

from doctor_interfaces.basic_doctor_interface import XimeaCamera
from src.hyperspectral_preprocessor import CameraConfig, HyperspectralPreprocessor
from src.biomarker_analyzer import BiomarkerAnalyzer
from equation_transfer import EquationTransfer


class ResearcherInterface:

    def __init__(self, root, xml_path=None):
        self.root = root
        self.root.title("BioSpectraX Lab-Researcher Interface")
        # self.root.geometry("1600x1000")

        # Start maximized
        try:
            self.root.state('zoomed')   # Windows / some Linux
        except:
            w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")

        self.root.configure(bg='white')

        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        self.logger.info("Phase 1 researcher interface initialized")

        # FIXED: Store xml_path
        self.xml_path = xml_path

        # Initialize camera and processing components (EXACT SAME AS DOCTOR INTERFACE)
        self.camera = None
        self.camera_connected = False

        # CRITICAL FIX: Initialize CameraConfig and pass to preprocessor (SAME AS DOCTOR INTERFACE)
        self.config = CameraConfig(xml_path)
        self.preprocessor = HyperspectralPreprocessor(self.config)
        self.biomarker_analyzer = None

        # Preview and capture variables (EXACT SAME AS DOCTOR INTERFACE)
        self.preview_running = False
        self.preview_thread = None
        self.preview_stop_event = threading.Event()
        self.queue = queue.Queue()

        # Image data variables (EXACT SAME AS DOCTOR INTERFACE)
        self.raw_image = None
        self.hypercube = None
        self.white_ref = None
        self.dark_ref = None

        # Camera settings (EXACT SAME AS DOCTOR INTERFACE)
        self.FIXED_EXPOSURE = 50000  # microseconds
        self.FIXED_GAIN = 0.0        # dB

        # Directories (EXACT SAME AS DOCTOR INTERFACE)
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.reference_dir = os.path.join(self.base_dir, "references")
        self.capture_dir = os.path.join(self.base_dir, "captured_images")
        self.results_dir = os.path.join(self.base_dir, "analysis_results")

        # Create directories
        for directory in [self.reference_dir, self.capture_dir, self.results_dir]:
            os.makedirs(directory, exist_ok=True)

        # Researcher-specific variables
        self.current_band = 0
        # Default RGB band assignment (same as doctor interface)
        self.rgb_bands = [15, 7, 1]
        self.spectral_signatures = []
        self.equation_text = ""
        self.algorithm_result = None

        # GUI variables
        self.main_tab_var = tk.StringVar(value="camera")
        self.sub_tab_var = tk.StringVar(value="analyzer")

        # Initialize components
        self._initialize_camera_and_preprocessor()
        self._create_gui()
        self._start_queue_processor()

        # Auto-load references if available
        self.try_load_references()

        # NEW: Setup equation monitoring for transfer feature
        self.root.after(1000, self.setup_equation_monitoring)

        self.logger.info("Researcher interface initialization complete")

    def _initialize_camera_and_preprocessor(self):
        """Initialize camera and preprocessor (EXACT SAME AS DOCTOR INTERFACE)"""
        try:
            # Initialize camera
            self.camera = XimeaCamera(
                width=2048,
                height=1088,
                exposure=self.FIXED_EXPOSURE,
                gain=self.FIXED_GAIN
            )

            # Initialize biomarker analyzer
            self.biomarker_analyzer = BiomarkerAnalyzer()

            self.logger.info("Camera and preprocessor initialized")

        except Exception as e:
            self.logger.error(f"Error initializing components: {e}")
            messagebox.showerror("Initialization Error",
                                 f"Failed to initialize components: {e}")

    def _create_gui(self):
        """Create the main GUI following HTML design"""
        # Header
        self._create_header()

        # Main tabs
        self._create_main_tabs()

        # Tab contents
        self._create_camera_tab()
        self._create_experiment_tab()

        # Status bar
        self._create_status_bar()

    def _create_header(self):
        """Create header section"""
        header_frame = tk.Frame(self.root, bg='white')
        header_frame.pack(fill='x', padx=20, pady=0)

        title_label = tk.Label(
            header_frame,
            text="BioSpectraX Lab-Researcher Interface",
            font=('Segoe UI', 24, 'bold'),
            fg='#1e40af',
            bg='white'
        )
        title_label.pack(pady=0)

        subtitle_label = tk.Label(
            header_frame,
            text="Advanced Analysis and Algorithm Development",
            font=('Segoe UI', 12),
            fg='#666666',
            bg='white'
        )
        subtitle_label.pack(pady=(0, 0))

    def _create_main_tabs(self):
        """Create main tab buttons"""
        tab_frame = tk.Frame(self.root, bg='white')
        tab_frame.pack(fill='x', padx=20, pady=8)

        # Center the tabs
        center_frame = tk.Frame(tab_frame, bg='white')
        center_frame.pack()

        # Camera Control & Capture tab
        self.camera_tab_btn = tk.Button(
            center_frame,
            text="Camera Control & Capture",
            font=('Segoe UI', 12, 'bold'),
            width=25,
            height=2,
            command=lambda: self._switch_main_tab("camera"),
            relief='flat',
            cursor='hand2'
        )
        self.camera_tab_btn.pack(side='left', padx=5)

        # Experiment and Update tab
        self.experiment_tab_btn = tk.Button(
            center_frame,
            text="Experiment and Update",
            font=('Segoe UI', 12, 'bold'),
            width=25,
            height=2,
            command=lambda: self._switch_main_tab("experiment"),
            relief='flat',
            cursor='hand2'
        )
        self.experiment_tab_btn.pack(side='left', padx=5)

        # Update tab appearance
        self._update_main_tab_appearance()

    def _switch_main_tab(self, tab_name):
        """Switch between main tabs"""
        self.main_tab_var.set(tab_name)
        self._update_main_tab_appearance()
        self._show_main_tab_content()

    def _update_main_tab_appearance(self):
        """Update main tab button appearance"""
        current_tab = self.main_tab_var.get()

        # Camera tab
        if current_tab == "camera":
            self.camera_tab_btn.configure(
                bg='#1e40af', fg='white', activebackground='#1d4ed8')
            self.experiment_tab_btn.configure(
                bg='#e5e7eb', fg='#374151', activebackground='#d1d5db')
        else:
            self.camera_tab_btn.configure(
                bg='#e5e7eb', fg='#374151', activebackground='#d1d5db')
            self.experiment_tab_btn.configure(
                bg='#1e40af', fg='white', activebackground='#1d4ed8')

    def _create_camera_tab(self):
        """Create camera control and capture tab"""
        self.camera_content = tk.Frame(self.root, bg='#f8fafc')

        # Main container
        main_container = tk.Frame(
            self.camera_content, bg='white')
        main_container.pack(fill='both', expand=True, padx=20, pady=10)

        # Three-column layout
        columns_frame = tk.Frame(main_container, bg='white')
        columns_frame.pack(fill='both', expand=True, padx=20, pady=10)

        # Left column - Calibration
        self._create_calibration_panel(columns_frame)

        # Center column - Live Preview
        self._create_preview_panel(columns_frame)

        # Right column - Camera Settings
        self._create_camera_settings_panel(columns_frame)

    def _create_calibration_panel(self, parent):
        """Create calibration panel (left column)"""
        cal_frame = tk.LabelFrame(
            parent,
            text="Calibration",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        cal_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))

        # Connect camera button
        self.connect_btn = tk.Button(
            cal_frame,
            text="Connect Camera",
            font=('Segoe UI', 10, 'bold'),
            bg='#10b981',
            fg='white',
            activebackground='#059669',
            command=self.connect_camera,
            relief='flat',
            cursor='hand2',
            height=2
        )
        self.connect_btn.pack(fill='x', padx=10, pady=10)

        # Reference capture buttons
        tk.Label(cal_frame, text="Reference Capture:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(10, 5))

        self.dark_ref_btn = tk.Button(
            cal_frame,
            text="Capture Dark Reference",
            font=('Segoe UI', 9),
            bg='#374151',
            fg='white',
            activebackground='#1f2937',
            command=self.capture_dark,
            relief='flat',
            cursor='hand2',
            state='disabled'
        )
        self.dark_ref_btn.pack(fill='x', padx=10, pady=5)

        self.white_ref_btn = tk.Button(
            cal_frame,
            text="Capture White Reference",
            font=('Segoe UI', 9),
            bg='#6b7280',
            fg='white',
            activebackground='#4b5563',
            command=self.capture_white,
            relief='flat',
            cursor='hand2',
            state='disabled'
        )
        self.white_ref_btn.pack(fill='x', padx=10, pady=5)

        # Load reference buttons
        tk.Label(cal_frame, text="Load References:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(20, 5))

        load_dark_btn = tk.Button(
            cal_frame,
            text="Load Dark Reference",
            font=('Segoe UI', 9),
            bg='#6366f1',
            fg='white',
            activebackground='#4f46e5',
            command=self.load_dark,
            relief='flat',
            cursor='hand2'
        )
        load_dark_btn.pack(fill='x', padx=10, pady=5)

        load_white_btn = tk.Button(
            cal_frame,
            text="Load White Reference",
            font=('Segoe UI', 9),
            bg='#6366f1',
            fg='white',
            activebackground='#4f46e5',
            command=self.load_white,
            relief='flat',
            cursor='hand2'
        )
        load_white_btn.pack(fill='x', padx=10, pady=5)

        # Calibration status
        self.cal_status_label = tk.Label(
            cal_frame,
            text="❌ Calibration: Not Ready",
            font=('Segoe UI', 9),
            bg='white',
            fg='#dc2626'
        )
        self.cal_status_label.pack(pady=(20, 10))

    def _create_preview_panel(self, parent):
        """Create live preview panel (center column)"""
        preview_frame = tk.LabelFrame(
            parent,
            text="Live Preview",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        preview_frame.pack(side='left', fill='both', expand=True, padx=10)

        # Preview controls
        controls_frame = tk.Frame(preview_frame, bg='white')
        controls_frame.pack(fill='x', padx=10, pady=10)

        self.preview_btn = tk.Button(
            controls_frame,
            text="Start Live Preview",
            font=('Segoe UI', 10, 'bold'),
            bg='#059669',
            fg='white',
            activebackground='#047857',
            command=self.toggle_preview,
            relief='flat',
            cursor='hand2',
            state='disabled'
        )
        self.preview_btn.pack(side='left', padx=(0, 10))

        # Preview info
        self.preview_info_label = tk.Label(
            controls_frame,
            text="16-band • RGB Preview",
            font=('Segoe UI', 9),
            bg='white',
            fg='#6b7280',
        )
        self.preview_info_label.pack(side='left')

        # Preview canvas
        self.preview_canvas = tk.Canvas(
            preview_frame,
            bg='#1f2937',
            width=400,
            height=300,
            relief='sunken',
            bd=2
        )
        self.preview_canvas.pack(fill='both', expand=True, padx=10, pady=10)

        # Capture controls
        capture_frame = tk.Frame(preview_frame, bg='white')
        capture_frame.pack(fill='x', padx=10, pady=10)

        # Sample naming
        tk.Label(capture_frame, text="Sample Name:", font=(
            'Segoe UI', 9), bg='white').pack(side='left')
        self.sample_name_entry = tk.Entry(
            capture_frame, font=('Segoe UI', 9), width=15)
        self.sample_name_entry.pack(side='left', padx=(5, 10))
        self.sample_name_entry.insert(
            0, f"sample_{datetime.now().strftime('%H%M%S')}")

        self.capture_btn = tk.Button(
            capture_frame,
            text="Capture Image",
            font=('Segoe UI', 9, 'bold'),
            bg='#dc2626',
            fg='white',
            activebackground='#b91c1c',
            command=self.capture_object,
            relief='flat',
            cursor='hand2',
            state='disabled'
        )
        self.capture_btn.pack(side='right')

    def _create_camera_settings_panel(self, parent):
        """Create camera settings panel (right column)"""
        settings_frame = tk.LabelFrame(
            parent,
            text="Camera Settings",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        settings_frame.pack(side='right', fill='both',
                            expand=True, padx=(10, 0))

        # Exposure setting
        tk.Label(settings_frame, text="Exposure Time:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(10, 5))

        exposure_frame = tk.Frame(settings_frame, bg='white')
        exposure_frame.pack(fill='x', padx=10)

        self.exposure_var = tk.DoubleVar(
            value=self.FIXED_EXPOSURE/1000)  # Convert to ms for display
        self.exposure_scale = tk.Scale(
            exposure_frame,
            from_=1,
            to=100,
            orient='horizontal',
            variable=self.exposure_var,
            command=self._update_exposure,
            bg='white',
            font=('Segoe UI', 8)
        )
        self.exposure_scale.pack(fill='x')

        self.exposure_label = tk.Label(
            exposure_frame,
            text=f"{self.FIXED_EXPOSURE/1000:.1f} ms",
            font=('Segoe UI', 9),
            bg='white'
        )
        self.exposure_label.pack()

        # Gain setting
        tk.Label(settings_frame, text="Gain:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(20, 5))

        gain_frame = tk.Frame(settings_frame, bg='white')
        gain_frame.pack(fill='x', padx=10)

        self.gain_var = tk.DoubleVar(value=self.FIXED_GAIN)
        self.gain_scale = tk.Scale(
            gain_frame,
            from_=0,
            to=30,
            orient='horizontal',
            variable=self.gain_var,
            command=self._update_gain,
            bg='white',
            font=('Segoe UI', 8)
        )
        self.gain_scale.pack(fill='x')

        self.gain_label = tk.Label(
            gain_frame,
            text=f"{self.FIXED_GAIN:.1f} dB",
            font=('Segoe UI', 9),
            bg='white'
        )
        self.gain_label.pack()

        # Export options
        tk.Label(settings_frame, text="Export Options:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(30, 5))

        export_info = tk.Text(
            settings_frame,
            height=6,
            width=30,
            font=('Segoe UI', 8),
            bg='#f9fafb',
            relief='flat',
            wrap='word'
        )
        export_info.pack(fill='x', padx=10, pady=5)
        export_info.insert('1.0',
                           "BSQ Format: Band Sequential\n"
                           "HDR File: ENVI Header\n"
                           "TIFF: Raw Image Data\n"
                           "PNG: RGB Visualization\n"
                           "CSV: Spectral Data Export"
                           )
        export_info.configure(state='disabled')

    def _create_experiment_tab(self):
        """Create experiment and update tab"""
        self.experiment_content = tk.Frame(self.root, bg='white')

        # Sub-tabs for experiment
        self._create_sub_tabs()

        # Sub-tab contents
        self._create_analyzer_subtab()
        self._create_equation_subtab()

    def _create_sub_tabs(self):
        """Create sub-tabs for experiment section"""
        sub_tab_frame = tk.Frame(self.experiment_content, bg='white')
        sub_tab_frame.pack(fill='x', padx=20, pady=0)

        # Center the sub-tabs
        center_frame = tk.Frame(sub_tab_frame, bg='white')
        center_frame.pack()

        # Hyperspectral Analyzer sub-tab
        self.analyzer_subtab_btn = tk.Button(
            center_frame,
            text="Hyperspectral Analyzer",
            font=('Segoe UI', 11, 'bold'),
            width=22,
            height=1,
            command=lambda: self._switch_sub_tab("analyzer"),
            relief='flat',
            cursor='hand2'
        )
        self.analyzer_subtab_btn.pack(side='left', padx=5)

        # Equation Builder sub-tab
        self.equation_subtab_btn = tk.Button(
            center_frame,
            text="Equation Builder",
            font=('Segoe UI', 11, 'bold'),
            width=22,
            height=1,
            command=lambda: self._switch_sub_tab("equation"),
            relief='flat',
            cursor='hand2'
        )
        self.equation_subtab_btn.pack(side='left', padx=5)

        # Update sub-tab appearance
        self._update_sub_tab_appearance()

    def _switch_sub_tab(self, tab_name):
        """Switch between sub-tabs"""
        self.sub_tab_var.set(tab_name)
        self._update_sub_tab_appearance()
        self._show_sub_tab_content()

    def _update_sub_tab_appearance(self):
        """Update sub-tab button appearance"""
        current_tab = self.sub_tab_var.get()

        if current_tab == "analyzer":
            self.analyzer_subtab_btn.configure(
                bg='#3b82f6', fg='white', activebackground='#2563eb')
            self.equation_subtab_btn.configure(
                bg='#e5e7eb', fg='#374151', activebackground='#d1d5db')
        else:
            self.analyzer_subtab_btn.configure(
                bg='#e5e7eb', fg='#374151', activebackground='#d1d5db')
            self.equation_subtab_btn.configure(
                bg='#3b82f6', fg='white', activebackground='#2563eb')

    def _create_analyzer_subtab(self):
        """Create 4-panel hyperspectral analyzer"""
        self.analyzer_content = tk.Frame(
            self.experiment_content, bg='white')

        # Main container
        main_container = tk.Frame(self.analyzer_content, bg='white')
        main_container.pack(fill='both', expand=True, padx=20, pady=0)

        # Title
        title_label = tk.Label(
            main_container,
            text="4-Panel Hyperspectral Analyzer",
            font=('Segoe UI', 16, 'bold'),
            fg='#1e40af',
            bg='white'
        )
        title_label.pack(pady=(0, 0))

        # 2x2 grid for panels
        panels_frame = tk.Frame(main_container, bg='white')
        panels_frame.pack(fill='both', expand=True)

        # Configure grid weights
        panels_frame.grid_rowconfigure(0, weight=1)
        panels_frame.grid_rowconfigure(1, weight=1)
        panels_frame.grid_columnconfigure(0, weight=1)
        panels_frame.grid_columnconfigure(1, weight=1)

        # Top-left: Band Viewer
        self._create_band_viewer_panel(panels_frame)

        # Top-right: False Color Viewer
        self._create_false_color_panel(panels_frame)

        # Bottom-left: Band Histogram
        self._create_histogram_panel(panels_frame)

        # Bottom-right: Spectral Plot
        self._create_spectral_plot_panel(panels_frame)

    def _create_band_viewer_panel(self, parent):
        """Create band viewer panel (top-left)"""
        band_frame = tk.LabelFrame(
            parent,
            text="Band Viewer",
            font=('Segoe UI', 11, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        band_frame.grid(row=0, column=0, sticky='nsew',
                        padx=(0, 10), pady=(0, 0))

        # Band selection controls
        controls_frame = tk.Frame(band_frame, bg='white')
        controls_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(controls_frame, text="Band:", font=(
            'Segoe UI', 9), bg='white').pack(side='left')

        self.band_var = tk.IntVar(value=0)
        self.band_scale = tk.Scale(
            controls_frame,
            from_=0,
            to=15,
            orient='horizontal',
            variable=self.band_var,
            command=self._update_band_selection,
            bg='white',
            font=('Segoe UI', 8)
        )
        self.band_scale.pack(side='left', fill='x', expand=True, padx=5)

        self.band_info_label = tk.Label(
            controls_frame,
            text="B1 (464.5nm)",
            font=('Segoe UI', 9, 'bold'),
            bg='white',
            fg='#059669'
        )
        self.band_info_label.pack(side='right')

        # Band image canvas
        self.band_canvas = tk.Canvas(
            band_frame,
            bg='#1f2937',
            width=300,
            height=200,
            relief='sunken',
            bd=1
        )
        self.band_canvas.pack(fill='both', expand=True, padx=10, pady=5)

    def _create_false_color_panel(self, parent):
        """Create false color viewer panel (top-right)"""
        false_color_frame = tk.LabelFrame(
            parent,
            text="False Color Viewer",
            font=('Segoe UI', 11, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        false_color_frame.grid(
            row=0, column=1, sticky='nsew', padx=(10, 0), pady=(0, 10))

        # RGB controls
        rgb_controls_frame = tk.Frame(false_color_frame, bg='white')
        rgb_controls_frame.pack(fill='x', padx=10, pady=5)

        # Red channel
        tk.Label(rgb_controls_frame, text="R:", font=('Segoe UI', 9, 'bold'),
                 fg='red', bg='white').grid(row=0, column=0, sticky='w')
        self.red_var = tk.IntVar(value=self.rgb_bands[0])
        red_combo = ttk.Combobox(rgb_controls_frame, textvariable=self.red_var, values=list(
            range(16)), width=5, state='readonly')
        red_combo.grid(row=0, column=1, padx=5)
        red_combo.bind('<<ComboboxSelected>>', self._update_false_color)

        # Green channel
        tk.Label(rgb_controls_frame, text="G:", font=('Segoe UI', 9, 'bold'),
                 fg='green', bg='white').grid(row=0, column=2, sticky='w', padx=(10, 0))
        self.green_var = tk.IntVar(value=self.rgb_bands[1])
        green_combo = ttk.Combobox(rgb_controls_frame, textvariable=self.green_var, values=list(
            range(16)), width=5, state='readonly')
        green_combo.grid(row=0, column=3, padx=5)
        green_combo.bind('<<ComboboxSelected>>', self._update_false_color)

        # Blue channel
        tk.Label(rgb_controls_frame, text="B:", font=('Segoe UI', 9, 'bold'),
                 fg='blue', bg='white').grid(row=0, column=4, sticky='w', padx=(10, 0))
        self.blue_var = tk.IntVar(value=self.rgb_bands[2])
        blue_combo = ttk.Combobox(rgb_controls_frame, textvariable=self.blue_var, values=list(
            range(16)), width=5, state='readonly')
        blue_combo.grid(row=0, column=5, padx=5)
        blue_combo.bind('<<ComboboxSelected>>', self._update_false_color)

        # Return to RGB button
        reset_btn = tk.Button(
            rgb_controls_frame,
            text="Return to RGB",
            font=('Segoe UI', 8),
            bg='#6b7280',
            fg='white',
            activebackground='#4b5563',
            command=self._reset_rgb_bands,
            relief='flat',
            cursor='hand2'
        )
        reset_btn.grid(row=0, column=6, padx=(20, 0))

        # False color image canvas
        self.false_color_canvas = tk.Canvas(
            false_color_frame,
            bg='#1f2937',
            width=300,
            height=200,
            relief='sunken',
            bd=1
        )
        self.false_color_canvas.pack(fill='both', expand=True, padx=10, pady=5)
        self.false_color_canvas.bind('<Button-1>', self._on_false_color_click)

    def _create_histogram_panel(self, parent):
        """Create band histogram panel (bottom-left)"""
        histogram_frame = tk.LabelFrame(
            parent,
            text="Band Histogram",
            font=('Segoe UI', 11, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        histogram_frame.grid(row=1, column=0, sticky='nsew',
                             padx=(0, 10), pady=(10, 0))

        # Histogram plot
        self.hist_fig = Figure(figsize=(4, 3), dpi=80, facecolor='white')
        self.hist_ax = self.hist_fig.add_subplot(111)
        self.hist_canvas = FigureCanvasTkAgg(self.hist_fig, histogram_frame)
        self.hist_canvas.get_tk_widget().pack(fill='both', expand=True, padx=5, pady=5)

        # Initialize empty histogram
        self.hist_ax.set_title('Band Histogram', fontsize=10)
        self.hist_ax.set_xlabel('Intensity', fontsize=8)
        self.hist_ax.set_ylabel('Frequency', fontsize=8)
        self.hist_ax.tick_params(labelsize=7)
        self.hist_fig.tight_layout()

    def _create_spectral_plot_panel(self, parent):
        """Create spectral plot panel (bottom-right)"""
        spectral_frame = tk.LabelFrame(
            parent,
            text="Spectral Plot & RGB Controls",
            font=('Segoe UI', 11, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        spectral_frame.grid(row=1, column=1, sticky='nsew',
                            padx=(10, 0), pady=(10, 0))

        # Controls
        controls_frame = tk.Frame(spectral_frame, bg='white')
        controls_frame.pack(fill='x', padx=10, pady=5)

        self.show_signatures_var = tk.BooleanVar()
        signatures_check = tk.Checkbutton(
            controls_frame,
            text="Show Spectral Signatures",
            variable=self.show_signatures_var,
            command=self._update_spectral_plot,
            font=('Segoe UI', 8),
            bg='white'
        )
        signatures_check.pack(side='left')

        clear_btn = tk.Button(
            controls_frame,
            text="Clear Signatures",
            font=('Segoe UI', 8),
            bg='#dc2626',
            fg='white',
            activebackground='#b91c1c',
            command=self._clear_spectral_signatures,
            relief='flat',
            cursor='hand2'
        )
        clear_btn.pack(side='right')

        # Spectral plot
        self.spectral_fig = Figure(figsize=(4, 3), dpi=80, facecolor='white')
        self.spectral_ax = self.spectral_fig.add_subplot(111)
        self.spectral_canvas = FigureCanvasTkAgg(
            self.spectral_fig, spectral_frame)
        self.spectral_canvas.get_tk_widget().pack(
            fill='both', expand=True, padx=5)

        # Initialize spectral plot with wavelength axis
        wavelengths = [464.5, 468.4, 476.9, 486.7, 501.7, 514.9, 529.9, 541.1,
                       565.9, 577.8, 590.6, 601.8, 614.4, 626.1, 633.6, 641.2]
        self.wavelengths = sorted(wavelengths)

        self.spectral_ax.set_title('Spectral Signatures', fontsize=10)
        self.spectral_ax.set_xlabel('Wavelength (nm)', fontsize=8)
        self.spectral_ax.set_ylabel('Reflectance', fontsize=8)
        self.spectral_ax.set_xlim(460, 650)
        self.spectral_ax.tick_params(labelsize=7)
        self.spectral_ax.grid(True, alpha=0.3)
        self.spectral_fig.tight_layout()

    def _create_equation_subtab(self):
        """Create equation builder subtab"""
        self.equation_content = tk.Frame(
            self.experiment_content, bg='white')

        # Main container
        main_container = tk.Frame(self.equation_content, bg='white')
        main_container.pack(fill='both', expand=True, padx=20, pady=0)

        # Title
        title_label = tk.Label(
            main_container,
            text="Equation Builder & Algorithm Development",
            font=('Segoe UI', 16, 'bold'),
            fg='#1e40af',
            bg='white'
        )
        title_label.pack(pady=(0, 0))

        # Three-section layout
        sections_frame = tk.Frame(main_container, bg='white')
        sections_frame.pack(fill='both', expand=True)

        # Left section: Band selection and equation builder
        self._create_equation_builder_section(sections_frame)

        # Center section: Result viewer
        self._create_result_viewer_section(sections_frame)

        # Right section: Algorithm metadata and deployment
        self._create_algorithm_deployment_section(sections_frame)

        # NEW: Add equation transfer section
        self.create_equation_transfer_section(main_container)

    def _create_equation_builder_section(self, parent):
        """Create equation builder section (left)"""
        builder_frame = tk.LabelFrame(
            parent,
            text="Equation Builder",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        builder_frame.pack(side='left', fill='both',
                           expand=True, padx=(0, 10), pady=(0, 0))

        # Band selection grid
        tk.Label(builder_frame, text="Band Selection:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(0, 0))

        bands_frame = tk.Frame(builder_frame, bg='white')
        bands_frame.pack(fill='x', padx=10, pady=0)

        # Create 4x4 grid of band buttons
        self.band_buttons = []
        wavelengths = [464.5, 468.4, 476.9, 486.7, 501.7, 514.9, 529.9, 541.1,
                       565.9, 577.8, 590.6, 601.8, 614.4, 626.1, 633.6, 641.2]

        for i in range(16):
            row = i // 4
            col = i % 4

            btn = tk.Button(
                bands_frame,
                text=f"B{i+1}\n{wavelengths[i]:.1f}nm",
                font=('Segoe UI', 8),
                bg='#3b82f6',
                fg='white',
                activebackground='#2563eb',
                command=lambda b=i+1: self._insert_band(b),
                relief='flat',
                cursor='hand2',
                width=8,
                height=2
            )
            btn.grid(row=row, column=col, padx=2, pady=2, sticky='nsew')
            self.band_buttons.append(btn)

        # Configure grid weights
        for i in range(4):
            bands_frame.grid_columnconfigure(i, weight=1)

        # Mathematical functions
        tk.Label(builder_frame, text="Mathematical Functions:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(0, 0))

        functions_frame = tk.Frame(builder_frame, bg='white')
        functions_frame.pack(fill='x', padx=10, pady=0)

        # Function buttons
        functions = [
            ('+', '#10b981'), ('-', '#f59e0b'), ('*', '#8b5cf6'), ('/', '#ef4444'),
            ('(', '#6b7280'), (')', '#6b7280'), ('log',
                                                 '#06b6d4'), ('sqrt', '#84cc16'),
            ('abs', '#f97316'), ('sin', '#ec4899'), ('cos',
                                                     '#14b8a6'), ('Clear', '#dc2626')
        ]

        for i, (func, color) in enumerate(functions):
            row = i // 4
            col = i % 4

            if func == 'Clear':
                cmd = self._clear_equation
            else:
                def cmd(f=func): return self._insert_function(f)

            btn = tk.Button(
                functions_frame,
                text=func,
                font=('Segoe UI', 9, 'bold'),
                bg=color,
                fg='white',
                activebackground=color,
                command=cmd,
                relief='flat',
                cursor='hand2',
                width=6,
                height=1
            )
            btn.grid(row=row, column=col, padx=2, pady=2, sticky='nsew')

        # Configure grid weights
        for i in range(4):
            functions_frame.grid_columnconfigure(i, weight=1)

        # Equation input
        tk.Label(builder_frame, text="Equation:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(0, 0))

        self.equation_text_widget = tk.Text(
            builder_frame,
            height=4,
            font=('Consolas', 10),
            bg='#f9fafb',
            relief='sunken',
            bd=1,
            wrap='word'
        )
        # self.equation_text_widget.pack(fill='x', padx=10, pady=0)
        self.equation_text_widget.pack(
            side='top', fill='x', padx=10, pady=(2, 2))

        # Apply equation button
        apply_btn = tk.Button(
            builder_frame,
            text="Apply Equation",
            font=('Segoe UI', 10, 'bold'),
            bg='#059669',
            fg='white',
            activebackground='#047857',
            command=self._apply_equation,
            relief='flat',
            cursor='hand2',
            height=1
        )
        apply_btn.pack(side='top', fill='x', padx=10, pady=(2, 5))

    def _create_result_viewer_section(self, parent):
        """Create result viewer section (center)"""
        result_frame = tk.LabelFrame(
            parent,
            text="Result Viewer",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        result_frame.pack(side='left', fill='both', expand=True, padx=10)

        # Colormap selection
        colormap_frame = tk.Frame(result_frame, bg='white')
        colormap_frame.pack(fill='x', padx=10, pady=0)

        tk.Label(colormap_frame, text="Colormap:", font=(
            'Segoe UI', 9), bg='white').pack(side='left')

        self.colormap_var = tk.StringVar(value="viridis")
        colormap_combo = ttk.Combobox(
            colormap_frame,
            textvariable=self.colormap_var,
            values=['viridis', 'plasma', 'magma', 'inferno', 'hot', 'copper', 'Reds', 'Blues', 'Greens',
                    'Oranges', 'Purples', 'jet', 'cool', 'gray', 'bone', 'pink', 'spring', 'summer',
                    'autumn', 'winter', 'seismic', 'terrain', 'ocean', 'rainbow', 'turbo'],
            state='readonly',
            width=10
        )
        colormap_combo.pack(side='left', padx=5)
        colormap_combo.bind('<<ComboboxSelected>>',
                            self._update_result_colormap)

        # Result canvas
        self.result_canvas = tk.Canvas(
            result_frame,
            bg='#1f2937',
            width=300,
            height=400,
            relief='sunken',
            bd=1
        )
        self.result_canvas.pack(fill='both', expand=True, padx=10, pady=10)

        # Result info
        self.result_info_label = tk.Label(
            result_frame,
            text="Apply an equation to see results",
            font=('Segoe UI', 9),
            bg='white',
            fg='#6b7280'
        )
        self.result_info_label.pack(pady=5)

    def _create_algorithm_deployment_section(self, parent):
        """Create algorithm deployment section (right)"""
        deploy_frame = tk.LabelFrame(
            parent,
            text="Algorithm Deployment",
            font=('Segoe UI', 12, 'bold'),
            bg='white',
            fg='#1e40af',
            relief='groove',
            bd=2
        )
        deploy_frame.pack(side='right', fill='both', expand=True, padx=(0, 0))

        # Algorithm metadata
        tk.Label(deploy_frame, text="Algorithm Metadata:", font=(
            'Segoe UI', 10, 'bold'), bg='white').pack(pady=(0, 0))

        # Tool name
        tk.Label(deploy_frame, text="Tool Name:", font=(
            'Segoe UI', 9), bg='white').pack(anchor='w', padx=10)
        self.tool_name_entry = tk.Entry(deploy_frame, font=('Segoe UI', 9))
        self.tool_name_entry.pack(fill='x', padx=10, pady=(0, 0))

        # Clinical description
        tk.Label(deploy_frame, text="Clinical Description:", font=(
            'Segoe UI', 9), bg='white').pack(anchor='w', padx=10)
        self.description_text = tk.Text(
            deploy_frame,
            height=4,
            font=('Segoe UI', 9),
            bg='#f9fafb',
            relief='sunken',
            bd=1,
            wrap='word'
        )
        self.description_text.pack(fill='x', padx=10, pady=(0, 0))

        # Colormap for deployment
        tk.Label(deploy_frame, text="Deployment Colormap:", font=(
            'Segoe UI', 9), bg='white').pack(anchor='w', padx=10)

        # Add colormap guidance
        guidance_text = "Recommended: copper/hot (melanin), Reds (hemoglobin), viridis (general)"
        tk.Label(
            deploy_frame,
            text=guidance_text,
            font=('Segoe UI', 8),
            fg='gray',
            bg='white',
            wraplength=250,     # max width in pixels before wrapping
            justify='left'      # aligns wrapped lines
        ).pack(anchor='w', padx=10)

        self.deploy_colormap_var = tk.StringVar(value="viridis")
        deploy_colormap_combo = ttk.Combobox(
            deploy_frame,
            textvariable=self.deploy_colormap_var,
            values=['viridis', 'plasma', 'magma', 'inferno', 'hot', 'copper', 'Reds', 'Blues', 'Greens',
                    'Oranges', 'Purples', 'jet', 'cool', 'gray', 'bone', 'pink', 'spring', 'summer',
                    'autumn', 'winter', 'seismic', 'terrain', 'ocean', 'rainbow', 'turbo'],
            state='readonly'
        )
        deploy_colormap_combo.pack(fill='x', padx=10, pady=(3, 3))
        deploy_colormap_combo.bind(
            '<<ComboboxSelected>>', self._sync_viewing_colormap)

        # Initialize deployment colormap to match viewing colormap
        if hasattr(self, 'colormap_var'):
            self.deploy_colormap_var.set(self.colormap_var.get())

        # Push to Doctor Interface button (Phase 2)
        self.push_btn = tk.Button(
            deploy_frame,
            text="Push Tool to Doctor Interface",
            font=('Segoe UI', 10, 'bold'),
            bg='#dc2626',
            fg='white',
            activebackground='#b91c1c',
            command=self._push_to_doctor_interface,
            relief='flat',
            cursor='hand2',
            height=1,
            state='normal'  # Will be enabled in Phase 2
        )
        self.push_btn.pack(fill='x', padx=10, pady=10)

        # Save algorithm button
        save_btn = tk.Button(
            deploy_frame,
            text="Save Algorithm",
            font=('Segoe UI', 9),
            bg='#3b82f6',
            fg='white',
            activebackground='#2563eb',
            command=self._save_algorithm,
            relief='flat',
            cursor='hand2'
        )
        save_btn.pack(fill='x', padx=10, pady=5)

        # Load algorithm button
        load_btn = tk.Button(
            deploy_frame,
            text="Load Algorithm",
            font=('Segoe UI', 9),
            bg='#6366f1',
            fg='white',
            activebackground='#4f46e5',
            command=self._load_algorithm,
            relief='flat',
            cursor='hand2'
        )
        load_btn.pack(fill='x', padx=10, pady=5)

    def _create_status_bar(self):
        """Create status bar"""
        self.status_frame = tk.Frame(
            self.root, bg='#374151', relief='sunken', bd=1)
        self.status_frame.pack(fill='x', side='bottom')

        self.status_label = tk.Label(
            self.status_frame,
            text="Ready - Researcher Interface Initialized",
            font=('Segoe UI', 9),
            bg='#374151',
            fg='white',
            anchor='w'
        )
        self.status_label.pack(side='left', padx=10, pady=5)

        # Connection status
        self.connection_status_label = tk.Label(
            self.status_frame,
            text="❌ Camera: Disconnected",
            font=('Segoe UI', 9),
            bg='#374151',
            fg='#fca5a5'
        )
        self.connection_status_label.pack(side='right', padx=10, pady=5)

    def _show_main_tab_content(self):
        """Show the appropriate main tab content"""
        # Hide all main tab contents
        self.camera_content.pack_forget()
        self.experiment_content.pack_forget()

        # Show selected tab content
        current_tab = self.main_tab_var.get()
        if current_tab == "camera":
            self.camera_content.pack(fill='both', expand=True)
        elif current_tab == "experiment":
            self.experiment_content.pack(fill='both', expand=True)
            self._show_sub_tab_content()

    def _show_sub_tab_content(self):
        """Show the appropriate sub-tab content"""
        # Hide all sub-tab contents
        self.analyzer_content.pack_forget()
        self.equation_content.pack_forget()

        # Show selected sub-tab content
        current_tab = self.sub_tab_var.get()
        if current_tab == "analyzer":
            self.analyzer_content.pack(fill='both', expand=True)
        elif current_tab == "equation":
            self.equation_content.pack(fill='both', expand=True)

    # ==================== CAMERA OPERATIONS (EXACT SAME AS DOCTOR INTERFACE) ====================

    def connect_camera(self):
        """Connect to camera (EXACT SAME AS DOCTOR INTERFACE)"""
        try:
            if self.camera.open_device():
                self.camera_connected = True
                self.update_status("Camera connected successfully")
                self.connection_status_label.configure(
                    text="✅ Camera: Connected", fg='#86efac')

                # Enable camera-dependent buttons
                self.dark_ref_btn.configure(state='normal')
                self.white_ref_btn.configure(state='normal')
                self.preview_btn.configure(state='normal')
                self.capture_btn.configure(state='normal')

                # Update connect button
                self.connect_btn.configure(
                    text="🔌 Camera Connected", bg='#059669', state='disabled')

                self.logger.info("Camera connected successfully")
            else:
                raise Exception("Failed to open camera device")

        except Exception as e:
            self.logger.error(f"Camera connection error: {e}")
            messagebox.showerror(
                "Camera Error", f"Failed to connect to camera: {e}")
            self.update_status(f"Camera connection failed: {e}")

    def toggle_preview(self):
        """Toggle live preview (EXACT SAME AS DOCTOR INTERFACE)"""
        if self.preview_running:
            self.stop_preview()
        else:
            self.start_preview()

    def start_preview(self):
        """Start live preview (EXACT SAME AS DOCTOR INTERFACE)"""
        if not self.camera_connected:
            messagebox.showerror("Error", "Camera not connected.")
            return

        if self.preview_running or (self.preview_thread and self.preview_thread.is_alive()):
            self.update_status("Preview already running.")
            return

        self.preview_running = True
        self.preview_stop_event.clear()

        try:
            self.camera.start_acquisition()
        except Exception as e:
            self.update_status(f"Camera acquisition start error: {e}")
            messagebox.showerror("Camera Error", f"{e}")
            self.preview_running = False
            return

        self.preview_thread = threading.Thread(
            target=self._threaded_preview_worker, daemon=True)
        self.preview_thread.start()

        # Update button
        self.preview_btn.configure(
            text="⏹️ Stop Live Preview", bg='#dc2626', activebackground='#b91c1c')
        self.update_status("Live preview started")
        self.logger.info("Live preview started")

    def stop_preview(self):
        """Stop live preview (EXACT SAME AS DOCTOR INTERFACE)"""
        if not self.preview_running and not (self.preview_thread and self.preview_thread.is_alive()):
            return

        self.preview_running = False
        self.preview_stop_event.set()

        if self.preview_thread and self.preview_thread.is_alive():
            self.preview_thread.join(timeout=1.5)
            if self.preview_thread.is_alive():
                self.update_status("Preview thread join timeout.")

        if self.camera_connected:
            try:
                self.camera.stop_acquisition()
            except Exception as e:
                self.update_status(f"Camera acquisition stop error: {e}")

        self.preview_thread = None

        # Update button
        self.preview_btn.configure(
            text="▶️ Start Live Preview", bg='#059669', activebackground='#047857')
        self.update_status("Preview stopped")
        self.logger.info("Preview thread stopped.")

    def _threaded_preview_worker(self):
        """Preview worker thread (EXACT SAME AS DOCTOR INTERFACE)"""
        self.update_status("Preview thread started.")
        self.logger.info("Preview thread started.")
        frame_count, last_log_time = 0, time.time()

        while not self.preview_stop_event.is_set() and self.camera_connected:
            try:
                start_time = time.time()
                raw_frame = self.camera.get_frame()

                if raw_frame is not None:
                    if self.preprocessor is None:
                        time.sleep(0.1)
                        continue

                    raw_frame_float = raw_frame.astype(np.float32)
                    hypercube_preview = self.preprocessor.convert_to_hyperspectral_cube(
                        raw_frame_float)

                    # Generate RGB preview (same as doctor interface)
                    preview_image = self._generate_rgb_preview(
                        hypercube_preview)

                    if preview_image is not None:
                        self.queue.put(lambda img=preview_image: self._display_image_on_canvas(
                            img, self.preview_canvas, is_raw_mosaic=False))
                    else:
                        self.queue.put(lambda: self._display_image_on_canvas(
                            None, self.preview_canvas))

                    frame_count += 1
                else:
                    self.queue.put(lambda: self.update_status(
                        "Preview: No frame from camera."))
                    time.sleep(0.1)

                sleep_duration = max(0, 0.05 - (time.time() - start_time))
                time.sleep(sleep_duration)

                current_time = time.time()
                if current_time - last_log_time >= 5.0:
                    frame_count, last_log_time = 0, current_time

            except Exception as e:
                # ✅ FIXED: Capture exception properly in lambda
                error_msg = str(e)
                self.queue.put(lambda msg=error_msg: self.update_status(
                    f"Preview thread error: {msg}"))
                traceback.print_exc()
                self.preview_stop_event.set()
                break

        self.queue.put(lambda: self.update_status("Preview thread stopped."))

    def _generate_rgb_preview(self, hypercube):
        """Generate RGB preview (EXACT SAME AS DOCTOR INTERFACE)"""
        r_idx, g_idx, b_idx = 15, 7, 1
        num_bands = hypercube.shape[0]

        if not (num_bands > r_idx and num_bands > g_idx and num_bands > b_idx):
            if num_bands >= 3:
                r_idx, g_idx, b_idx = 0, 1, 2
            elif num_bands == 2:
                r_idx, g_idx, b_idx = 0, 1, 0
            elif num_bands == 1:
                r_idx, g_idx, b_idx = 0, 0, 0
            else:
                return None

        rgb_preview_image_float = self.preprocessor.create_rgb_visualization(
            hypercube, r_idx=r_idx, g_idx=g_idx, b_idx=b_idx)
        return (rgb_preview_image_float * 255).astype(np.uint8)

    def _display_image_on_canvas(self, image_data, canvas, is_raw_mosaic=False):
        """Display image on canvas (EXACT SAME AS DOCTOR INTERFACE)"""
        if not canvas.winfo_exists():
            return

        try:
            img_pil = None
            if image_data is None:
                canvas.delete("all")
                canvas.create_text(canvas.winfo_width(
                )//2, canvas.winfo_height()//2, text="No image data", fill="white")
                return

            if is_raw_mosaic and isinstance(image_data, np.ndarray):
                img_normalized = cv2.normalize(
                    image_data, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
                img_pil = Image.fromarray(img_normalized)
            elif isinstance(image_data, np.ndarray):
                if image_data.ndim == 3 and image_data.shape[2] == 3:
                    img_pil = Image.fromarray(image_data.astype(np.uint8))
                elif image_data.ndim == 2:
                    img_pil = Image.fromarray(
                        image_data.astype(np.uint8), mode="L")
                else:
                    raise ValueError("Unsupported numpy array for display")
            elif isinstance(image_data, Image.Image):
                img_pil = image_data
            else:
                raise TypeError(
                    f"Unsupported image data type: {type(image_data)}")

            canvas_w, canvas_h = canvas.winfo_width(), canvas.winfo_height()
            img_w, img_h = img_pil.size
            if img_w == 0 or img_h == 0 or canvas_w <= 1 or canvas_h <= 1:
                return

            scale = min(canvas_w / img_w, canvas_h / img_h)
            new_w, new_h = int(img_w * scale), int(img_h * scale)
            if new_w <= 0 or new_h <= 0:
                return

            img_resized = img_pil.resize((new_w, new_h), Image.LANCZOS)
            photo_image = ImageTk.PhotoImage(img_resized)

            canvas.delete("all")
            canvas.create_image(canvas_w // 2, canvas_h //
                                2, anchor=tk.CENTER, image=photo_image)

            # Store reference to prevent garbage collection
            canvas.image = photo_image

        except Exception as e:
            if canvas.winfo_exists():
                canvas.delete("all")
                canvas.create_text(canvas.winfo_width(
                )//2, canvas.winfo_height()//2, text="Display Error", fill="red")
            self.update_status(f"Display error: {e}")
            traceback.print_exc()

    def _capture_image_action(self, image_type):
        """Capture image action (EXACT SAME AS DOCTOR INTERFACE)"""
        if not self.camera_connected:
            messagebox.showerror("Error", "Camera not connected.")
            return None

        original_preview_state = self.preview_running or (
            self.preview_thread and self.preview_thread.is_alive())
        if original_preview_state:
            self.update_status("Stopping preview for capture...")
            self.stop_preview()

        self.update_status(f"Capturing {image_type}...")
        frame = None
        try:
            self.camera.start_acquisition()
            time.sleep(0.15)  # Camera stabilization delay
            frame = self.camera.get_frame()
        except Exception as e:
            self.update_status(f"Capture error: {e}")
            traceback.print_exc()
        finally:
            if self.camera_connected:
                self.camera.stop_acquisition()

        if frame is None:
            self.update_status(f"Failed to capture {image_type}.")
        else:
            self.update_status(f"{image_type} captured.")

        if frame is not None:
            filename_base = f"{image_type.lower().replace(' ', '_')}_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}"
            save_dir = self.reference_dir if "reference" in image_type.lower(
            ) or "ref" in image_type.lower() else self.capture_dir
            filepath = os.path.join(save_dir, f"{filename_base}.tiff")
            threading.Thread(target=self._save_image_threaded, args=(
                frame.copy(), filepath, image_type), daemon=True).start()

        if original_preview_state:
            self.update_status("Restarting preview...")
            self.root.after(300, self.start_preview)

        return frame

    def _save_image_threaded(self, frame_to_save, filepath, image_type):
        """Save image in background thread (EXACT SAME AS DOCTOR INTERFACE)"""
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            Image.fromarray(frame_to_save).save(filepath)
            self.queue.put(lambda: self.update_status(
                f"{image_type} saved to {filepath}"))
        except Exception as e:
            emsg = f"Error saving {image_type} to {filepath}: {e}"
            self.queue.put(lambda: self.update_status(emsg))
            self.queue.put(lambda: messagebox.showerror("Save Error", emsg))
            traceback.print_exc()

    def capture_object(self):
        """Capture object image"""
        sample_name = self.sample_name_entry.get().strip()
        if not sample_name:
            sample_name = f"sample_{datetime.now().strftime('%H%M%S')}"

        captured_frame = self._capture_image_action(
            f"Object Image - {sample_name}")
        if captured_frame is not None:
            self.raw_image = captured_frame
            self._display_image_on_canvas(
                self.raw_image.copy(), self.preview_canvas, is_raw_mosaic=True)
            self.process_image()

    def capture_dark(self):
        """Capture dark reference (EXACT SAME AS DOCTOR INTERFACE)"""
        captured_frame = self._capture_image_action("Dark Reference")
        if captured_frame is not None:
            self.dark_ref = captured_frame
            self._display_image_on_canvas(
                self.dark_ref.copy(), self.preview_canvas, is_raw_mosaic=True)
            if self.preprocessor:
                self.preprocessor.set_dark_reference(self.dark_ref)
            self._update_calibration_status()
            self.update_status("Dark reference set; saving in background.")
            self.logger.info("Dark Reference captured.")

    def capture_white(self):
        """Capture white reference (EXACT SAME AS DOCTOR INTERFACE)"""
        captured_frame = self._capture_image_action("White Reference")
        if captured_frame is not None:
            self.white_ref = captured_frame
            self._display_image_on_canvas(
                self.white_ref.copy(), self.preview_canvas, is_raw_mosaic=True)
            if self.preprocessor:
                self.preprocessor.set_white_reference(self.white_ref)
            self._update_calibration_status()
            self.update_status("White reference set; saving in background.")
            self.logger.info("White Reference captured.")

    def load_dark(self):
        """Load dark reference (EXACT SAME AS DOCTOR INTERFACE)"""
        filepath = filedialog.askopenfilename(
            title="Select Dark Reference",
            filetypes=[("TIFF", "*.tiff;*.tif"),
                       ("PNG", "*.png"), ("All", "*.*")]
        )
        if not filepath:
            return

        try:
            img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
            if img is None:
                raise IOError(f"imread returned None for {filepath}.")

            self.dark_ref = img
            self._display_image_on_canvas(
                self.dark_ref.copy(), self.preview_canvas, is_raw_mosaic=True)
            if self.preprocessor:
                self.preprocessor.set_dark_reference(self.dark_ref)
            self._update_calibration_status()
            self.update_status(f"Dark reference loaded from {filepath}")

        except Exception as e:
            self.update_status(f"Load error: {e}")
            messagebox.showerror("Load Error", f"{e}")
            traceback.print_exc()

    def load_white(self):
        """Load white reference (EXACT SAME AS DOCTOR INTERFACE)"""
        filepath = filedialog.askopenfilename(
            title="Select White Reference",
            filetypes=[("TIFF", "*.tiff;*.tif"),
                       ("PNG", "*.png"), ("All", "*.*")]
        )
        if not filepath:
            return

        try:
            img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
            if img is None:
                raise IOError(f"imread returned None for {filepath}.")

            self.white_ref = img
            self._display_image_on_canvas(
                self.white_ref.copy(), self.preview_canvas, is_raw_mosaic=True)
            if self.preprocessor:
                self.preprocessor.set_white_reference(self.white_ref)
            self._update_calibration_status()
            self.update_status(f"White reference loaded from {filepath}")

        except Exception as e:
            self.update_status(f"Load error: {e}")
            messagebox.showerror("Load Error", f"{e}")
            traceback.print_exc()

    def try_load_references(self):
        """Try to auto-load references (EXACT SAME AS DOCTOR INTERFACE)"""
        for ref_type, attr_name, filename_suffix in [
            ("White Ref", "white_ref",
             f"white_reference_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}.tiff"),
            ("Dark Ref", "dark_ref",
             f"dark_reference_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}.tiff")
        ]:
            ref_path = os.path.join(self.reference_dir, filename_suffix)
            if os.path.exists(ref_path):
                try:
                    loaded_ref = cv2.imread(ref_path, cv2.IMREAD_UNCHANGED)
                    if loaded_ref is not None:
                        setattr(self, attr_name, loaded_ref)
                        if self.preprocessor:
                            if ref_type == "White Ref":
                                self.preprocessor.set_white_reference(
                                    loaded_ref)
                            else:
                                self.preprocessor.set_dark_reference(
                                    loaded_ref)
                        self.update_status(
                            f"Auto-loaded {ref_type}: {filename_suffix}")
                        self.logger.info(
                            f"Auto-loaded {ref_type}: {filename_suffix}")
                    else:
                        self.update_status(
                            f"Failed auto-load {ref_type} (imread None): {filename_suffix}")
                except Exception as e:
                    self.update_status(f"Error auto-loading {ref_type}: {e}")
            else:
                self.update_status(
                    f"No auto-loadable {ref_type} found: {filename_suffix}.")

        # Update calibration status after loading references
        self._update_calibration_status()

    def process_image(self):
        """Process captured image to hypercube"""
        if self.raw_image is None:
            messagebox.showerror(
                "Error", "No object image captured. Please capture an object image first.")
            return

        if self.white_ref is None or self.dark_ref is None:
            messagebox.showerror(
                "Error", "White and Dark references are required for accurate processing.\n\nPlease capture both references first:\n1. Capture White Reference\n2. Capture Dark Reference\n3. Then process the object image")
            return

        self.update_status("Processing object image...")
        self.logger.info("Processing object image...")

        try:
            if self.preprocessor:
                if self.white_ref is not None:
                    self.preprocessor.set_white_reference(self.white_ref)
                if self.dark_ref is not None:
                    self.preprocessor.set_dark_reference(self.dark_ref)

            raw_float = self.raw_image.astype(np.float32)
            _, hypercube_data = self.preprocessor.preprocess_image(raw_float)
            self.hypercube = hypercube_data

            if self.hypercube is None or self.hypercube.shape[0] == 0:
                self.update_status("Processing done. No hypercube.")
                return

            # Update 4-panel analyzer with new data
            self._update_analyzer_displays()

            self.update_status("Processing & hypercube generation complete.")
            self.logger.info("Processing & hypercube generation complete.")

        except Exception as e:
            self.update_status(f"Processing error: {e}")
            self.logger.error(f"Processing error: {e}")
            messagebox.showerror("Processing Error", f"{e}")
            traceback.print_exc()

    # ==================== RESEARCHER-SPECIFIC METHODS ====================

    def _update_exposure(self, value):
        """Update camera exposure"""
        try:
            exposure_ms = float(value)
            exposure_us = int(exposure_ms * 1000)  # Convert to microseconds
            self.FIXED_EXPOSURE = exposure_us
            self.exposure_label.configure(text=f"{exposure_ms:.1f} ms")

            if self.camera_connected and hasattr(self.camera, 'exposure'):
                self.camera.exposure = exposure_us

        except Exception as e:
            self.logger.error(f"Error updating exposure: {e}")

    def _update_gain(self, value):
        """Update camera gain"""
        try:
            gain_db = float(value)
            self.FIXED_GAIN = gain_db
            self.gain_label.configure(text=f"{gain_db:.1f} dB")

            if self.camera_connected and hasattr(self.camera, 'gain'):
                self.camera.gain = gain_db

        except Exception as e:
            self.logger.error(f"Error updating gain: {e}")

    def _update_calibration_status(self):
        """Update calibration status display"""
        if self.white_ref is not None and self.dark_ref is not None:
            self.cal_status_label.configure(
                text="✅ Calibration: Ready", fg='#059669')
        else:
            self.cal_status_label.configure(
                text="❌ Calibration: Not Ready", fg='#dc2626')

    def _update_band_selection(self, value):
        """Update band selection and refresh displays"""
        self.current_band = int(value)

        # Update band info label
        wavelengths = [464.5, 468.4, 476.9, 486.7, 501.7, 514.9, 529.9, 541.1,
                       565.9, 577.8, 590.6, 601.8, 614.4, 626.1, 633.6, 641.2]
        band_wavelength = wavelengths[self.current_band]
        self.band_info_label.configure(
            text=f"B{self.current_band+1} ({band_wavelength:.1f}nm)")

        # Update displays
        self._update_band_viewer()
        self._update_histogram()

    def _update_band_viewer(self):
        """Update band viewer display"""
        if self.hypercube is None:
            self.band_canvas.delete("all")
            self.band_canvas.create_text(
                self.band_canvas.winfo_width()//2,
                self.band_canvas.winfo_height()//2,
                text="No hypercube data\nCapture an image first",
                fill="white",
                justify='center'
            )
            return

        try:
            # Extract current band
            band_data = self.hypercube[self.current_band, :, :]

            # Normalize for display
            band_normalized = cv2.normalize(
                band_data, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)

            # Display on canvas
            self._display_image_on_canvas(
                band_normalized, self.band_canvas, is_raw_mosaic=False)

        except Exception as e:
            self.logger.error(f"Error updating band viewer: {e}")

    def _update_false_color(self, event=None):
        """Update false color display"""
        self.rgb_bands = [
            self.red_var.get(), self.green_var.get(), self.blue_var.get()]
        self._update_false_color_display()

    def _reset_rgb_bands(self):
        """Reset RGB bands to default"""
        self.rgb_bands = [15, 7, 1]
        self.red_var.set(15)
        self.green_var.set(7)
        self.blue_var.set(1)
        self._update_false_color_display()

    def _update_false_color_display(self):
        """Update false color viewer display"""
        if self.hypercube is None:
            self.false_color_canvas.delete("all")
            self.false_color_canvas.create_text(
                self.false_color_canvas.winfo_width()//2,
                self.false_color_canvas.winfo_height()//2,
                text="No hypercube data\nCapture an image first",
                fill="white",
                justify='center'
            )
            return

        try:
            # Create false color image using selected RGB bands
            r_idx, g_idx, b_idx = self.rgb_bands
            false_color_image = self.preprocessor.create_rgb_visualization(
                self.hypercube, r_idx=r_idx, g_idx=g_idx, b_idx=b_idx
            )

            # Convert to uint8
            false_color_uint8 = (false_color_image * 255).astype(np.uint8)

            # Display on canvas
            self._display_image_on_canvas(
                false_color_uint8, self.false_color_canvas, is_raw_mosaic=False)

        except Exception as e:
            self.logger.error(f"Error updating false color display: {e}")

    def _update_histogram(self):
        """Update band histogram"""
        if self.hypercube is None:
            self.hist_ax.clear()
            self.hist_ax.set_title('Band Histogram', fontsize=10)
            self.hist_ax.set_xlabel('Intensity', fontsize=8)
            self.hist_ax.set_ylabel('Frequency', fontsize=8)
            self.hist_ax.text(0.5, 0.5, 'No data available', transform=self.hist_ax.transAxes,
                              ha='center', va='center', fontsize=10)
            self.hist_canvas.draw()
            return

        try:
            # Extract current band data
            band_data = self.hypercube[self.current_band, :, :]

            # Create histogram
            self.hist_ax.clear()
            self.hist_ax.hist(band_data.flatten(), bins=50,
                              alpha=0.7, color='#3b82f6', edgecolor='black')

            # Add statistics
            mean_val = np.mean(band_data)
            std_val = np.std(band_data)
            min_val = np.min(band_data)
            max_val = np.max(band_data)

            self.hist_ax.axvline(
                mean_val, color='red', linestyle='--', alpha=0.8, label=f'Mean: {mean_val:.3f}')

            self.hist_ax.set_title(
                f'Band {self.current_band+1} Histogram', fontsize=10)
            self.hist_ax.set_xlabel('Intensity', fontsize=8)
            self.hist_ax.set_ylabel('Frequency', fontsize=8)
            self.hist_ax.legend(fontsize=7)
            self.hist_ax.tick_params(labelsize=7)

            # Add text with statistics
            stats_text = f'Min: {min_val:.3f}\nMax: {max_val:.3f}\nStd: {std_val:.3f}'
            self.hist_ax.text(0.02, 0.98, stats_text, transform=self.hist_ax.transAxes,
                              fontsize=7, verticalalignment='top', bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

            self.hist_fig.tight_layout()
            self.hist_canvas.draw()

        except Exception as e:
            self.logger.error(f"Error updating histogram: {e}")

    def _on_false_color_click(self, event):
        """Handle click on false color image to extract spectral signature"""
        if self.hypercube is None or not self.show_signatures_var.get():
            return

        try:
            # Get click coordinates relative to canvas
            canvas_x = event.x
            canvas_y = event.y

            # Convert to image coordinates (simplified - assumes centered image)
            canvas_w = self.false_color_canvas.winfo_width()
            canvas_h = self.false_color_canvas.winfo_height()

            # Get hypercube dimensions
            _, img_h, img_w = self.hypercube.shape

            # Calculate scale and offset
            scale = min(canvas_w / img_w, canvas_h / img_h)
            scaled_w = int(img_w * scale)
            scaled_h = int(img_h * scale)

            offset_x = (canvas_w - scaled_w) // 2
            offset_y = (canvas_h - scaled_h) // 2

            # Convert to image coordinates
            img_x = int((canvas_x - offset_x) / scale)
            img_y = int((canvas_y - offset_y) / scale)

            # Check bounds
            if 0 <= img_x < img_w and 0 <= img_y < img_h:
                # Extract spectral signature
                signature = self.hypercube[:, img_y, img_x]
                self.spectral_signatures.append((img_x, img_y, signature))

                # Update spectral plot
                self._update_spectral_plot()

                self.update_status(
                    f"Spectral signature extracted at ({img_x}, {img_y})")

        except Exception as e:
            self.logger.error(f"Error extracting spectral signature: {e}")

    def _update_spectral_plot(self):
        """Update spectral plot with signatures"""
        self.spectral_ax.clear()

        # Plot wavelength axis
        self.spectral_ax.set_xlim(460, 650)
        self.spectral_ax.set_xlabel('Wavelength (nm)', fontsize=8)
        self.spectral_ax.set_ylabel('Reflectance', fontsize=8)
        self.spectral_ax.set_title('Spectral Signatures', fontsize=10)
        self.spectral_ax.grid(True, alpha=0.3)

        # Plot spectral signatures if enabled
        if self.show_signatures_var.get() and self.spectral_signatures:
            colors = plt.cm.tab10(np.linspace(
                0, 1, len(self.spectral_signatures)))

            for i, (x, y, signature) in enumerate(self.spectral_signatures):
                self.spectral_ax.plot(self.wavelengths, signature,
                                      color=colors[i], marker='o', markersize=3,
                                      label=f'({x},{y})', linewidth=1.5)

            self.spectral_ax.legend(fontsize=6, loc='upper right')

        # Mark RGB bands
        rgb_wavelengths = [self.wavelengths[i] for i in self.rgb_bands]
        rgb_colors = ['red', 'green', 'blue']
        rgb_labels = ['R', 'G', 'B']

        for wl, color, label in zip(rgb_wavelengths, rgb_colors, rgb_labels):
            self.spectral_ax.axvline(
                wl, color=color, linestyle='--', alpha=0.7, linewidth=2)
            self.spectral_ax.text(wl, self.spectral_ax.get_ylim()[1]*0.9, label,
                                  color=color, fontweight='bold', ha='center', fontsize=8)

        self.spectral_ax.tick_params(labelsize=7)
        self.spectral_fig.tight_layout()
        self.spectral_canvas.draw()

    def _clear_spectral_signatures(self):
        """Clear all spectral signatures"""
        self.spectral_signatures.clear()
        self._update_spectral_plot()
        self.update_status("Spectral signatures cleared")

    def _update_analyzer_displays(self):
        """Update all analyzer displays with new hypercube data"""
        self._update_band_viewer()
        self._update_false_color_display()
        self._update_histogram()
        self._update_spectral_plot()

    # ==================== EQUATION BUILDER METHODS ====================

    def _insert_band(self, band_number):
        """Insert band reference into equation"""
        self.equation_text_widget.insert(tk.INSERT, f"B{band_number}")

    def _insert_function(self, function):
        """Insert mathematical function into equation"""
        self.equation_text_widget.insert(tk.INSERT, function)

    def _clear_equation(self):
        """Clear equation text"""
        self.equation_text_widget.delete('1.0', tk.END)

    def _apply_equation(self):
        """Apply equation to hypercube data"""
        if self.hypercube is None:
            messagebox.showerror(
                "Error", "No hypercube data available. Please capture and process an image first.")
            return

        equation = self.equation_text_widget.get('1.0', tk.END).strip()
        if not equation:
            messagebox.showerror("Error", "Please enter an equation.")
            return

        try:
            # Parse equation and apply to hypercube
            result = self._evaluate_equation(equation, self.hypercube)

            if result is not None:
                self.algorithm_result = result
                self._display_algorithm_result()
                self.update_status(
                    f"Equation applied successfully: {equation}")
                # NEW: Update equation transfer display
                self.update_equation_display()
            else:
                messagebox.showerror("Error", "Failed to evaluate equation.")

        except Exception as e:
            messagebox.showerror(
                "Equation Error", f"Error evaluating equation: {e}")
            self.logger.error(f"Equation evaluation error: {e}")

    def _evaluate_equation(self, equation, hypercube):
        """Evaluate mathematical equation on hypercube data"""
        try:
            # Replace band references with actual data
            equation_processed = equation

            # YOUR IMPROVEMENT: Replace B16, B15, ..., B1 in descending order to avoid conflicts
            max_band = min(16, hypercube.shape[0])
            for i in range(max_band, 0, -1):
                equation_processed = equation_processed.replace(
                    f"B{i}", f"bands[{i-1}]")

            # SECURITY CHECK 1: Block dangerous keywords
            dangerous_keywords = ['import', '__', 'exec', 'eval',
                                  'open', 'file', 'input', 'raw_input', 'compile']
            equation_lower = equation_processed.lower()
            for keyword in dangerous_keywords:
                if keyword in equation_lower:
                    raise ValueError(f"Unsafe keyword detected: {keyword}")

            # SECURITY CHECK 2: Only allow safe characters
            import re
            allowed_pattern = r'^[a-zA-Z0-9\[\]\(\)\+\-\*\/\.\s,_]+$'
            if not re.match(allowed_pattern, equation_processed):
                raise ValueError(
                    "Equation contains unsafe characters. Only use: letters, numbers, +, -, *, /, (, ), [, ], spaces")

            # Create safe evaluation environment
            safe_dict = {
                "bands": hypercube,
                "np": np,
                "log": np.log,
                "log10": np.log10,
                "sqrt": np.sqrt,
                "abs": np.abs,
                "sin": np.sin,
                "cos": np.cos,
                "tan": np.tan,
                "exp": np.exp,
                "pi": np.pi,
                "e": np.e,
                "min": np.minimum,
                "max": np.maximum,
                "mean": np.mean,
                "std": np.std
            }

            # SECURE: Evaluate equation with restricted environment
            result = eval(equation_processed, {"__builtins__": {}}, safe_dict)

            # Ensure result is 2D
            if isinstance(result, np.ndarray) and result.ndim == 2:
                return result
            else:
                raise ValueError("Equation must result in a 2D array")

        except Exception as e:
            self.logger.error(f"Error evaluating equation: {e}")
        raise e

    def _display_algorithm_result(self):
        """Display algorithm result with selected colormap"""
        if self.algorithm_result is None:
            return

        try:
            # Normalize result
            result_normalized = cv2.normalize(
                self.algorithm_result, None, 0, 1, cv2.NORM_MINMAX, dtype=cv2.CV_32F)

            # Apply colormap
            colormap_name = self.colormap_var.get()
            cmap = plt.get_cmap(colormap_name)
            colored_result = cmap(result_normalized)

            # Convert to uint8
            colored_result_uint8 = (
                colored_result[:, :, :3] * 255).astype(np.uint8)

            # Display on canvas
            self._display_image_on_canvas(
                colored_result_uint8, self.result_canvas, is_raw_mosaic=False)

            # Update info
            min_val = np.min(self.algorithm_result)
            max_val = np.max(self.algorithm_result)
            mean_val = np.mean(self.algorithm_result)

            self.result_info_label.configure(
                text=f"Min: {min_val:.3f} | Max: {max_val:.3f} | Mean: {mean_val:.3f}"
            )

        except Exception as e:
            self.logger.error(f"Error displaying algorithm result: {e}")

    def _update_result_colormap(self, event=None):
        """Update result display with new colormap and sync deployment colormap"""
        # Update the result display
        self._display_algorithm_result()

        # Sync the deployment colormap with the viewing colormap
        # This ensures that the colormap user selects for viewing is also used for deployment
        if hasattr(self, 'deploy_colormap_var'):
            current_colormap = self.colormap_var.get()
            self.deploy_colormap_var.set(current_colormap)
            print(
                f"DEBUG: Colormap synced - Viewing: {current_colormap}, Deployment: {self.deploy_colormap_var.get()}")

    def _sync_viewing_colormap(self, event=None):
        """Sync viewing colormap when deployment colormap is changed"""
        if hasattr(self, 'colormap_var'):
            current_deployment_colormap = self.deploy_colormap_var.get()
            self.colormap_var.set(current_deployment_colormap)
            # Update the display with the new colormap
            self._display_algorithm_result()
            print(
                f"DEBUG: Colormap synced from deployment - Viewing: {self.colormap_var.get()}, Deployment: {current_deployment_colormap}")

    def _save_algorithm(self):
        """Save algorithm to file"""
        equation = self.equation_text_widget.get('1.0', tk.END).strip()
        tool_name = self.tool_name_entry.get().strip()
        description = self.description_text.get('1.0', tk.END).strip()

        if not equation:
            messagebox.showerror("Error", "Please enter an equation.")
            return

        if not tool_name:
            messagebox.showerror("Error", "Please enter a tool name.")
            return

        try:
            # Create algorithm data
            algorithm_data = {
                "tool_name": tool_name,
                "equation": equation,
                "description": description,
                "colormap": self.deploy_colormap_var.get(),
                "created_date": datetime.now().isoformat(),
                "wavelengths": self.wavelengths
            }

            # Save to file
            filename = f"{tool_name.replace(' ', '_').lower()}_algorithm.json"
            filepath = os.path.join(self.results_dir, filename)

            with open(filepath, 'w') as f:
                json.dump(algorithm_data, f, indent=2)

            self.update_status(f"Algorithm saved: {filepath}")
            messagebox.showinfo(
                "Success", f"Algorithm saved successfully:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Save Error", f"Error saving algorithm: {e}")
            self.logger.error(f"Error saving algorithm: {e}")

    def _load_algorithm(self):
        """Load algorithm from file"""
        filepath = filedialog.askopenfilename(
            title="Select Algorithm File",
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
            initialdir=self.results_dir
        )

        if not filepath:
            return

        try:
            with open(filepath, 'r') as f:
                algorithm_data = json.load(f)

            # Load algorithm data
            self.tool_name_entry.delete(0, tk.END)
            self.tool_name_entry.insert(0, algorithm_data.get("tool_name", ""))

            self.equation_text_widget.delete('1.0', tk.END)
            self.equation_text_widget.insert(
                '1.0', algorithm_data.get("equation", ""))

            self.description_text.delete('1.0', tk.END)
            self.description_text.insert(
                '1.0', algorithm_data.get("description", ""))

            self.deploy_colormap_var.set(
                algorithm_data.get("colormap", "viridis"))

            self.update_status(f"Algorithm loaded: {filepath}")
            messagebox.showinfo(
                "Success", f"Algorithm loaded successfully from:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Load Error", f"Error loading algorithm: {e}")
            self.logger.error(f"Error loading algorithm: {e}")

    def _push_to_doctor_interface(self):
        """Push algorithm/equation to doctor interface"""
        try:
            # Get current equation
            if not hasattr(self, 'equation_text_widget'):
                messagebox.showerror(
                    "Error", "Equation builder not available.")
                return

            current_equation = self.equation_text_widget.get(
                '1.0', tk.END).strip()
            if not current_equation:
                messagebox.showerror(
                    "Error", "No equation to transfer.\nPlease create an equation first.")
                return

            # Get tool information (CORRECTED FIELD NAMES)
            tool_name = self.tool_name_entry.get().strip()  # FIXED: correct field name
            if not tool_name:
                messagebox.showerror("Error", "Please enter a tool name.")
                return

            description = self.description_text.get(
                '1.0', tk.END).strip()  # FIXED: correct field name

            # Get the selected colormap for deployment
            colormap = self.deploy_colormap_var.get() if hasattr(
                self, 'deploy_colormap_var') else "viridis"

            # Transfer equation
            equation_transfer = EquationTransfer()
            equation_file, equation_id = equation_transfer.save_equation_for_doctor(
                current_equation, tool_name, description, "", colormap
            )

            # Success message
            messagebox.showinfo(
                "Equation Transferred Successfully!",
                f"Equation and colormap sent to Doctor Interface\n\n"
                f"Name: {tool_name}\n"
                f"Equation: {current_equation}\n"
                f"Colormap: {colormap}\n"
                f"ID: {equation_id}\n\n"
                f"Doctor can now use this equation with the selected colormap for patient analysis."
            )

            self.update_status(f"Equation transferred to doctor: {tool_name}")

        except Exception as e:
            messagebox.showerror(
                "Transfer Failed", f"Error transferring equation:\n{e}")
            self.logger.error(f"Error transferring equation: {e}")

    # ==================== UTILITY METHODS ====================

    def _start_queue_processor(self):
        """Start queue processor for thread-safe GUI updates"""
        def process_queue():
            try:
                while True:
                    task = self.queue.get_nowait()
                    task()
            except queue.Empty:
                pass
            finally:
                self.root.after(50, process_queue)

        self.root.after(50, process_queue)

    def update_status(self, message):
        """Update status bar message"""
        self.status_label.configure(text=message)
        self.logger.info(message)

    def on_closing(self):
        """Handle application closing"""
        self.update_status("Closing application...")
        self.stop_preview()

        if self.camera_connected:
            self.camera.close_device()
            self.camera_connected = False

        if self.root.winfo_exists():
            self.root.destroy()

    # ==================== EQUATION TRANSFER TO DOCTOR ====================

    def create_equation_transfer_section(self, parent):
        """Create equation transfer to doctor section"""
        # Main frame
        transfer_frame = tk.LabelFrame(parent, text="📤 Push Equation to Doctor Interface",
                                       font=('Segoe UI', 11, 'bold'), bg='white', fg='#059669')
        transfer_frame.pack(fill='x', padx=10, pady=10)

        # Current equation display
        current_frame = tk.Frame(
            transfer_frame, bg='#f0f9ff', relief='solid', bd=1)
        current_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(current_frame, text="Current Equation:", bg='#f0f9ff',
                 font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=5, pady=2)

        self.current_equation_display = tk.Label(current_frame, text="No equation created yet",
                                                 bg='#f0f9ff', font=('Segoe UI', 9),
                                                 wraplength=500, justify='left', fg='#666666')
        self.current_equation_display.pack(anchor='w', padx=5, pady=2)

        # Equation information form
        info_frame = tk.Frame(transfer_frame, bg='white')
        info_frame.pack(fill='x', padx=10, pady=5)

        # Equation name
        tk.Label(info_frame, text="Equation Name:", bg='white',
                 font=('Segoe UI', 9, 'bold')).grid(row=0, column=0, sticky='w', padx=5, pady=2)
        self.equation_name_entry = tk.Entry(
            info_frame, width=30, font=('Segoe UI', 9))
        self.equation_name_entry.grid(
            row=0, column=1, padx=5, pady=2, sticky='w')

        # Description
        tk.Label(info_frame, text="Clinical Description:", bg='white',
                 font=('Segoe UI', 9, 'bold')).grid(row=1, column=0, sticky='nw', padx=5, pady=0)
        self.equation_desc_text = tk.Text(
            info_frame, height=2, width=35, font=('Segoe UI', 9))
        self.equation_desc_text.grid(
            row=1, column=1, padx=5, pady=2, sticky='w')

        # Usage notes
        tk.Label(info_frame, text="Usage Instructions:", bg='white',
                 font=('Segoe UI', 9, 'bold')).grid(row=2, column=0, sticky='nw', padx=5, pady=2)
        self.equation_notes_text = tk.Text(
            info_frame, height=2, width=35, font=('Segoe UI', 9))
        self.equation_notes_text.grid(
            row=2, column=1, padx=5, pady=2, sticky='w')

        # Status and button frame
        button_frame = tk.Frame(transfer_frame, bg='white')
        button_frame.pack(fill='x', padx=10, pady=5)

        # Status label
        self.transfer_status_label = tk.Label(button_frame, text="Create an equation to enable transfer",
                                              bg='white', fg='#666666', font=('Segoe UI', 9))
        self.transfer_status_label.pack(pady=5)

        # Transfer button
        self.transfer_equation_btn = tk.Button(
            button_frame,
            text="📤 Push Equation to Doctor",
            font=('Segoe UI', 11, 'bold'),
            bg='#059669',
            fg='white',
            height=2,
            command=self.transfer_equation_action,
            state='disabled'
        )
        self.transfer_equation_btn.pack(fill='x', pady=5)

        # Example text
        example_frame = tk.Frame(
            transfer_frame, bg='#fef3c7', relief='solid', bd=1)
        example_frame.pack(fill='x', padx=10, pady=5)

        example_text = """💡 Example:
Name: "Melanin Index"
Description: "Measures melanin concentration in skin tissue"
Instructions: "Higher values indicate more melanin. Normal range: 0.1-0.8"
"""
        tk.Label(example_frame, text=example_text, bg='#fef3c7',
                 font=('Segoe UI', 8), justify='left').pack(padx=5, pady=5)

    def update_equation_display(self):
        """Update the current equation display and transfer availability"""
        if hasattr(self, 'equation_text_widget'):
            current_eq = self.equation_text_widget.get('1.0', tk.END).strip()
            if current_eq and current_eq != "":
                # Update display
                self.current_equation_display.config(
                    text=current_eq,
                    fg='#059669'
                )

                # Enable transfer
                self.transfer_equation_btn.config(state='normal')
                self.transfer_status_label.config(
                    text="✅ Equation ready to transfer",
                    fg='#059669'
                )
            else:
                # No equation
                self.current_equation_display.config(
                    text="No equation created yet",
                    fg='#666666'
                )

                # Disable transfer
                self.transfer_equation_btn.config(state='disabled')
                self.transfer_status_label.config(
                    text="Create an equation to enable transfer",
                    fg='#666666'
                )
        else:
            # No equation widget
            self.current_equation_display.config(
                text="Equation builder not available",
                fg='#dc2626'
            )
            self.transfer_equation_btn.config(state='disabled')

    def transfer_equation_action(self):
        """Transfer current equation to doctor interface"""
        if not hasattr(self, 'equation_text_widget'):
            messagebox.showerror("Error", "Equation builder not available.")
            return

        current_equation = self.equation_text_widget.get('1.0', tk.END).strip()
        if not current_equation:
            messagebox.showerror(
                "Error", "No equation to transfer.\nPlease create an equation first.")
            return

        equation_name = self.equation_name_entry.get().strip()
        if not equation_name:
            messagebox.showerror("Error", "Please enter an equation name.")
            return

        description = self.equation_desc_text.get('1.0', tk.END).strip()
        notes = self.equation_notes_text.get('1.0', tk.END).strip()

        # Get the selected colormap for deployment
        colormap = self.deploy_colormap_var.get() if hasattr(
            self, 'deploy_colormap_var') else "viridis"

        try:
            # Save equation and colormap for doctor
            equation_transfer = EquationTransfer()
            equation_file, equation_id = equation_transfer.save_equation_for_doctor(
                current_equation, equation_name, description, notes, colormap
            )

            # Success message
            messagebox.showinfo(
                "Equation Transferred Successfully!",
                f"Equation and colormap sent to Doctor Interface\n\n"
                f"Name: {equation_name}\n"
                f"Equation: {current_equation}\n"
                f"Colormap: {colormap}\n"
                f"ID: {equation_id}\n\n"
                f"Doctor can now use this equation with the selected colormap for patient analysis."
            )

            # Update status
            self.transfer_status_label.config(
                text=f"Transferred: {equation_name}",
                fg='#059669'
            )

            # Clear form (but keep equation)
            self.equation_name_entry.delete(0, tk.END)
            self.equation_desc_text.delete('1.0', tk.END)
            self.equation_notes_text.delete('1.0', tk.END)

            self.update_status(
                f"Equation transferred to doctor: {equation_name}")

        except Exception as e:
            messagebox.showerror(
                "Transfer Failed", f"Error transferring equation:\n{e}")
            if hasattr(self, 'logger'):
                self.logger.error(f"Error transferring equation: {e}")

    def setup_equation_monitoring(self):
        """Setup monitoring of equation text widget for real-time updates"""
        if hasattr(self, 'equation_text_widget'):
            # Bind to text change events
            self.equation_text_widget.bind(
                '<KeyRelease>', lambda e: self.update_equation_display())
            self.equation_text_widget.bind(
                '<Button-1>', lambda e: self.root.after(100, self.update_equation_display))

            # Initial update
            self.update_equation_display()


if __name__ == '__main__':
    root = tk.Tk()
    # ✅ FIXED: Now properly initializes with CameraConfig
    app = ResearcherInterface(root)

    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)

    # Show initial tab
    app._switch_main_tab("camera")

    root.mainloop()
