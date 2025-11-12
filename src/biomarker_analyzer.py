"""
Biomarker Analyzer for Hyperspectral Skin Analysis.

This module provides functionality for analyzing hyperspectral data to generate
melanin and hemoglobin maps for skin analysis. It includes methods for:
- Calculating melanin and hemoglobin maps from hyperspectral data
- Normalizing and enhancing the maps
- Generating visualizations with various colormaps
"""
import io
import os
import numpy as np
import matplotlib.pyplot as plt
import cv2
from PIL import Image
import matplotlib
matplotlib.use('Agg')  # Use Agg backend for non-interactive plotting

class BiomarkerAnalyzer:
    """Class for analyzing hyperspectral data to generate biomarker maps."""
    
    def __init__(self):
        """Initialize the biomarker analyzer."""
        self.melanin_map = None
        self.hemoglobin_map = None
        self.redness_map = None
        self.melanin_map_normalized = None
        self.hemoglobin_map_normalized = None
        self.redness_map_normalized = None
        self.rgb_image = None
        
        # Store enhanced versions for reuse
        self.enhanced_versions = {}
        
    def normalize(self, data):
        """
        Normalize data to range [0, 1].
        
        Args:
            data (numpy.ndarray): Input data to normalize.
            
        Returns:
            numpy.ndarray: Normalized data.
        """
        min_val = np.min(data)
        max_val = np.max(data)
        if max_val > min_val:
            return (data - min_val) / (max_val - min_val)
        return data
    
    def _fast_normalize(self, data):
        """Fast normalization for real-time preview (matches live preview)."""
        min_val = np.min(data)
        max_val = np.max(data)
        if max_val > min_val:
            return (data - min_val) / (max_val - min_val)
        return np.zeros_like(data)

    def _fast_normalize_percentile(self, data, p1=1, p99=99):
        """Fast percentile normalization for real-time preview (matches live preview)."""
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
    
    def normalize_percentile(self, data, p1=1, p99=99):
        """
        Normalize data to range [0, 1] using percentile clipping.
        
        Args:
            data (numpy.ndarray): Input data to normalize.
            p1 (float): Lower percentile for clipping (default: 1).
            p99 (float): Upper percentile for clipping (default: 99).
            
        Returns:
            numpy.ndarray: Normalized data.
        """
        data_float = data.astype(np.float64)
        p1_val, p99_val = np.percentile(data_float, [p1, p99])
        data_clipped = np.clip(data_float, p1_val, p99_val)
        if p99_val > p1_val:
            return (data_clipped - p1_val) / (p99_val - p1_val)
        return data_clipped
    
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
        dist = np.sqrt((X - center[0]) ** 2 + (Y - center[1]) ** 2)
        return (dist <= radius).astype(np.float32)
    
    def calculate_melanin_map(self, hypercube):
        """
        Calculate only melanin map from hyperspectral data.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            
        Returns:
            numpy.ndarray: Normalized melanin map.
        """
        try:
            # Extract required bands
            if hypercube.shape[0] < 16:
                raise ValueError(f"Hypercube has insufficient bands: {hypercube.shape[0]}, need at least 16")
            
            band0 = hypercube[0, :, :].astype(np.float32)   # Band 0
            band6 = hypercube[6, :, :].astype(np.float32)   # Band 6
            band7 = hypercube[7, :, :].astype(np.float32)   # Band 7
            
            # Calculate melanin map using SUM formula
            melanin_A = band7 - 3.5 * band0
            melanin_B = band6 - 3.5 * band0
            self.melanin_map = melanin_A + melanin_B
            
            # Apply enhanced processing pipeline for post-capture
            melanin_normalized_simple = self._fast_normalize(self.melanin_map)
            self.melanin_map_normalized = self.process_for_visualization(melanin_normalized_simple)
            
            # Create RGB image for reference (always update with new hypercube)
            band14 = hypercube[14, :, :] # Band 15 (R)
            band8 = hypercube[8, :, :]   # Band 9 (G)
            band1 = hypercube[1, :, :]   # Band 2 (B)
            self.rgb_image = np.stack([
                self._fast_normalize(band14),  # R
                self._fast_normalize(band8),   # G
                self._fast_normalize(band1)    # B
            ], axis=-1)
            
            # Clear any cached enhanced versions
            self.enhanced_versions = {}
            
            return self.melanin_map_normalized
            
        except Exception as e:
            print(f"Error calculating melanin map: {e}")
            return None
    
    def calculate_hemoglobin_map(self, hypercube):
        """
        Calculate only hemoglobin map from hyperspectral data.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            
        Returns:
            numpy.ndarray: Normalized hemoglobin map.
        """
        try:
            # Extract required bands
            if hypercube.shape[0] < 16:
                raise ValueError(f"Hypercube has insufficient bands: {hypercube.shape[0]}, need at least 16")
            
            band6 = hypercube[6, :, :].astype(np.float32)   # Band 6
            band8 = hypercube[8, :, :].astype(np.float32)   # Band 8
            band11 = hypercube[11, :, :].astype(np.float32) # Band 11
            band12 = hypercube[12, :, :].astype(np.float32) # Band 12
            band13 = hypercube[13, :, :].astype(np.float32) # Band 13
            
            # Calculate hemoglobin map using SUM formula
            hemo_H1 = band12 - 0.5 * band8
            hemo_H2 = band11 - 0.5 * band6
            hemo_H3 = band13 - 0.5 * band8
            self.hemoglobin_map = hemo_H1 + hemo_H2 + hemo_H3
            
            # Apply enhanced processing pipeline for post-capture (same as melanin)
            hemoglobin_normalized_simple = self._fast_normalize(self.hemoglobin_map)
            self.hemoglobin_map_normalized = self.process_for_visualization(hemoglobin_normalized_simple)
            
            # Create RGB image for reference (always update with new hypercube)
            band14 = hypercube[14, :, :] # Band 15 (R)
            band8 = hypercube[8, :, :]   # Band 9 (G)
            band1 = hypercube[1, :, :]   # Band 2 (B)
            self.rgb_image = np.stack([
                self._fast_normalize(band14),  # R
                self._fast_normalize(band8),   # G
                self._fast_normalize(band1)    # B
            ], axis=-1)
            
            # Clear any cached enhanced versions
            self.enhanced_versions = {}
            
            return self.hemoglobin_map_normalized
            
        except Exception as e:
            print(f"Error calculating hemoglobin map: {e}")
            return None
    
    def calculate_redness_map(self, hypercube, red_band_idx=13, green_band_idx=9):
        """
        Calculate only redness map from hyperspectral data.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            red_band_idx (int): Band index for red channel in redness calculation (default: 13).
            green_band_idx (int): Band index for green channel in redness calculation (default: 9).
            
        Returns:
            numpy.ndarray: Normalized redness map.
        """
        try:
            # Extract required bands
            if hypercube.shape[0] < 16:
                raise ValueError(f"Hypercube has insufficient bands: {hypercube.shape[0]}, need at least 16")
            
            # Ensure we have the requested bands for redness calculation
            if red_band_idx >= hypercube.shape[0] or green_band_idx >= hypercube.shape[0]:
                print(f"Warning: Requested bands ({red_band_idx}, {green_band_idx}) exceed available bands ({hypercube.shape[0]})")
                # Use default bands if requested ones are not available
                red_band_idx = min(red_band_idx, hypercube.shape[0] - 1)
                green_band_idx = min(green_band_idx, hypercube.shape[0] - 1)
            
            red_band = hypercube[red_band_idx, :, :].astype(np.float64)
            green_band = hypercube[green_band_idx, :, :].astype(np.float64)
            
            # Normalized difference index: (red - green) / (red + green)
            self.redness_map = (red_band - green_band) / (red_band + green_band + 1e-6)
            self.redness_map_normalized = self._fast_normalize_percentile(self.redness_map)
            
            # Create RGB image for reference (always update with new hypercube)
            band14 = hypercube[14, :, :] # Band 15 (R)
            band8 = hypercube[8, :, :]   # Band 9 (G)
            band1 = hypercube[1, :, :]   # Band 2 (B)
            self.rgb_image = np.stack([
                self._fast_normalize(band14),  # R
                self._fast_normalize(band8),   # G
                self._fast_normalize(band1)    # B
            ], axis=-1)
            
            # Clear any cached enhanced versions
            self.enhanced_versions = {}
            
            return self.redness_map_normalized
            
        except Exception as e:
            print(f"Error calculating redness map: {e}")
            return None
    
    def calculate_erythema_index(self, hypercube, red_band_idx=13, green_band_idx=9):
        """
        Calculate erythema index (live perfusion map) from hyperspectral data.
        This is an alias for calculate_redness_map for compatibility.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            red_band_idx (int): Band index for red channel in erythema calculation (default: 13).
            green_band_idx (int): Band index for green channel in erythema calculation (default: 9).
            
        Returns:
            numpy.ndarray: Normalized erythema index map.
        """
        try:
            print("Calculating erythema index (live perfusion map)...")
            result = self.calculate_redness_map(hypercube, red_band_idx, green_band_idx)
            
            # Ensure we return the normalized version for consistency with other biomarker maps
            if result is not None and hasattr(self, 'redness_map_normalized'):
                return self.redness_map_normalized
            else:
                return result
            
        except Exception as e:
            print(f"Error calculating erythema index: {e}")
            return None
    
    def calculate_biomarker_maps(self, hypercube, red_band_idx=13, green_band_idx=9):
        """
        Calculate melanin, hemoglobin, and redness maps from hyperspectral data.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            red_band_idx (int): Band index for red channel in redness calculation (default: 13).
            green_band_idx (int): Band index for green channel in redness calculation (default: 9).
            
        Returns:
            tuple: (melanin_map_normalized, hemoglobin_map_normalized, redness_map_normalized)
        """
        try:
            # Extract required bands
            # Note: Check if we have enough bands
            if hypercube.shape[0] < 16:
                raise ValueError(f"Hypercube has insufficient bands: {hypercube.shape[0]}, need at least 16")
            
            band0 = hypercube[0, :, :]   # Band 0
            band6 = hypercube[6, :, :]   # Band 6
            band7 = hypercube[7, :, :]   # Band 7
            band8 = hypercube[8, :, :]   # Band 8
            band11 = hypercube[11, :, :] # Band 11
            band12 = hypercube[12, :, :] # Band 12
            band13 = hypercube[13, :, :] # Band 13
            band14 = hypercube[14, :, :] # Band 15 (R)
            band1 = hypercube[1, :, :]   # Band 2 (B)
            
            # Calculate melanin and hemoglobin maps using SUM formulas
            melanin_A = band7 - 3.5 * band0
            melanin_B = band6 - 3.5 * band0
            self.melanin_map = melanin_A + melanin_B
            
            hemo_H1 = band12 - 0.5 * band8
            hemo_H2 = band11 - 0.5 * band6
            hemo_H3 = band13 - 0.5 * band8
            self.hemoglobin_map = hemo_H1 + hemo_H2 + hemo_H3
            
            # Calculate redness map using normalized difference index
            # Ensure we have the requested bands for redness calculation
            if red_band_idx >= hypercube.shape[0] or green_band_idx >= hypercube.shape[0]:
                print(f"Warning: Requested bands ({red_band_idx}, {green_band_idx}) exceed available bands ({hypercube.shape[0]})")
                # Use default bands if requested ones are not available
                red_band_idx = min(red_band_idx, hypercube.shape[0] - 1)
                green_band_idx = min(green_band_idx, hypercube.shape[0] - 1)
            
            red_band = hypercube[red_band_idx, :, :].astype(np.float64)
            green_band = hypercube[green_band_idx, :, :].astype(np.float64)
            
            # Normalized difference index: (red - green) / (red + green)
            self.redness_map = (red_band - green_band) / (red_band + green_band + 1e-6)
            
            # Normalize maps - use simple normalization for hemoglobin (same as live preview)
            melanin_simple = self._fast_normalize(self.melanin_map)
            self.melanin_map_normalized = self.process_for_visualization(melanin_simple)
            
            # Use simple normalization for hemoglobin (same as live preview)
            self.hemoglobin_map_normalized = self._fast_normalize(self.hemoglobin_map)
            
            # Keep simple processing for redness
            self.redness_map_normalized = self._fast_normalize_percentile(self.redness_map)
            
            # Create RGB image for reference
            self.rgb_image = np.stack([
                self._fast_normalize(band14),  # R (Band 15)
                self._fast_normalize(band8),   # G (Band 9)
                self._fast_normalize(band1)    # B (Band 2)
            ], axis=-1)
            
            # Clear any cached enhanced versions
            self.enhanced_versions = {}
            
            return self.melanin_map_normalized, self.hemoglobin_map_normalized, self.redness_map_normalized
            
        except Exception as e:
            print(f"Error calculating biomarker maps: {e}")
            return None, None, None
    
    def save_grayscale_image(self, data, output_path):
        """
        Save normalized data as grayscale image.
        
        Args:
            data (numpy.ndarray): Normalized data to save.
            output_path (str): Path to save the image.
            
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            data_uint8 = (data * 255).astype(np.uint8)
            cv2.imwrite(output_path, data_uint8)
            print(f"Saved grayscale image: {output_path}")
            return True
        except Exception as e:
            print(f"Error saving image: {e}")
            return False
    
    def process_for_visualization(self, data):
        """
        Process data for visualization using simple normalization (NO CLAHE).
        
        Args:
            data (numpy.ndarray): Normalized data in range [0, 1].
            
        Returns:
            numpy.ndarray: Processed data ready for colormap application.
        """
        try:
            # Simple normalization without CLAHE enhancement
            # This preserves the raw hypercube characteristics as requested
            if data.dtype != np.float32 and data.dtype != np.float64:
                data = data.astype(np.float32)
            
            # Ensure data is in [0, 1] range
            min_val = np.min(data)
            max_val = np.max(data)
            if max_val > min_val:
                normalized = (data - min_val) / (max_val - min_val)
            else:
                normalized = data
            
            return normalized
            
        except Exception as e:
            print(f"Error processing for visualization: {e}")
            return data  # Return original data if processing fails
    
    def enhance_map(self, data):
        """
        Enhance map with CLAHE and Gaussian blur.
        
        Args:
            data (numpy.ndarray): Input data (normalized).
            
        Returns:
            tuple: (clahe_image, gaussian_filtered, inverted_image)
        """
        try:
            data_uint8 = (data * 255).astype(np.uint8)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            clahe_image = clahe.apply(data_uint8)
            gaussian_filtered = cv2.GaussianBlur(clahe_image, (3, 3), sigmaX=2)
            inverted_image = 255 - gaussian_filtered
            return clahe_image, gaussian_filtered, inverted_image
        except Exception as e:
            print(f"Error enhancing map: {e}")
            return None, None, None
    
    def create_visualization_figure(self, map_data, title, colormap_names, rgb_image=None):
        """
        Create visualization figure with multiple colormaps.
        
        Args:
            map_data (numpy.ndarray): Normalized map data.
            title (str): Title for the figure.
            colormap_names (list): List of colormap names to apply.
            rgb_image (numpy.ndarray, optional): RGB reference image.
            
        Returns:
            matplotlib.figure.Figure: Figure object.
        """
        try:
            # Create enhanced versions
            clahe_image, gaussian_filtered, inverted_image = self.enhance_map(map_data)
            
            # Create mask
            h, w = map_data.shape
            mask = self.create_circular_mask(h, w)
            mask_uint8 = (mask * 255).astype(np.uint8)
            
            # Prepare figure
            num_maps = 4 + len(colormap_names)
            cols = 3
            rows = int(np.ceil(num_maps / cols))
            fig, axes = plt.subplots(rows, cols, figsize=(18, rows * 5))
            axes = axes.ravel()
            
            # Add enhanced versions
            axes[0].imshow(clahe_image, cmap='gray')
            axes[0].set_title("1. CLAHE")
            axes[0].axis('off')
            
            axes[1].imshow(gaussian_filtered, cmap='gray')
            axes[1].set_title("2. CLAHE + Gaussian (Enhanced Grayscale)")
            axes[1].axis('off')
            
            axes[2].imshow(inverted_image, cmap='gray')
            axes[2].set_title("3. Inverted")
            axes[2].axis('off')
            
            # Add RGB reference image
            if rgb_image is not None:
                axes[3].imshow(rgb_image)
                axes[3].set_title("4. RGB Image")
                axes[3].axis('off')
            else:
                axes[3].imshow(clahe_image, cmap='gray')
                axes[3].set_title("4. RGB Image (Fallback)")
                axes[3].axis('off')
            
            # Process data for colormap application (following original pipeline)
            processed_data = self.process_for_visualization(map_data)
            
            # Add colormap versions
            index = 4
            for cmap_name in colormap_names:
                try:
                    cmap = plt.get_cmap(cmap_name)
                    colored_rgba = cmap(processed_data)
                    colored_rgb = (colored_rgba[:, :, :3] * 255).astype(np.uint8)
                    
                    # Apply mask
                    masked_img = np.zeros_like(colored_rgb)
                    for i in range(3):
                        masked_img[:, :, i] = cv2.bitwise_and(colored_rgb[:, :, i], mask_uint8)
                    
                    axes[index].imshow(masked_img)
                    axes[index].set_title(f"{index + 1}. Masked ({cmap_name})")
                    axes[index].axis('off')
                    
                    # Add colorbar
                    norm = plt.Normalize(vmin=1, vmax=0)
                    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
                    sm.set_array([])
                    cbar = plt.colorbar(sm, ax=axes[index], fraction=0.046, pad=0.04)
                    
                    # Set colorbar labels based on map type
                    if "melanin" in title.lower():
                        cbar.set_label('Melanin (%)', rotation=270, labelpad=15)
                    elif "hemoglobin" in title.lower():
                        cbar.set_label('Hemoglobin (%)', rotation=270, labelpad=15)
                    else:
                        cbar.set_label('Value (%)', rotation=270, labelpad=15)
                        
                    cbar.set_ticks([1, 0.5, 0])
                    cbar.set_ticklabels(['0%', '50%', '100%'])
                    
                    index += 1
                except Exception as e:
                    print(f"Error with colormap '{cmap_name}': {e}")
            
            # Turn off unused axes
            for i in range(index, len(axes)):
                axes[i].axis('off')
            
            plt.tight_layout(rect=[0, 0.03, 1, 0.95])
            plt.suptitle(title, fontsize=18)
            
            return fig
        except Exception as e:
            print(f"Error creating visualization figure: {e}")
            return None
    
    def save_visualization(self, fig, output_path):
        """
        Save visualization figure to file.
        
        Args:
            fig (matplotlib.figure.Figure): Figure to save.
            output_path (str): Path to save the figure.
            
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            fig.savefig(output_path, dpi=150, bbox_inches='tight')
            plt.close(fig)
            print(f"Saved visualization: {output_path}")
            return True
        except Exception as e:
            print(f"Error saving visualization: {e}")
            return False
    
    def get_single_colormap_image(self, map_data, colormap_name, apply_mask=True, map_type="melanin"):
        """
        Get single colormap image for display in GUI.
        
        Args:
            map_data (numpy.ndarray): Normalized map data.
            colormap_name (str): Name of the colormap to apply.
            apply_mask (bool): Whether to apply circular mask.
            map_type (str): Type of map ("melanin", "hemoglobin", or "redness").
            
        Returns:
            PIL.Image.Image: Colored image for display.
        """
        try:
            # Create mask
            h, w = map_data.shape
            mask = self.create_circular_mask(h, w)
            mask_uint8 = (mask * 255).astype(np.uint8)
            
            # For redness maps, use simple processing without CLAHE/Gaussian
            if map_type == "redness":
                # Simple colormap processing for redness
                cmap = plt.get_cmap(colormap_name)
                colored_rgba = cmap(map_data)  # Use data directly without complex processing
                colored_rgb = (colored_rgba[:, :, :3] * 255).astype(np.uint8)
                
                # Apply mask if requested
                if apply_mask:
                    masked_img = np.zeros_like(colored_rgb)
                    for i in range(3):
                        masked_img[:, :, i] = cv2.bitwise_and(colored_rgb[:, :, i], mask_uint8)
                    colored_rgb = masked_img
                
                # Convert to PIL Image
                return Image.fromarray(colored_rgb)
            
            # For melanin and hemoglobin, keep the original complex processing
            # Check if this is a special visualization mode
            if colormap_name == "Enhanced Grayscale":
                # Check if we have a cached version
                cache_key = f"enhanced_{id(map_data)}"
                if cache_key not in self.enhanced_versions:
                    # Create enhanced version (CLAHE + Gaussian)
                    data_uint8 = (map_data * 255).astype(np.uint8)
                    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                    clahe_image = clahe.apply(data_uint8)
                    gaussian_filtered = cv2.GaussianBlur(clahe_image, (3, 3), sigmaX=2)
                    self.enhanced_versions[cache_key] = gaussian_filtered
                
                # Get the enhanced image
                enhanced_image = self.enhanced_versions[cache_key]
                
                # Apply mask if requested
                if apply_mask:
                    masked_img = cv2.bitwise_and(enhanced_image, mask_uint8)
                    enhanced_image = masked_img
                
                # Convert to RGB for consistent handling
                rgb_image = cv2.cvtColor(enhanced_image, cv2.COLOR_GRAY2RGB)
                return Image.fromarray(rgb_image)
                
            elif colormap_name == "Inverted":
                # Check if we have a cached version
                cache_key = f"inverted_{id(map_data)}"
                if cache_key not in self.enhanced_versions:
                    # Create inverted version
                    data_uint8 = (map_data * 255).astype(np.uint8)
                    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                    clahe_image = clahe.apply(data_uint8)
                    gaussian_filtered = cv2.GaussianBlur(clahe_image, (3, 3), sigmaX=2)
                    inverted_image = 255 - gaussian_filtered
                    self.enhanced_versions[cache_key] = inverted_image
                
                # Get the inverted image
                inverted_image = self.enhanced_versions[cache_key]
                
                # Apply mask if requested
                if apply_mask:
                    masked_img = cv2.bitwise_and(inverted_image, mask_uint8)
                    inverted_image = masked_img
                
                # Convert to RGB for consistent handling
                rgb_image = cv2.cvtColor(inverted_image, cv2.COLOR_GRAY2RGB)
                return Image.fromarray(rgb_image)
            
            else:
                # Process data for colormap application (following original pipeline)
                # This is the key change to match the original code's visualization
                processed_data = self.process_for_visualization(map_data)
                
                # Standard colormap processing
                cmap = plt.get_cmap(colormap_name)
                colored_rgba = cmap(processed_data)
                colored_rgb = (colored_rgba[:, :, :3] * 255).astype(np.uint8)
                
                # Apply mask if requested
                if apply_mask:
                    masked_img = np.zeros_like(colored_rgb)
                    for i in range(3):
                        masked_img[:, :, i] = cv2.bitwise_and(colored_rgb[:, :, i], mask_uint8)
                    colored_rgb = masked_img
                
                # Convert to PIL Image
                return Image.fromarray(colored_rgb)
                
        except Exception as e:
            print(f"Error creating colormap image: {e}")
            return None

    # ========== CHROMOPHORE ANALYSIS METHODS ==========
    # Based on absorbance data analysis for post-capture processing
    
    def convert_to_absorbance(self, reflectance_data, beta=1.0):
        """
        Convert reflectance to absorbance using logarithmic transformation.
        
        Args:
            reflectance_data (numpy.ndarray): Reflectance hypercube
            beta (float): Scaling factor for absorbance calculation
            
        Returns:
            numpy.ndarray: Absorbance hypercube
        """
        epsilon = 1e-10
        reflectance_data = np.maximum(reflectance_data, epsilon)
        if np.max(reflectance_data) > 1:
            reflectance_data = reflectance_data / np.max(reflectance_data)
        return -beta * np.log(reflectance_data)
    
    def create_circular_mask(self, h, w, center=None, radius=None):
        """
        Create circular mask for analysis region.
        
        Args:
            h (int): Height of image
            w (int): Width of image
            center (tuple): Center coordinates (x, y)
            radius (int): Radius of circle
            
        Returns:
            numpy.ndarray: Boolean mask
        """
        if center is None:
            center = (int(w / 2), int(h / 2))
        if radius is None:
            radius = min(center[0], center[1], w - center[0], h - center[1])
        Y, X = np.ogrid[:h, :w]
        dist = np.sqrt((X - center[0])**2 + (Y - center[1])**2)
        return dist <= radius
    
    def weighted_subtraction(self, band1, band2, k):
        """
        Calculate chromophore concentration using absorbance band subtraction.
        
        Args:
            band1 (numpy.ndarray): First band data
            band2 (numpy.ndarray): Second band data
            k (float): Weighting coefficient
            
        Returns:
            numpy.ndarray: Chromophore map
        """
        return band1 - k * band2
    
    def calculate_optimal_scale(self, individual_maps, mask, percentile_range=99.5, 
                              force_symmetric=True, padding=0.1):
        """
        Calculate optimal VMIN/VMAX from actual chromophore data.
        
        Args:
            individual_maps (dict): Dictionary of chromophore maps
            mask (numpy.ndarray): Boolean mask for valid pixels
            percentile_range (float): Percentile range to use for scaling
            force_symmetric (bool): Force symmetric scale around zero
            padding (float): Padding factor for scale range
            
        Returns:
            tuple: (vmin, vmax) optimal scale values
        """
        print("\n" + "="*60)
        print("DATA-DRIVEN SCALE CALCULATION")
        print("="*60)
        
        # Collect all valid pixel values from all chromophore maps
        all_values = []
        for label, result in individual_maps.items():
            masked_vals = result[mask]
            all_values.extend(masked_vals)
            
            # Print statistics for each chromophore
            print(f"{label}:")
            print(f"  Range: [{np.min(masked_vals):.4f}, {np.max(masked_vals):.4f}]")
            print(f"  Mean ± Std: {np.mean(masked_vals):.4f} ± {np.std(masked_vals):.4f}")
        
        all_values = np.array(all_values)
        
        # Calculate percentile-based range to exclude outliers
        p_low = (100 - percentile_range) / 2
        p_high = 100 - p_low
        
        vmin_calc = np.percentile(all_values, p_low)
        vmax_calc = np.percentile(all_values, p_high)
        
        print(f"\nALL DATA STATISTICS:")
        print(f"  Complete range: [{np.min(all_values):.4f}, {np.max(all_values):.4f}]")
        print(f"  {percentile_range}% range: [{vmin_calc:.4f}, {vmax_calc:.4f}]")
        print(f"  Mean ± Std: {np.mean(all_values):.4f} ± {np.std(all_values):.4f}")
        
        # Apply symmetry if requested
        if force_symmetric:
            max_abs = max(abs(vmin_calc), abs(vmax_calc))
            vmin_calc = -max_abs
            vmax_calc = max_abs
            print(f"  Symmetric range: [{vmin_calc:.4f}, {vmax_calc:.4f}]")
        
        # Add padding
        range_size = vmax_calc - vmin_calc
        padding_amount = range_size * padding
        vmin_final = vmin_calc - padding_amount
        vmax_final = vmax_calc + padding_amount
        
        print(f"  Final range (with {padding*100}% padding): [{vmin_final:.4f}, {vmax_final:.4f}]")
        print("="*60)
        
        return vmin_final, vmax_final
    
    def calculate_composite_scale(self, composite_maps, mask, percentile_range=99.5, 
                                force_symmetric=True, padding=0.1):
        """
        Calculate optimal VMIN/VMAX specifically for composite maps.
        
        Args:
            composite_maps (dict): Dictionary of composite chromophore maps
            mask (numpy.ndarray): Boolean mask for valid pixels
            percentile_range (float): Percentile range to use for scaling
            force_symmetric (bool): Force symmetric scale around zero
            padding (float): Padding factor for scale range
            
        Returns:
            dict: Dictionary of (vmin, vmax) for each composite map
        """
        print("\n" + "="*60)
        print("COMPOSITE MAPS SCALE CALCULATION")
        print("="*60)
        
        composite_scales = {}
        
        for comp_name, comp_data in composite_maps.items():
            masked_vals = comp_data[mask]
            
            # Calculate percentile-based range to exclude outliers
            p_low = (100 - percentile_range) / 2
            p_high = 100 - p_low
            
            vmin_calc = np.percentile(masked_vals, p_low)
            vmax_calc = np.percentile(masked_vals, p_high)
            
            print(f"\n{comp_name}:")
            print(f"  Complete range: [{np.min(masked_vals):.4f}, {np.max(masked_vals):.4f}]")
            print(f"  {percentile_range}% range: [{vmin_calc:.4f}, {vmax_calc:.4f}]")
            print(f"  Mean ± Std: {np.mean(masked_vals):.4f} ± {np.std(masked_vals):.4f}")
            
            # Apply symmetry if requested
            if force_symmetric:
                max_abs = max(abs(vmin_calc), abs(vmax_calc))
                vmin_calc = -max_abs
                vmax_calc = max_abs
                print(f"  Symmetric range: [{vmin_calc:.4f}, {vmax_calc:.4f}]")
            
            # Add padding
            range_size = vmax_calc - vmin_calc
            padding_amount = range_size * padding
            vmin_final = vmin_calc - padding_amount
            vmax_final = vmax_calc + padding_amount
            
            print(f"  Final range (with {padding*100}% padding): [{vmin_final:.4f}, {vmax_final:.4f}]")
            
            composite_scales[comp_name] = (vmin_final, vmax_final)
        
        print("="*60)
        return composite_scales
    
    def calculate_chromophore_maps(self, hypercube):
        """
        Calculate individual chromophore maps using absorbance-based analysis.
        
        Args:
            hypercube (numpy.ndarray): White/dark corrected hypercube (reflectance)
            
        Returns:
            dict: Dictionary containing individual and composite chromophore maps
        """
        print("\n" + "="*60)
        print("CHROMOPHORE ANALYSIS - ABSORBANCE-BASED")
        print("="*60)
        
        # Convert reflectance to absorbance
        absorbance_cube = self.convert_to_absorbance(hypercube)
        print(f"Reflectance data range: {np.min(hypercube):.3f} to {np.max(hypercube):.3f}")
        print(f"Absorbance data range: {np.min(absorbance_cube):.3f} to {np.max(absorbance_cube):.3f}")
        
        h, w = absorbance_cube.shape[1:]
        mask = self.create_circular_mask(h, w)
        
        # Chromophore configurations from user's pasted content
        chromophores = {
            "Hemoglobin A": (9, 13, 1.1),
            "Hemoglobin B": (7, 12, 1.1),
            "Hemoglobin C": (9, 14, 1.3),
            "Melanin A": (1, 7, 0.50),
            "Melanin B": (1, 8, 0.50)
        }
        
        # Calculate individual chromophore maps using absorbance data
        individual_maps = {}
        for label, (b1, b2, k) in chromophores.items():
            if b1-1 < absorbance_cube.shape[0] and b2-1 < absorbance_cube.shape[0]:
                band1 = absorbance_cube[b1 - 1]  # Convert to 0-based indexing
                band2 = absorbance_cube[b2 - 1]  # Convert to 0-based indexing
                result = self.weighted_subtraction(band1, band2, k)
                individual_maps[label] = result
                print(f"Calculated {label}: Band {b1} - {k} × Band {b2}")
            else:
                print(f"Warning: {label} requires bands {b1},{b2} but hypercube only has {absorbance_cube.shape[0]} bands")
        
        # Calculate data-driven scales
        if individual_maps:
            vmin, vmax = self.calculate_optimal_scale(individual_maps, mask)
        else:
            vmin, vmax = -1, 1
        
        # Create composite maps
        composite_maps = {}
        
        # Composite Hemoglobin: H1 + H2 + H3
        hemoglobin_components = ["Hemoglobin A", "Hemoglobin B", "Hemoglobin C"]
        available_hemo = [comp for comp in hemoglobin_components if comp in individual_maps]
        if available_hemo:
            h_combined = sum(individual_maps[comp] for comp in available_hemo)
            composite_maps["Composite Hemoglobin"] = h_combined
            print(f"Composite Hemoglobin: Combined {len(available_hemo)} components")
        
        # Composite Melanin: M1 + M2
        melanin_components = ["Melanin A", "Melanin B"]
        available_melanin = [comp for comp in melanin_components if comp in individual_maps]
        if available_melanin:
            m_combined = sum(individual_maps[comp] for comp in available_melanin)
            composite_maps["Composite Melanin"] = m_combined
            print(f"Composite Melanin: Combined {len(available_melanin)} components")
        
        # ========== CALCULATE SEPARATE COMPOSITE SCALES ==========
        composite_scales = {}
        if composite_maps:
            composite_scales = self.calculate_composite_scale(
                composite_maps, mask,
                percentile_range=99.5,
                force_symmetric=True,
                padding=0.1
            )
        
        # Store results
        self.chromophore_individual_maps = individual_maps
        self.chromophore_composite_maps = composite_maps
        self.chromophore_mask = mask
        self.chromophore_scale = (vmin, vmax)  # Individual chromophore scale
        self.composite_scales = composite_scales  # Separate composite scales
        self.absorbance_cube = absorbance_cube
        
        print(f"\nGenerated {len(individual_maps)} individual maps and {len(composite_maps)} composite maps")
        print(f"Individual chromophore scale: [{vmin:.4f}, {vmax:.4f}]")
        if composite_scales:
            print("Composite scales:")
            for comp_name, (c_vmin, c_vmax) in composite_scales.items():
                print(f"  {comp_name}: [{c_vmin:.4f}, {c_vmax:.4f}]")
        print("="*60)
        
        return {
            'individual_maps': individual_maps,
            'composite_maps': composite_maps,
            'mask': mask,
            'scale': (vmin, vmax),
            'composite_scales': composite_scales,  # Add composite scales to return
            'absorbance_cube': absorbance_cube
        }
    
    def create_chromophore_visualization(self, map_data, map_name, colormap='jet', 
                                       scale=None, mask=None):
        """
        Create professional visualization for chromophore maps with proper scaling.
        
        Args:
            map_data (numpy.ndarray): Chromophore map data
            map_name (str): Name of the chromophore map
            colormap (str): Matplotlib colormap name
            scale (tuple): (vmin, vmax) for color scaling
            mask (numpy.ndarray): Boolean mask for valid pixels
            
        Returns:
            PIL.Image: Visualization image with colorbar
        """
        try:
            import matplotlib.pyplot as plt
            from matplotlib.colors import Normalize
            import io
            
            # Set up the figure
            fig, (ax_main, ax_cbar) = plt.subplots(1, 2, figsize=(10, 6), 
                                                  gridspec_kw={'width_ratios': [4, 1]})
            
            # Apply mask if provided
            if mask is not None:
                display_data = np.where(mask, map_data, np.nan)
            else:
                display_data = map_data
            
            # Set up color scaling
            if scale is not None:
                vmin, vmax = scale
                norm = Normalize(vmin=vmin, vmax=vmax)
            else:
                norm = None
            
            # Create main image
            im = ax_main.imshow(display_data, cmap=colormap, norm=norm)
            ax_main.set_title(f"{map_name}\nAbsorbance-Based Analysis", fontsize=14, fontweight='bold')
            ax_main.axis('off')
            
            # Create colorbar
            cbar = plt.colorbar(im, cax=ax_cbar)
            cbar.set_label('Absorbance Difference', fontsize=12)
            
            # Add statistics text
            if mask is not None:
                valid_data = map_data[mask]
                stats_text = f"Range: [{np.min(valid_data):.3f}, {np.max(valid_data):.3f}]\n"
                stats_text += f"Mean: {np.mean(valid_data):.3f}\n"
                stats_text += f"Std: {np.std(valid_data):.3f}"
                ax_main.text(0.02, 0.98, stats_text, transform=ax_main.transAxes, 
                           verticalalignment='top', bbox=dict(boxstyle='round', 
                           facecolor='white', alpha=0.8), fontsize=10)
            
            plt.tight_layout()
            
            # Convert to PIL Image
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
            buf.seek(0)
            pil_image = Image.open(buf)
            plt.close(fig)
            
            return pil_image
            
        except Exception as e:
            print(f"Error creating chromophore visualization: {e}")
            return None


    def apply_custom_equation(self, hypercube, equation, equation_name, colormap="viridis"):
        """
        Apply a custom equation to hyperspectral data with specified colormap.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            equation (str): Custom equation string (e.g., "B11 - 0.5 * B7").
            equation_name (str): Name of the equation for display.
            colormap (str): Matplotlib colormap name for visualization.
            
        Returns:
            numpy.ndarray: Processed result map.
        """
        try:
            print(f"Applying custom equation: {equation_name}")
            print(f"Equation: {equation}")
            print(f"Colormap: {colormap}")
            
            # Parse and evaluate the equation
            result_map = self._evaluate_equation(hypercube, equation)
            
            if result_map is None:
                print(f"Error: Failed to evaluate equation: {equation}")
                return None
            
            # Normalize the result
            result_normalized = self._fast_normalize_percentile(result_map)
            
            # Store for potential reuse
            setattr(self, f'custom_{equation_name.lower().replace(" ", "_")}_map', result_map)
            setattr(self, f'custom_{equation_name.lower().replace(" ", "_")}_map_normalized', result_normalized)
            
            print(f"Custom equation '{equation_name}' applied successfully")
            print(f"Result range: [{np.min(result_map):.3f}, {np.max(result_map):.3f}]")
            
            return result_normalized
            
        except Exception as e:
            print(f"Error applying custom equation '{equation_name}': {e}")
            return None
    
    def _evaluate_equation(self, hypercube, equation):
        """
        Evaluate a custom equation string on hyperspectral data.
        
        Args:
            hypercube (numpy.ndarray): Hyperspectral data cube (bands, height, width).
            equation (str): Equation string to evaluate.
            
        Returns:
            numpy.ndarray: Result of equation evaluation.
        """
        try:
            # Create a safe evaluation environment
            # Replace band references (B0, B1, etc.) with actual band data
            equation_processed = equation
            
            # Create a dictionary to hold band data
            bands_dict = {}
            
            # Find all band references in the equation (B0, B1, B2, etc.)
            import re
            band_pattern = r'B(\d+)'
            band_matches = re.findall(band_pattern, equation)
            
            for band_str in band_matches:
                band_idx = int(band_str)
                if band_idx < hypercube.shape[0]:
                    bands_dict[f'B{band_idx}'] = hypercube[band_idx, :, :].astype(np.float64)
                    # Replace in equation
                    equation_processed = equation_processed.replace(f'B{band_idx}', f'bands_dict["B{band_idx}"]')
                else:
                    print(f"Warning: Band B{band_idx} not available in hypercube (max: B{hypercube.shape[0]-1})")
                    return None
            
            # Create safe evaluation environment
            safe_dict = {
                'bands_dict': bands_dict,
                'np': np,
                '__builtins__': {}
            }
            
            # Evaluate the equation
            result = eval(equation_processed, safe_dict)
            
            return result.astype(np.float64)
            
        except Exception as e:
            print(f"Error evaluating equation '{equation}': {e}")
            return None
    
    def create_custom_visualization(self, data, equation_name, colormap="viridis", title_prefix="Custom Analysis"):
        """
        Create a clean visualization for custom equation results - matching standard chromophore map size.
        
        Args:
            data (numpy.ndarray): Normalized data to visualize.
            equation_name (str): Name of the equation.
            colormap (str): Matplotlib colormap name.
            title_prefix (str): Prefix for the title.
            
        Returns:
            PIL.Image: Clean visualization image with same size as standard maps.
        """
        try:
            # Use same figure size and layout as standard chromophore maps
            fig, (ax_main, ax_cbar) = plt.subplots(1, 2, figsize=(10, 6), 
                                                  gridspec_kw={'width_ratios': [4, 1]})
            
            # Apply circular mask if available
            if hasattr(self, 'rgb_image') and self.rgb_image is not None:
                h, w = data.shape[:2]
                mask = self.create_circular_mask(h, w)
                data_masked = np.where(mask, data, np.nan)
            else:
                data_masked = data
            
            # Create main image (same as standard maps)
            im = ax_main.imshow(data_masked, cmap=colormap)
            ax_main.set_title(f"{equation_name}\nCustom Equation Analysis", fontsize=14, fontweight='bold')
            ax_main.axis('off')
            
            # Create colorbar (same style as standard maps)
            cbar = plt.colorbar(im, cax=ax_cbar)
            cbar.set_label('Intensity', fontsize=12)
            
            # Tight layout for clean appearance
            plt.tight_layout()
            
            # Convert to PIL Image with same quality as standard maps
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', 
                       facecolor='white', edgecolor='none')
            buf.seek(0)
            pil_image = Image.open(buf)
            plt.close(fig)
            
            return pil_image
            
        except Exception as e:
            print(f"Error creating custom visualization for '{equation_name}': {e}")
            return None
