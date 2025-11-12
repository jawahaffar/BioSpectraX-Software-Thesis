
from src.envi_exporter import save_hypercube_for_scyven  # Added for BSQ/HDR export
from src.hyperspectral_preprocessor import CameraConfig, HyperspectralPreprocessor
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import numpy as np
import os
import sys
import threading
import time
import traceback
import queue
import cv2

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Try to import ximea API, use simulation if not available
try:
    from ximea import xiapi
    XIMEA_AVAILABLE = True
except ImportError:
    print("Ximea API not available, using simulation mode")
    XIMEA_AVAILABLE = False


class XimeaCamera:
    """Class for controlling the Ximea camera."""

    def __init__(self, width=2048, height=1088, exposure=50000, gain=0.0):
        self.width = width
        self.height = height
        self.exposure = int(exposure)  # Ensure exposure is integer
        self.gain = float(gain)

        if XIMEA_AVAILABLE:
            self.cam = xiapi.Camera()
            self.image = xiapi.Image()
        else:
            self.cam = None
            self.image = None
        self.is_connected = False
        self.acquisition_lock = threading.Lock()  # Lock for camera acquisition methods

    def open_device(self):
        if XIMEA_AVAILABLE:
            try:
                self.cam.open_device()
                self.cam.set_imgdataformat("XI_RAW16")
                self.cam.set_width(self.width)
                self.cam.set_height(self.height)
                self.cam.set_exposure(self.exposure)
                self.cam.set_gain(self.gain)
                self.is_connected = True
                print(
                    f"Camera opened with Exposure: {self.exposure} µs, Gain: {self.gain} dB")
                return True
            except Exception as e:
                print(f"Error opening camera: {e}")
                self.is_connected = False
                return False
        else:
            print(
                f"Simulation mode: Camera device opened with Exposure: {self.exposure} µs, Gain: {self.gain} dB")
            self.is_connected = True
            return True

    def start_acquisition(self):
        with self.acquisition_lock:
            if XIMEA_AVAILABLE and self.is_connected:
                self.cam.start_acquisition()
            elif self.is_connected:  # Simulation mode
                print("Simulation mode: Acquisition started")
            # else: print("Camera not connected, cannot start acquisition") # Optional: log if not connected

    def stop_acquisition(self):
        with self.acquisition_lock:
            if XIMEA_AVAILABLE and self.is_connected:
                self.cam.stop_acquisition()
            elif self.is_connected:  # Simulation mode
                print("Simulation mode: Acquisition stopped")
            # else: print("Camera not connected, cannot stop acquisition") # Optional

    def close_device(self):
        with self.acquisition_lock:
            if XIMEA_AVAILABLE and self.is_connected:
                self.cam.close_device()
                self.is_connected = False
                print("Ximea camera device closed.")
            elif self.is_connected:  # Simulation mode
                self.is_connected = False
                print("Simulation mode: Camera device closed")
            # else: print("Camera not connected or already closed.") # Optional

    def get_frame(self):
        with self.acquisition_lock:
            if XIMEA_AVAILABLE and self.is_connected:
                try:
                    self.cam.get_image(self.image, timeout=1000)  # Add timeout
                    return self.image.get_image_data_numpy()
                except Exception as e:
                    print(f"Error getting frame from Ximea camera: {e}")
                    return None
            elif self.is_connected:  # Simulation mode
                time.sleep(0.01)
                simulated_image = np.zeros(
                    (self.height, self.width), dtype=np.uint16)
                for y in range(self.height):
                    for x in range(self.width):
                        pattern_val = ((x % 16) * 16 + (y % 16)
                                       * 16) % 4096  # Simplified pattern
                        simulated_image[y, x] = pattern_val
                noise = np.random.normal(0, 50, (self.height, self.width)).astype(
                    np.int16)  # Reduced noise
                simulated_image = np.clip(
                    simulated_image + noise, 0, 65535).astype(np.uint16)
                return simulated_image
            return None  # Not connected


class DoctorInterface:
    FIXED_EXPOSURE = 50000
    FIXED_GAIN = 0.0

    def __init__(self, root, xml_path=None):
        self.root = root
        self.root.title("Skin Analysis - RGB Viewer (Fixed Settings)")
        self.root.geometry("1280x800")

        self.xml_path = xml_path
        self.camera = XimeaCamera(
            exposure=self.FIXED_EXPOSURE, gain=self.FIXED_GAIN)
        self.camera_connected = False

        self.preview_running = False
        self.preview_thread = None
        self.preview_stop_event = threading.Event()

        self.config = CameraConfig(xml_path)
        self.preprocessor = HyperspectralPreprocessor(self.config)

        self.raw_image = None
        self.white_ref = None
        self.dark_ref = None
        self.hypercube = None
        self.rgb_image_display = None

        # Biomarker preview variables
        self.preview_mode = "rgb"  # "rgb", "hemoglobin", "melanin", "erythema"
        self.biomarker_buttons_enabled = False

        self.is_processing = False
        self.status_var = tk.StringVar(
            value=f"Ready. Exp: {self.FIXED_EXPOSURE}µs, Gain: {self.FIXED_GAIN}dB (Fixed)")
        self.progress_var = tk.DoubleVar(value=0)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        self.capture_dir = os.path.join(self.base_dir, "captured_images")
        self.reference_dir = os.path.join(self.base_dir, "references")
        self.results_dir = os.path.join(self.base_dir, "analysis_results")

        for directory in [self.capture_dir, self.reference_dir, self.results_dir]:
            os.makedirs(directory, exist_ok=True)

        self.queue = queue.Queue()
        self.create_gui()
        self.try_load_references()
        self.check_queue()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def check_queue(self):
        try:
            while True:
                task = self.queue.get_nowait()
                if callable(task):
                    task()
                self.queue.task_done()
        except queue.Empty:
            pass  # Queue is empty, do nothing
        except Exception as e:
            print(f"Error processing queue task: {e}")
            traceback.print_exc()
        finally:
            if self.root.winfo_exists():  # Check if root window still exists
                self.root.after(100, self.check_queue)

    def create_gui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)

        viz_frame = ttk.LabelFrame(left_frame, text="Visualization")
        viz_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        raw_frame = ttk.LabelFrame(viz_frame, text="Raw Image / Preview")
        raw_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.raw_canvas = tk.Canvas(
            raw_frame, bg="black", width=400, height=300)
        self.raw_canvas.pack(fill=tk.BOTH, expand=True)
        self.raw_canvas.create_text(
            200, 150, text="Preview/Raw Image", fill="white", font=("Arial", 12))

        analysis_frame_label = ttk.LabelFrame(
            viz_frame, text="RGB Visualization")
        analysis_frame_label.grid(
            row=0, column=1, padx=5, pady=5, sticky="nsew")
        self.analysis_canvas = tk.Canvas(
            analysis_frame_label, bg="black", width=400, height=300)
        self.analysis_canvas.pack(fill=tk.BOTH, expand=True)
        self.analysis_canvas.create_text(
            200, 150, text="Processed RGB", fill="white", font=("Arial", 12))

        viz_frame.grid_columnconfigure(0, weight=1)
        viz_frame.grid_columnconfigure(1, weight=1)
        viz_frame.grid_rowconfigure(0, weight=1)

        self.create_control_panel(right_frame)

        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=5, pady=5)
        status_label = ttk.Label(
            status_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=5)
        self.progress_bar = ttk.Progressbar(
            status_frame, variable=self.progress_var, maximum=100)

    def create_control_panel(self, parent):
        connection_frame = ttk.LabelFrame(parent, text="Camera Connection")
        connection_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(connection_frame, text="Connect", command=self.connect_camera).grid(
            row=0, column=0, padx=5, pady=5)
        ttk.Button(connection_frame, text="Disconnect", command=self.disconnect_camera).grid(
            row=0, column=1, padx=5, pady=5)

        fixed_settings_frame = ttk.LabelFrame(
            parent, text="Camera Settings (Fixed)")
        fixed_settings_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(fixed_settings_frame, text=f"Exposure: {self.FIXED_EXPOSURE} µs").pack(
            anchor=tk.W, padx=5, pady=2)
        ttk.Label(fixed_settings_frame, text=f"Gain: {self.FIXED_GAIN} dB").pack(
            anchor=tk.W, padx=5, pady=2)

        capture_frame = ttk.LabelFrame(parent, text="Capture")
        capture_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(capture_frame, text="Start Preview", command=self.start_preview).grid(
            row=0, column=0, padx=5, pady=5)
        ttk.Button(capture_frame, text="Stop Preview", command=self.stop_preview).grid(
            row=0, column=1, padx=5, pady=5)
        ttk.Button(capture_frame, text="Capture Object", command=self.capture_object).grid(
            row=1, column=0, padx=5, pady=5)
        ttk.Button(capture_frame, text="Capture White Ref",
                   command=self.capture_white).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(capture_frame, text="Capture Dark Ref",
                   command=self.capture_dark).grid(row=2, column=0, padx=5, pady=5)

        # Biomarker preview controls
        biomarker_frame = ttk.LabelFrame(parent, text="Biomarker Preview")
        biomarker_frame.pack(fill=tk.X, padx=5, pady=5)

        self.preview_mode_var = tk.StringVar(value="rgb")

        self.rgb_radio = ttk.Radiobutton(biomarker_frame, text="RGB", variable=self.preview_mode_var,
                                         value="rgb", command=self.on_preview_mode_change)
        self.rgb_radio.grid(row=0, column=0, padx=5, pady=2, sticky="w")

        self.hemoglobin_radio = ttk.Radiobutton(biomarker_frame, text="Hemoglobin", variable=self.preview_mode_var,
                                                value="hemoglobin", command=self.on_preview_mode_change)
        self.hemoglobin_radio.grid(row=1, column=0, padx=5, pady=2, sticky="w")

        self.melanin_radio = ttk.Radiobutton(biomarker_frame, text="Melanin", variable=self.preview_mode_var,
                                             value="melanin", command=self.on_preview_mode_change)
        self.melanin_radio.grid(row=2, column=0, padx=5, pady=2, sticky="w")

        self.erythema_radio = ttk.Radiobutton(biomarker_frame, text="Live Perfusion Map", variable=self.preview_mode_var,
                                              value="erythema", command=self.on_preview_mode_change)
        self.erythema_radio.grid(row=3, column=0, padx=5, pady=2, sticky="w")

        # Initially disable biomarker buttons
        self.update_biomarker_buttons_state()

        analysis_panel_frame = ttk.LabelFrame(parent, text="Analysis & Export")
        analysis_panel_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(analysis_panel_frame, text="Process Current Image", command=self.process_image).grid(
            row=0, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        ttk.Button(analysis_panel_frame, text="Save Results", command=self.save_rgb_and_hypercube).grid(
            row=1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        load_frame = ttk.LabelFrame(parent, text="Load")
        load_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(load_frame, text="Load Object", command=self.load_object).grid(
            row=0, column=0, padx=5, pady=5)
        ttk.Button(load_frame, text="Load White Ref", command=self.load_white).grid(
            row=0, column=1, padx=5, pady=5)
        ttk.Button(load_frame, text="Load Dark Ref", command=self.load_dark).grid(
            row=1, column=0, padx=5, pady=5)
        ttk.Button(load_frame, text="Load Hypercube (.bsq)",
                   command=self.load_hypercube_file).grid(row=1, column=1, padx=5, pady=5)

    def update_status(self, message):
        if self.root.winfo_exists():
            self.status_var.set(message)
        print(message)

    def show_progress(self, show=True):
        if not self.root.winfo_exists():
            return
        if show:
            if not self.progress_bar.winfo_ismapped():
                self.progress_bar.pack(
                    side=tk.RIGHT, fill=tk.X, expand=True, padx=5, pady=5)
        else:
            if self.progress_bar.winfo_ismapped():
                self.progress_bar.pack_forget()
        self.root.update_idletasks()

    def set_progress(self, value):
        if self.root.winfo_exists():
            self.progress_var.set(value)
            self.root.update_idletasks()

    def _display_image_on_canvas(self, image_data, canvas, is_raw_mosaic=False):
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
                    img_pil = Image.fromarray(
                        image_data.astype(np.uint8))  # Assuming uint8 RGB
                elif image_data.ndim == 2:
                    img_pil = Image.fromarray(image_data.astype(
                        np.uint8), mode="L")  # Assuming uint8 Grayscale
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

            if canvas == self.raw_canvas:
                self.raw_photo_image = photo_image
            elif canvas == self.analysis_canvas:
                self.analysis_photo_image = photo_image
            else:
                canvas.image = photo_image  # Fallback

        except Exception as e:
            if canvas.winfo_exists():
                canvas.delete("all")
                canvas.create_text(canvas.winfo_width(
                )//2, canvas.winfo_height()//2, text="Display Error", fill="red")
            self.queue.put(lambda: self.update_status(f"Display error: {e}"))
            traceback.print_exc()

    def queue_display_raw_image(self, image_data):
        self.queue.put(lambda: self._display_image_on_canvas(
            image_data, self.raw_canvas, is_raw_mosaic=True))

    def queue_display_analysis_image(self, image_data):
        pil_image = None
        if isinstance(image_data, np.ndarray) and image_data.ndim == 3 and image_data.shape[2] == 3:
            if image_data.dtype != np.uint8:
                image_data_u8 = cv2.normalize(
                    image_data, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            else:
                image_data_u8 = image_data
            pil_image = Image.fromarray(image_data_u8)
        elif isinstance(image_data, Image.Image):
            pil_image = image_data

        self.rgb_image_display = pil_image  # Store for saving
        self.queue.put(lambda: self._display_image_on_canvas(
            pil_image, self.analysis_canvas, is_raw_mosaic=False))

    def connect_camera(self):
        if self.camera.open_device():
            self.camera_connected = True
            self.update_status(
                f"Camera connected. Exp: {self.FIXED_EXPOSURE}µs, Gain: {self.FIXED_GAIN}dB")
        else:
            self.camera_connected = False
            self.update_status("Failed to connect camera")

    def disconnect_camera(self):
        self.stop_preview()
        if self.camera_connected:
            self.camera.close_device()
            self.camera_connected = False
            self.update_status("Camera disconnected.")
        else:
            self.update_status("Camera not connected or already disconnected.")

    def _threaded_preview_worker(self):
        self.queue.put(lambda: self.update_status("Preview thread started."))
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

                    # Generate preview based on current mode (no real-time calibration)
                    current_mode = self.preview_mode

                    if current_mode == "hemoglobin" and self.biomarker_buttons_enabled:
                        preview_image = self._generate_hemoglobin_preview(
                            hypercube_preview)
                    elif current_mode == "melanin" and self.biomarker_buttons_enabled:
                        preview_image = self._generate_melanin_preview(
                            hypercube_preview)
                    elif current_mode == "erythema" and self.biomarker_buttons_enabled:
                        preview_image = self._generate_erythema_preview(
                            hypercube_preview)
                    else:
                        # Default to RGB or fallback
                        preview_image = self._generate_rgb_preview(
                            hypercube_preview)

                    if preview_image is not None:
                        self.queue.put(lambda: self._display_image_on_canvas(
                            preview_image, self.raw_canvas, is_raw_mosaic=False))
                    else:
                        self.queue.put(lambda: self._display_image_on_canvas(
                            None, self.raw_canvas))

                    frame_count += 1
                else:
                    self.queue.put(lambda: self.update_status(
                        "Preview: No frame from camera."))
                    time.sleep(0.1)

                sleep_duration = max(0, 0.05 - (time.time() - start_time))
                time.sleep(sleep_duration)

                current_time = time.time()
                if current_time - last_log_time >= 5.0:
                    # print(f"Preview FPS: {frame_count / (current_time - last_log_time):.2f}")
                    frame_count, last_log_time = 0, current_time
            except Exception as e:
                self.queue.put(lambda: self.update_status(
                    f"Preview thread error: {e}"))
                traceback.print_exc()
                self.preview_stop_event.set()
                break
        self.queue.put(lambda: self.update_status("Preview thread stopped."))

    def start_preview(self):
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
            self.update_status(f"Cam acq start error: {e}")
            messagebox.showerror("Camera Error", f"{e}")
            self.preview_running = False
            return

        self.preview_thread = threading.Thread(
            target=self._threaded_preview_worker, daemon=True)
        self.preview_thread.start()

    def stop_preview(self):
        if not self.preview_running and not (self.preview_thread and self.preview_thread.is_alive()):
            return
        self.preview_running = False
        self.preview_stop_event.set()
        if self.preview_thread and self.preview_thread.is_alive():
            self.preview_thread.join(timeout=1.5)
            if self.preview_thread.is_alive():
                self.queue.put(lambda: self.update_status(
                    "Preview thread join timeout."))
        if self.camera_connected:
            try:
                self.camera.stop_acquisition()
            except Exception as e:
                self.queue.put(lambda: self.update_status(
                    f"Cam acq stop error: {e}"))
        self.preview_thread = None
        self.queue.put(lambda: self.update_status("Preview stopped."))

    def _save_image_threaded(self, frame_to_save, filepath, image_type):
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

    def _capture_image_action(self, image_type):
        if not self.camera_connected:
            messagebox.showerror("Error", "Camera not connected.")
            return None

        original_preview_state = self.preview_running or (
            self.preview_thread and self.preview_thread.is_alive())
        if original_preview_state:
            self.queue.put(lambda: self.update_status(
                "Stopping preview for capture..."))
            self.stop_preview()

        self.queue.put(lambda: self.update_status(
            f"Capturing {image_type}..."))
        frame = None
        try:
            self.camera.start_acquisition()
            # Increased delay for camera to stabilize frame for capture
            time.sleep(0.15)
            frame = self.camera.get_frame()
        except Exception as e:
            self.queue.put(lambda: self.update_status(f"Capture error: {e}"))
            traceback.print_exc()
        finally:
            if self.camera_connected:
                self.camera.stop_acquisition()

        if frame is None:
            self.queue.put(lambda: self.update_status(
                f"Failed to capture {image_type}."))
        else:
            self.queue.put(lambda: self.update_status(
                f"{image_type} captured."))

        if frame is not None:
            filename_base = f"{image_type.lower().replace(' ', '_')}_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}"
            save_dir = self.reference_dir if "reference" in image_type.lower(
            ) or "ref" in image_type.lower() else self.capture_dir
            filepath = os.path.join(save_dir, f"{filename_base}.tiff")
            threading.Thread(target=self._save_image_threaded, args=(
                frame.copy(), filepath, image_type), daemon=True).start()

        if original_preview_state:
            self.queue.put(lambda: self.update_status("Restarting preview..."))
            self.root.after(300, self.start_preview)  # Delay restart slightly
        return frame

    def capture_object(self):
        captured_frame = self._capture_image_action("Object Image")
        if captured_frame is not None:
            self.raw_image = captured_frame
            self.queue_display_raw_image(self.raw_image.copy())
            self.process_image()

    def capture_white(self):
        captured_frame = self._capture_image_action("White Reference")
        if captured_frame is not None:
            self.white_ref = captured_frame
            self.queue_display_raw_image(self.white_ref.copy())
            if self.preprocessor:
                self.preprocessor.set_white_reference(self.white_ref)
            # Enable biomarker buttons if both refs available
            self.update_biomarker_buttons_state()
            self.queue.put(lambda: self.update_status(
                "White ref set; saving in background."))

    def capture_dark(self):
        captured_frame = self._capture_image_action("Dark Reference")
        if captured_frame is not None:
            self.dark_ref = captured_frame
            self.queue_display_raw_image(self.dark_ref.copy())
            if self.preprocessor:
                self.preprocessor.set_dark_reference(self.dark_ref)
            # Enable biomarker buttons if both refs available
            self.update_biomarker_buttons_state()
            self.queue.put(lambda: self.update_status(
                "Dark ref set; saving in background."))

    def _load_image_action(self, image_type, title):
        filepath = filedialog.askopenfilename(title=title, filetypes=[(
            "TIFF", "*.tiff;*.tif"), ("PNG", "*.png"), ("All", "*.*")])
        if not filepath:
            return None
        try:
            img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
            if img is None:
                raise IOError(f"imread returned None for {filepath}.")
            self.update_status(f"{image_type} loaded from {filepath}")
            return img
        except Exception as e:
            self.update_status(f"Load error: {e}")
            messagebox.showerror("Load Error", f"{e}")
            traceback.print_exc()
            return None

    def load_object(self):
        loaded_img = self._load_image_action(
            "Object Image", "Select Object Image")
        if loaded_img is not None:
            self.raw_image = loaded_img
            self.queue_display_raw_image(self.raw_image.copy())
            self.process_image()

    def load_white(self):
        loaded_img = self._load_image_action(
            "White Reference", "Select White Reference")
        if loaded_img is not None:
            self.white_ref = loaded_img
            self.queue_display_raw_image(self.white_ref.copy())
            if self.preprocessor:
                self.preprocessor.set_white_reference(self.white_ref)
                self.update_status("White ref set from file.")

    def load_dark(self):
        loaded_img = self._load_image_action(
            "Dark Reference", "Select Dark Reference")
        if loaded_img is not None:
            self.dark_ref = loaded_img
            self.queue_display_raw_image(self.dark_ref.copy())
            if self.preprocessor:
                self.preprocessor.set_dark_reference(self.dark_ref)
                self.update_status("Dark ref set from file.")

    def try_load_references(self):
        for ref_type, attr_name, filename_suffix in [
            ("White Ref", "white_ref",
             f"white_reference_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}.tiff"),
                ("Dark Ref", "dark_ref", f"dark_reference_exp{self.FIXED_EXPOSURE}_gain{int(self.FIXED_GAIN)}.tiff")]:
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
                    else:
                        self.update_status(
                            f"Failed auto-load {ref_type} (imread None): {filename_suffix}")
                except Exception as e:
                    self.update_status(f"Error auto-loading {ref_type}: {e}")
            else:
                self.update_status(
                    f"No auto-loadable {ref_type} found: {filename_suffix}.")

        # Update biomarker button states after loading references
        self.update_biomarker_buttons_state()

    def process_image(self):
        if self.raw_image is None:
            messagebox.showerror(
                "Error", "No object image captured. Please capture an object image first.")
            return
        if self.white_ref is None or self.dark_ref is None:
            messagebox.showerror(
                "Error", "White and Dark references are required for accurate processing.\n\nPlease capture both references first:\n1. Capture White Reference\n2. Capture Dark Reference\n3. Then process the object image")
            return
        if self.is_processing:
            messagebox.showinfo(
                "Processing", "Already processing an image. Please wait.")
            return

        self.is_processing = True
        self.queue.put(lambda: self.show_progress(True))
        self.queue.put(lambda: self.set_progress(0))
        self.queue.put(lambda: self.update_status(
            "Processing object image..."))

        def _thread_func():
            try:
                if self.preprocessor:
                    if self.white_ref is not None:
                        self.preprocessor.set_white_reference(self.white_ref)
                    if self.dark_ref is not None:
                        self.preprocessor.set_dark_reference(self.dark_ref)
                self.queue.put(lambda: self.set_progress(10))
                raw_float = self.raw_image.astype(np.float32)
                _, hypercube_data = self.preprocessor.preprocess_image(
                    raw_float)
                self.hypercube = hypercube_data
                self.queue.put(lambda: self.set_progress(70))

                if self.hypercube is None or self.hypercube.shape[0] == 0:
                    self.queue.put(lambda: self.update_status(
                        "Processing done. No hypercube."))
                    self.queue.put(
                        lambda: self.queue_display_analysis_image(None))
                else:
                    num_bands = self.hypercube.shape[0]
                    r, g, b = min(15, num_bands-1), min(8,
                                                        num_bands-1), min(2, num_bands-1)
                    if not (num_bands > r and num_bands > g and num_bands > b and r >= 0 and g >= 0 and b >= 0):
                        if num_bands >= 3:
                            r, g, b = 0, 1, 2
                        elif num_bands == 2:
                            r, g, b = 0, 1, 0
                        elif num_bands == 1:
                            r, g, b = 0, 0, 0
                        else:
                            self.queue.put(
                                lambda: self.queue_display_analysis_image(None))
                            self.queue.put(
                                lambda: self.update_status("Not enough bands."))
                            return
                    rgb_viz = self.preprocessor.create_rgb_visualization(
                        self.hypercube, r_idx=r, g_idx=g, b_idx=b)
                    self.queue.put(
                        lambda: self.queue_display_analysis_image(rgb_viz))
                    self.queue.put(lambda: self.update_status(
                        "Processing & RGB viz complete."))
                self.queue.put(lambda: self.set_progress(100))
            except Exception as e:
                self.queue.put(lambda: self.update_status(
                    f"Processing error: {e}"))
                self.queue.put(lambda: messagebox.showerror(
                    "Processing Error", f"{e}"))
                traceback.print_exc()
            finally:
                self.queue.put(lambda: self.show_progress(False))
                self.queue.put(lambda: setattr(self, 'is_processing', False))
        threading.Thread(target=_thread_func, daemon=True).start()

    def save_rgb_and_hypercube(self):
        if self.hypercube is None and self.rgb_image_display is None:
            messagebox.showerror("Error", "No data to save.")
            return
        filepath_base = filedialog.asksaveasfilename(title="Save Results - Base name", defaultextension=".png", filetypes=[
                                                     ("PNG (RGB)", "*.png"), ("JPEG (RGB)", "*.jpg"), ("ENVI BSQ/HDR", "*.*")], initialdir=self.results_dir)
        if not filepath_base:
            return

        def _save_worker():
            if self.rgb_image_display is not None:
                try:
                    rgb_name = filepath_base if (filepath_base.lower().endswith(".png") or filepath_base.lower(
                    ).endswith(".jpg")) else os.path.splitext(filepath_base)[0] + "_rgb.png"
                    self.rgb_image_display.save(rgb_name)
                    self.queue.put(lambda: self.update_status(
                        f"RGB saved: {rgb_name}"))
                except Exception as e:
                    self.queue.put(lambda: self.update_status(
                        f"RGB save error: {e}"))
                    self.queue.put(lambda: messagebox.showerror(
                        "Save Error", f"{e}"))
                    traceback.print_exc()
            else:
                self.queue.put(lambda: self.update_status("No RGB to save."))
            if self.hypercube is not None:
                try:
                    hc_name_base = os.path.splitext(filepath_base)[0]
                    if hc_name_base.lower().endswith("_rgb"):
                        hc_name_base = hc_name_base[:-4]
                    df, hf = save_hypercube_for_scyven(
                        self.hypercube, hc_name_base, wavelengths=self.config.wavelengths if self.config else None)
                    self.queue.put(lambda: self.update_status(
                        f"Hypercube saved: {df}, {hf}"))
                except Exception as e:
                    self.queue.put(lambda: self.update_status(
                        f"Hypercube save error: {e}"))
                    self.queue.put(lambda: messagebox.showerror(
                        "Save Error", f"{e}"))
                    traceback.print_exc()
            else:
                self.queue.put(lambda: self.update_status(
                    "No hypercube to save."))
            self.queue.put(lambda: self.update_status(
                "Finished saving results."))
        self.update_status("Saving results in background...")
        threading.Thread(target=_save_worker, daemon=True).start()

    def load_hypercube_file(self):
        fp = filedialog.askopenfilename(title="Select ENVI BSQ data file", filetypes=[
                                        ("ENVI BSQ", "*.bsq"), ("All", "*.*")])
        if not fp:
            return
        hdr_fp_bsq, hdr_fp_gen = fp.replace(
            ".bsq", ".hdr"), os.path.splitext(fp)[0]+".hdr"
        hdr_fp = hdr_fp_bsq if os.path.exists(hdr_fp_bsq) else (
            hdr_fp_gen if os.path.exists(hdr_fp_gen) else None)
        if not hdr_fp:
            messagebox.showerror("Error", f".hdr not found for {fp}")
            return

        self.update_status(f"Loading hypercube from {fp}...")
        self.queue.put(lambda: self.show_progress(True))
        self.queue.put(lambda: self.set_progress(0))

        def _load_worker():
            try:
                self.queue.put(lambda: self.set_progress(10))
                hdr_info = {}
                with open(hdr_fp, "r") as f:
                    for line in f:
                        if "=" in line:
                            k, v = line.split("=", 1)
                            hdr_info[k.strip()] = v.strip()
                s, l, b = int(hdr_info.get("samples", 0)), int(
                    hdr_info.get("lines", 0)), int(hdr_info.get("bands", 0))
                dt, itl = int(hdr_info.get("data type", 0)), hdr_info.get(
                    "interleave", "bsq").lower()
                if not (s > 0 and l > 0 and b > 0):
                    raise ValueError("Invalid HDR dims.")
                if itl != "bsq":
                    raise NotImplementedError(
                        f"Interleave '{itl}' unsupported.")
                dmap = {1: np.uint8, 2: np.int16, 3: np.int32,
                        4: np.float32, 5: np.float64, 12: np.uint16, 13: np.uint32}
                np_dt = dmap.get(dt)
                if np_dt is None:
                    raise ValueError(f"Unsupported HDR data type '{dt}'.")
                self.queue.put(lambda: self.set_progress(30))

                # memmap_data = np.memmap(fp, dtype=np_dt, mode='r', shape=(b,l,s))
                # self.hypercube = np.array(memmap_data); del memmap_data
                # Direct read for simplicity and to avoid potential memmap issues with small files or specific OS. For very large files, memmap is better.
                self.hypercube = np.fromfile(
                    fp, dtype=np_dt).reshape((b, l, s))

                self.queue.put(lambda: self.set_progress(70))
                num_b_loaded = self.hypercube.shape[0]
                r, g, b_idx = min(15, num_b_loaded-1), min(8,
                                                           num_b_loaded-1), min(2, num_b_loaded-1)
                # Add band index fallback logic here too
                if not (num_b_loaded > r and num_b_loaded > g and num_b_loaded > b_idx and r >= 0 and g >= 0 and b_idx >= 0):
                    if num_b_loaded >= 3:
                        r, g, b_idx = 0, 1, 2
                    # ... (rest of fallback logic) ...

                if self.preprocessor:
                    rgb_viz = self.preprocessor.create_rgb_visualization(
                        self.hypercube, r_idx=r, g_idx=g, b_idx=b_idx)
                else:
                    raise RuntimeError(
                        "Preprocessor needed for RGB viz from loaded hypercube.")
                self.queue.put(
                    lambda: self.queue_display_analysis_image(rgb_viz))
                self.queue.put(lambda: self.update_status(
                    f"Hypercube loaded & visualized from {fp}"))
                self.queue.put(lambda: self.set_progress(100))
            except Exception as e:
                self.queue.put(lambda: self.update_status(
                    f"Load hypercube error: {e}"))
                self.queue.put(lambda: messagebox.showerror(
                    "Load Hypercube Error", f"{e}"))
                traceback.print_exc()
            finally:
                self.queue.put(lambda: self.show_progress(False))
        threading.Thread(target=_load_worker, daemon=True).start()

    def update_biomarker_buttons_state(self):
        """Update the state of biomarker preview buttons based on reference availability."""
        references_available = self.white_ref is not None and self.dark_ref is not None
        self.biomarker_buttons_enabled = references_available

        # Enable/disable biomarker radio buttons
        state = "normal" if references_available else "disabled"
        self.hemoglobin_radio.configure(state=state)
        self.melanin_radio.configure(state=state)
        self.erythema_radio.configure(state=state)

        # If references not available and current mode is biomarker, switch to RGB
        if not references_available and self.preview_mode_var.get() != "rgb":
            self.preview_mode_var.set("rgb")
            self.preview_mode = "rgb"

    def on_preview_mode_change(self):
        """Handle preview mode change event."""
        new_mode = self.preview_mode_var.get()
        self.preview_mode = new_mode
        self.update_status(f"Switched to {new_mode} preview mode")

    def _apply_reference_calibration(self, hypercube):
        """
        Apply reference calibration to hyperspectral cube.

        NOTE: This method is NOT used in real-time preview to maintain biomarker map quality.
        Real-time calibration was removed due to quality degradation issues.
        Calibration is applied only during post-capture analysis.
        """
        try:
            if self.white_ref is None or self.dark_ref is None:
                return hypercube

            # Convert references to hyperspectral cubes if needed
            if len(self.white_ref.shape) == 2:  # Raw image format
                white_ref_cube = self.preprocessor.convert_to_hyperspectral_cube(
                    self.white_ref.astype(np.float32))
            else:
                white_ref_cube = self.white_ref

            if len(self.dark_ref.shape) == 2:  # Raw image format
                dark_ref_cube = self.preprocessor.convert_to_hyperspectral_cube(
                    self.dark_ref.astype(np.float32))
            else:
                dark_ref_cube = self.dark_ref

            # Ensure shapes match
            if white_ref_cube.shape != hypercube.shape or dark_ref_cube.shape != hypercube.shape:
                print(
                    f"Warning: Reference shapes don't match hypercube shape. Skipping calibration.")
                print(
                    f"Hypercube: {hypercube.shape}, White: {white_ref_cube.shape}, Dark: {dark_ref_cube.shape}")
                return hypercube

            # Apply calibration: (object - dark) / (white - dark)
            denominator = white_ref_cube - dark_ref_cube
            # Avoid division by zero
            denominator = np.where(denominator == 0, 1e-6, denominator)

            calibrated = (hypercube - dark_ref_cube) / denominator
            # Clip to reasonable range
            calibrated = np.clip(calibrated, 0, 2.0)

            return calibrated
        except Exception as e:
            print(f"Error in reference calibration: {e}")
            return hypercube

    def _fast_normalize(self, data):
        """Fast normalization for real-time preview."""
        min_val = np.min(data)
        max_val = np.max(data)
        if max_val > min_val:
            return (data - min_val) / (max_val - min_val)
        return np.zeros_like(data)

    def _fast_normalize_percentile(self, data, p1=1, p99=99):
        """Fast percentile normalization for real-time preview."""
        flat_data = data.flatten()
        sorted_indices = np.argsort(flat_data)
        n = len(flat_data)

        p1_idx = int(n * p1 / 100)
        p99_idx = int(n * p99 / 100)

        p1_val = flat_data[sorted_indices[p1_idx]]
        p99_val = flat_data[sorted_indices[p99_idx]]

        data_clipped = np.clip(data, p1_val, p99_val)
        if p99_val > p1_val:
            return (data_clipped - p1_val) / (p99_val - p1_val)
        return data_clipped

    def _apply_colormap(self, normalized_data, colormap_name):
        """Apply colormap to normalized data - EXPANDED SUPPORT."""
        import matplotlib.cm as cm

        # Get colormap - MANY MORE OPTIONS SUPPORTED
        if colormap_name == "plasma":
            cmap = cm.plasma
        elif colormap_name == "magma":
            cmap = cm.magma
        elif colormap_name == "Reds":
            cmap = cm.Reds
        # Medical/Scientific colormaps
        elif colormap_name == "viridis":
            cmap = cm.viridis
        elif colormap_name == "inferno":
            cmap = cm.inferno
        elif colormap_name == "hot":
            cmap = cm.hot
        elif colormap_name == "copper":
            cmap = cm.copper
        # Color-specific maps
        elif colormap_name == "Blues":
            cmap = cm.Blues
        elif colormap_name == "Greens":
            cmap = cm.Greens
        elif colormap_name == "Purples":
            cmap = cm.Purples
        elif colormap_name == "OrRd":
            cmap = cm.OrRd
        elif colormap_name == "YlOrRd":
            cmap = cm.YlOrRd
        elif colormap_name == "YlGnBu":
            cmap = cm.YlGnBu
        # Classic maps
        elif colormap_name == "jet":
            cmap = cm.jet
        elif colormap_name == "rainbow":
            cmap = cm.rainbow
        elif colormap_name == "cool":
            cmap = cm.cool
        elif colormap_name == "gray":
            cmap = cm.gray
        elif colormap_name == "bone":
            cmap = cm.bone
        elif colormap_name == "spring":
            cmap = cm.spring
        elif colormap_name == "summer":
            cmap = cm.summer
        elif colormap_name == "autumn":
            cmap = cm.autumn
        elif colormap_name == "winter":
            cmap = cm.winter
        else:
            cmap = cm.magma  # Default fallback

        # Apply colormap
        colored_image = cmap(normalized_data)

        # Convert to RGB (remove alpha channel if present)
        if colored_image.shape[-1] == 4:
            colored_image = colored_image[:, :, :3]

        return colored_image

    def _generate_hemoglobin_preview(self, hypercube):
        """Generate real-time hemoglobin map preview using SAME formula as post-capture."""
        try:
            if hypercube.shape[0] < 15:
                return self._generate_rgb_preview(hypercube)

            # Extract required bands for hemoglobin calculation (SAME as post-capture)
            band6 = hypercube[6, :, :].astype(np.float32)   # Band 6
            band8 = hypercube[8, :, :].astype(np.float32)   # Band 8
            band11 = hypercube[11, :, :].astype(np.float32)  # Band 11
            band12 = hypercube[12, :, :].astype(np.float32)  # Band 12
            band13 = hypercube[13, :, :].astype(np.float32)  # Band 13

            # Calculate hemoglobin map using SUM formula (SAME as post-capture)
            hemo_H1 = band12 - 0.5 * band8
            hemo_H2 = band11 - 0.5 * band6
            hemo_H3 = band13 - 0.5 * band8
            hemoglobin_map = hemo_H1 + hemo_H2 + hemo_H3

            # Fast normalization
            hemoglobin_normalized = self._fast_normalize(hemoglobin_map)

            # Apply plasma colormap
            preview_image = self._apply_colormap(
                hemoglobin_normalized, "plasma")

            return (preview_image * 255).astype(np.uint8)

        except Exception as e:
            print(f"Error in hemoglobin preview generation: {e}")
            return self._generate_rgb_preview(hypercube)

    def _generate_melanin_preview(self, hypercube):
        """Generate real-time melanin map preview using SAME formula as post-capture."""
        try:
            if hypercube.shape[0] < 15:
                return self._generate_rgb_preview(hypercube)

            # Extract required bands for melanin calculation (SAME as post-capture)
            band0 = hypercube[0, :, :].astype(np.float32)   # Band 0
            band6 = hypercube[6, :, :].astype(np.float32)   # Band 6
            band7 = hypercube[7, :, :].astype(np.float32)   # Band 7

            # Calculate melanin map using SUM formula (SAME as post-capture)
            melanin_A = band7 - 3.5 * band0
            melanin_B = band6 - 3.5 * band0
            melanin_map = melanin_A + melanin_B

            # Fast normalization
            melanin_normalized = self._fast_normalize(melanin_map)

            # Apply magma colormap
            preview_image = self._apply_colormap(melanin_normalized, "magma")

            return (preview_image * 255).astype(np.uint8)

        except Exception as e:
            print(f"Error in melanin preview generation: {e}")
            return self._generate_rgb_preview(hypercube)

    def _generate_erythema_preview(self, hypercube):
        """Generate real-time live perfusion map preview."""
        try:
            print("Generating live perfusion map preview...")

            # Extract bands for perfusion calculation (red=13, green=9)
            red_band = hypercube[13, :, :].astype(np.float32)
            green_band = hypercube[9, :, :].astype(np.float32)

            # Calculate perfusion map using normalized difference
            erythema_map = (red_band - green_band) / \
                (red_band + green_band + 1e-6)

            # Normalize for display
            erythema_normalized = self._fast_normalize_percentile(erythema_map)

            # Apply colormap
            preview_image = self._apply_colormap(erythema_normalized, "Reds")

            return (preview_image * 255).astype(np.uint8)

        except Exception as e:
            print(f"Error in live perfusion map preview generation: {e}")
            return self._generate_rgb_preview(hypercube)

    def _generate_rgb_preview(self, hypercube):
        """Generate RGB preview (existing functionality)."""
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

    def on_closing(self):
        self.update_status("Closing application...")
        self.stop_preview()
        if self.camera_connected:
            self.camera.close_device()
            self.camera_connected = False
        # Wait for queue to process final messages if desired, but not strictly necessary with daemon threads
        # try: self.queue.join(timeout=0.5)
        # except: pass
        if self.root.winfo_exists():
            self.root.destroy()

# if __name__ == '__main__':
#     root = tk.Tk()
#     app = DoctorInterface(root)
#     root.mainloop()


class EnhancedDoctorInterface(DoctorInterface):
    """
    Enhanced doctor interface, now simplified to align with the base DoctorInterface
    which focuses on RGB visualization and basic hypercube operations.
    All ROI and advanced chromophore mapping specific to the previous
    enhanced version have been removed.
    """

    def __init__(self, root, xml_path=None):
        """
        Initialize the enhanced doctor interface.

        Args:
            root (tk.Tk): Root window.
            xml_path (str, optional): Path to camera XML configuration file.
        """
        # Call the parent constructor which now contains all the simplified logic
        super().__init__(root, xml_path)

        # Update status to indicate which interface was launched.
        self.update_status(
            "Enhanced interface (simplified version) initialized. Ready.")

    # All methods that previously overrode DoctorInterface for ROI, robust mappers,
    # or other specific "enhanced" features that have been removed from the scope
    # are no longer needed here. The simplified DoctorInterface provides the core functionality.
    # If there were any *other* enhancements unrelated to ROI/chromophore mapping
    # that should be preserved, they would be implemented here.
    # Based on the current refactoring, this class becomes a very thin layer.
