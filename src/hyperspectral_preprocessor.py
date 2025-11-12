"""
Hyperspectral Preprocessor for Ximea MQ022HG-IM-SM4x4-VIS camera.

This module provides classes for preprocessing hyperspectral images from the
Ximea MQ022HG-IM-SM4x4-VIS camera, including:
- Camera configuration loading from XML
- Spatial rearrangement
- Offset correction
- White/dark reference correction
- Conversion to hyperspectral cube
- Spectral correction
"""

import numpy as np
import xml.etree.ElementTree as ET
import os
import cv2


class CameraConfig:
    """Class for handling Ximea camera configuration."""

    def __init__(self, xml_path=None):
        """
        Initialize camera configuration.

        Args:
            xml_path (str, optional): Path to camera XML configuration file.
        """
        self.width = 2048
        self.height = 1088
        self.pattern_width = 4
        self.pattern_height = 4
        self.filter_area = {'offset_x': 0,
                            'offset_y': 32, 'width': 2048, 'height': 1024}
        self.spectral_range = {'start_nm': 470.0, 'end_nm': 620.0}
        self.spectral_correction_matrix = None
        self.band_map = {}
        self.wavelengths = {}

        if xml_path:
            self.load_from_xml(xml_path)
        else:
            # Use default values if no XML is provided
            self._create_default_band_map()
            self._create_default_wavelengths()

    def load_from_xml(self, xml_path):
        """
        Load camera configuration from XML file.

        Args:
            xml_path (str): Path to camera XML configuration file.
        """
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # Parse sensor info
            sensor_info = root.find('sensor_info')
            if sensor_info is not None:
                self.width = int(sensor_info.find('width').text)
                self.height = int(sensor_info.find('height').text)

            # Parse filter info
            filter_info = root.find('filter_info')
            if filter_info is not None:
                # Parse filter area
                filter_area = filter_info.find('filter_area')
                if filter_area is not None:
                    self.filter_area = {
                        'offset_x': int(filter_area.find('offset_x').text),
                        'offset_y': int(filter_area.find('offset_y').text),
                        'width': int(filter_area.find('width').text),
                        'height': int(filter_area.find('height').text)
                    }

                # Parse pattern dimensions
                self.pattern_width = int(
                    filter_info.find('pattern_width').text)
                self.pattern_height = int(
                    filter_info.find('pattern_height').text)

                # Parse spectral range
                self.spectral_range = {
                    'start_nm': float(filter_info.find('spectral_range_start_nm').text),
                    'end_nm': float(filter_info.find('spectral_range_end_nm').text)
                }

                # Parse virtual bands for wavelength information
                self._parse_wavelengths(filter_info)

                # Create band map
                self._create_band_map()

                # Parse spectral correction info
                self._parse_spectral_correction(filter_info)

            print(f"Successfully loaded configuration from {xml_path}")
        except Exception as e:
            print(f"Error loading configuration from {xml_path}: {e}")
            # Use default values if XML parsing fails
            self._create_default_band_map()
            self._create_default_wavelengths()

    def _parse_wavelengths(self, filter_info):
        """
        Parse wavelength information from filter info.

        Args:
            filter_info (Element): Filter info XML element.
        """
        try:
            spectral_correction_info = filter_info.find(
                'spectral_correction_info')
            if spectral_correction_info is None:
                raise ValueError("No spectral correction info found")

            virtual_bands = spectral_correction_info.find('virtual_bands')
            if virtual_bands is None:
                raise ValueError("No virtual bands found")

            bands = virtual_bands.findall('band')

            # Create wavelength dictionary
            for i, band in enumerate(bands):
                wavelength = float(band.find('wavelength_nm').text)
                self.wavelengths[i] = wavelength
        except Exception as e:
            print(f"Error parsing wavelengths: {e}")
            # Use default wavelengths if parsing fails
            self._create_default_wavelengths()

    def _create_band_map(self):
        """Create band map based on pattern dimensions."""
        band_idx = 0
        for y in range(self.pattern_height):
            for x in range(self.pattern_width):
                self.band_map[band_idx] = (y, x)
                band_idx += 1

    def _create_default_band_map(self):
        """Create default band map for 4x4 pattern."""
        self.band_map = {
            0: (0, 0),  1: (0, 1),  2: (0, 2),  3: (0, 3),
            4: (1, 0),  5: (1, 1),  6: (1, 2),  7: (1, 3),
            8: (2, 0),  9: (2, 1), 10: (2, 2), 11: (2, 3),
            12: (3, 0), 13: (3, 1), 14: (3, 2), 15: (3, 3)
        }

    def _create_default_wavelengths(self):
        """Create default wavelengths for 4x4 pattern."""
        self.wavelengths = {
            0: 476.9, 1: 486.7, 2: 468.4, 3: 464.5,
            4: 590.6, 5: 601.8, 6: 577.8, 7: 565.9,
            8: 633.6, 9: 641.2, 10: 626.1, 11: 614.4,
            12: 529.9, 13: 541.1, 14: 514.9, 15: 501.7
        }

    def _parse_spectral_correction(self, filter_info):
        """
        Parse spectral correction information from filter info.

        Args:
            filter_info (Element): Filter info XML element.
        """
        try:
            spectral_correction_info = filter_info.find(
                'spectral_correction_info')
            if spectral_correction_info is None:
                return

            # Check if custom spectral correction is used
            use_custom = spectral_correction_info.find(
                'use_custom_spectral_correction')
            if use_custom is not None and use_custom.text.lower() == 'true':
                # Parse virtual bands and their correction matrices
                virtual_bands = spectral_correction_info.find('virtual_bands')
                if virtual_bands is not None:
                    bands = virtual_bands.findall('band')
                    num_bands = len(bands)

                    # Assuming all bands have the same number of elements
                    first_band = bands[0]
                    first_correction = first_band.find(
                        'custom_spectral_correction')
                    if first_correction is not None:
                        num_elements = int(first_correction.get('nr_elements'))

                        # Initialize the correction matrix
                        self.spectral_correction_matrix = np.zeros(
                            (num_bands, num_elements))

                        # Fill the matrix with data from each band
                        for i, band in enumerate(bands):
                            correction = band.find(
                                'custom_spectral_correction')
                            if correction is not None:
                                data_str = correction.find('data').text
                                data_values = [float(val.strip())
                                               for val in data_str.split(',')]
                                self.spectral_correction_matrix[i,
                                                                :] = data_values
        except Exception as e:
            print(f"Error parsing spectral correction: {e}")
            self.spectral_correction_matrix = None


class HyperspectralPreprocessor:
    """Class for preprocessing hyperspectral images."""

    def __init__(self, config=None):
        """
        Initialize the preprocessor.

        Args:
            config (CameraConfig, optional): Camera configuration.
        """
        self.config = config
        self.dark_reference = None
        self.white_reference = None
        self.spectral_correction_matrix = None

        if config:
            self.spectral_correction_matrix = config.spectral_correction_matrix

    def set_dark_reference(self, dark_reference):
        """
        Set the dark reference image.

        Args:
            dark_reference (numpy.ndarray): Dark reference image.
        """
        self.dark_reference = dark_reference

    def set_white_reference(self, white_reference):
        """
        Set the white reference image.

        Args:
            white_reference (numpy.ndarray): White reference image.
        """
        self.white_reference = white_reference

    def load_references_for_settings(self, exposure, gain, reference_dir=None):
        """
        Load white and dark reference images for specific exposure and gain settings.

        Args:
            exposure (float): Exposure time in microseconds.
            gain (float): Gain value.
            reference_dir (str, optional): Directory containing reference images.
                If None, uses the default 'references' directory.

        Returns:
            bool: True if references were loaded successfully, False otherwise.
        """
        if reference_dir is None:
            reference_dir = os.path.join(os.path.dirname(
                os.path.abspath(__file__)), "..", "references")

        # Ensure directory exists
        os.makedirs(reference_dir, exist_ok=True)

        # Construct filenames
        white_filename = f"white_exp{int(exposure)}_gain{int(gain*10)}.tiff"
        dark_filename = f"dark_exp{int(exposure)}_gain{int(gain*10)}.tiff"

        white_path = os.path.join(reference_dir, white_filename)
        dark_path = os.path.join(reference_dir, dark_filename)

        # Check if files exist
        if os.path.exists(white_path) and os.path.exists(dark_path):
            try:
                import tifffile as tiff
                self.white_reference = tiff.imread(white_path)
                self.dark_reference = tiff.imread(dark_path)
                print(
                    f"Loaded reference images for exposure={exposure}, gain={gain}")
                return True
            except Exception as e:
                print(f"Error loading reference images: {e}")
                return False
        else:
            print(
                f"Reference images not found for exposure={exposure}, gain={gain}")
            return False

    def save_references_for_settings(self, white_ref, dark_ref, exposure, gain, reference_dir=None):
        """
        Save white and dark reference images for specific exposure and gain settings.

        Args:
            white_ref (numpy.ndarray): White reference image.
            dark_ref (numpy.ndarray): Dark reference image.
            exposure (float): Exposure time in microseconds.
            gain (float): Gain value.
            reference_dir (str, optional): Directory to save reference images.
                If None, uses the default 'references' directory.

        Returns:
            tuple: (white_path, dark_path) Paths to the saved reference images.
        """
        if reference_dir is None:
            reference_dir = os.path.join(os.path.dirname(
                os.path.abspath(__file__)), "..", "references")

        # Ensure directory exists
        os.makedirs(reference_dir, exist_ok=True)

        # Construct filenames
        white_filename = f"white_exp{int(exposure)}_gain{int(gain*10)}.tiff"
        dark_filename = f"dark_exp{int(exposure)}_gain{int(gain*10)}.tiff"

        white_path = os.path.join(reference_dir, white_filename)
        dark_path = os.path.join(reference_dir, dark_filename)

        try:
            import tifffile as tiff
            tiff.imwrite(white_path, white_ref)
            tiff.imwrite(dark_path, dark_ref)

            # Update internal references
            self.white_reference = white_ref
            self.dark_reference = dark_ref

            print(
                f"Saved reference images for exposure={exposure}, gain={gain}")
            return (white_path, dark_path)
        except Exception as e:
            print(f"Error saving reference images: {e}")
            return (None, None)

    def apply_offset_correction(self, raw_image):
        """
        Apply offset correction (dark frame subtraction).

        Args:
            raw_image (numpy.ndarray): Raw image from camera.

        Returns:
            numpy.ndarray: Offset-corrected image.
        """
        if self.dark_reference is None:
            print("Warning: Dark reference not set, skipping offset correction")
            return raw_image

        # Ensure the images have the same shape
        if raw_image.shape != self.dark_reference.shape:
            raise ValueError(
                f"Shape mismatch: raw_image {raw_image.shape} vs dark_reference {self.dark_reference.shape}")

        # Apply dark frame subtraction
        corrected_image = raw_image.astype(
            np.float32) - self.dark_reference.astype(np.float32)

        # Clip negative values to zero
        corrected_image = np.clip(corrected_image, 0, None)

        return corrected_image

    def apply_white_dark_correction(self, obj, white=None, dark=None):
        """
        Apply white/dark correction to normalize the image.

        Args:
            obj (numpy.ndarray): Object image.
            white (numpy.ndarray, optional): White reference image. If None, uses self.white_reference.
            dark (numpy.ndarray, optional): Dark reference image. If None, uses self.dark_reference.

        Returns:
            numpy.ndarray: Corrected image.
        """
        if white is None:
            white = self.white_reference
        if dark is None:
            dark = self.dark_reference

        if white is None or dark is None:
            print("Warning: White or dark reference not set, skipping correction")
            return obj

        obj = obj.astype(np.float32)
        white = white.astype(np.float32)
        dark = dark.astype(np.float32)

        # Apply correction formula
        denominator = white - dark
        # Avoid division by zero
        denominator[denominator < 1e-6] = 1e-6

        corrected = (obj - dark) / denominator

        # Clip values to valid range [0, 1]
        corrected = np.clip(corrected, 0, 1)

        return corrected

    def create_circular_mask(self, h, w, radius=None, center=None):
        """
        Create a circular mask for the image.

        Args:
            h (int): Height of the image.
            w (int): Width of the image.
            radius (int, optional): Radius of the circular mask. If None, uses 80% of the smaller dimension.
            center (tuple, optional): Center of the circular mask. If None, uses the center of the image.

        Returns:
            numpy.ndarray: Circular mask.
        """
        if center is None:
            center = (w // 2, h // 2)
        if radius is None:
            radius = min(center[0], center[1], w - center[0], h - center[1])

        Y, X = np.ogrid[:h, :w]
        dist = np.sqrt((X - center[0])**2 + (Y - center[1])**2)

        return (dist <= radius).astype(np.float32)

    def convert_to_hyperspectral_cube(self, corrected_image):
        """
        Convert corrected image to hyperspectral cube.

        Args:
            corrected_image (numpy.ndarray): Corrected image.

        Returns:
            numpy.ndarray: Hyperspectral cube with dimensions (bands, height, width).
        """
        if self.config is None:
            raise ValueError("Camera configuration not set")

        # Get filter area
        ox = self.config.filter_area['offset_x']
        oy = self.config.filter_area['offset_y']
        w = self.config.filter_area['width']
        h = self.config.filter_area['height']

        # Extract active area
        active_area = corrected_image[oy:oy+h, ox:ox+w]

        # Get pattern dimensions
        pattern_width = self.config.pattern_width
        pattern_height = self.config.pattern_height

        # Get band map and wavelengths
        band_map = self.config.band_map
        wavelengths = self.config.wavelengths

        # Sort bands by wavelength
        sorted_band_ids = sorted(wavelengths, key=lambda k: wavelengths[k])

        # Extract bands and create cube
        bands = []
        for band_id in sorted_band_ids:
            i, j = band_map[band_id]
            band = active_area[i::pattern_height, j::pattern_width]
            bands.append(band)

        # Stack bands to create cube
        cube = np.stack(bands, axis=0)

        return cube

    def apply_spectral_correction(self, cube):
        """
        Apply spectral correction using the correction matrix from the camera configuration.

        Args:
            cube (numpy.ndarray): Hyperspectral cube with dimensions (bands, height, width).

        Returns:
            numpy.ndarray: Spectrally corrected hyperspectral cube.
        """
        if self.spectral_correction_matrix is None:
            print(
                "Warning: Spectral correction matrix not set, skipping spectral correction")
            return cube

        # Get dimensions
        num_bands, height, width = cube.shape

        # Reshape cube for matrix multiplication
        reshaped_cube = cube.reshape(num_bands, -1)  # (bands, height*width)

        # Apply spectral correction
        # This is a simplified version; the actual correction might be more complex
        corrected_data = np.dot(self.spectral_correction_matrix, reshaped_cube)

        # Reshape back to cube
        corrected_cube = corrected_data.reshape(-1, height, width)

        # Clip values to valid range [0, 1]
        corrected_cube = np.clip(corrected_cube, 0, 1)

        return corrected_cube

    def preprocess_image(self, raw_image, apply_mask=True, apply_spectral_correction=True):
        """
        Apply full preprocessing pipeline to a raw image.

        Args:
            raw_image (numpy.ndarray): Raw image from camera.
            apply_mask (bool, optional): Whether to apply circular mask. Default is True.
            apply_spectral_correction (bool, optional): Whether to apply spectral correction. Default is True.

        Returns:
            tuple: (corrected_image, hypercube) where corrected_image is the white/dark corrected image
                and hypercube is the hyperspectral cube.
        """
        # Check if references are set
        if self.white_reference is None or self.dark_reference is None:
            raise ValueError(
                "White and dark references must be set before preprocessing")

        # Apply white/dark correction
        corrected_image = self.apply_white_dark_correction(raw_image)

        # Apply circular mask if requested
        if apply_mask:
            h, w = corrected_image.shape
            mask = self.create_circular_mask(h, w)
            corrected_image = corrected_image * mask

        # Convert to hyperspectral cube
        hypercube = self.convert_to_hyperspectral_cube(corrected_image)

        # Apply spectral correction if requested
        if apply_spectral_correction and self.spectral_correction_matrix is not None:
            hypercube = self.apply_spectral_correction(hypercube)

        return corrected_image, hypercube

    def visualize_band(self, hypercube, band_index=0):
        """
        Extract a single band from the hyperspectral cube for visualization.

        Args:
            hypercube (numpy.ndarray): Hyperspectral cube with dimensions (bands, height, width).
            band_index (int, optional): Index of the band to extract. Default is 0.

        Returns:
            numpy.ndarray: Extracted band as a 2D image.
        """
        if band_index < 0 or band_index >= hypercube.shape[0]:
            raise ValueError(
                f"Band index {band_index} out of range [0, {hypercube.shape[0]-1}]")

        # Extract band
        band = hypercube[band_index]

        # Normalize for display
        band_norm = cv2.normalize(band, None, 0, 1, cv2.NORM_MINMAX)

        return band_norm

    def create_rgb_visualization(self, hypercube, r_idx=10, g_idx=5, b_idx=0):
        """
        Create RGB visualization from three bands in the hyperspectral cube.

        Args:
            hypercube (numpy.ndarray): Hyperspectral cube with dimensions (bands, height, width).
            r_idx (int, optional): Index of the band to use for red channel. Default is 10.
            g_idx (int, optional): Index of the band to use for green channel. Default is 5.
            b_idx (int, optional): Index of the band to use for blue channel. Default is 0.

        Returns:
            numpy.ndarray: RGB image with dimensions (height, width, 3).
        """
        # Check if indices are valid
        num_bands = hypercube.shape[0]
        if r_idx >= num_bands or g_idx >= num_bands or b_idx >= num_bands:
            raise ValueError(f"Band indices must be less than {num_bands}")

        # Extract bands
        r = hypercube[r_idx]
        g = hypercube[g_idx]
        b = hypercube[b_idx]

        # Normalize each band
        r_norm = cv2.normalize(r, None, 0, 1, cv2.NORM_MINMAX)
        g_norm = cv2.normalize(g, None, 0, 1, cv2.NORM_MINMAX)
        b_norm = cv2.normalize(b, None, 0, 1, cv2.NORM_MINMAX)

        # Stack bands to create RGB image
        rgb = np.stack([r_norm, g_norm, b_norm], axis=2)

        return rgb
