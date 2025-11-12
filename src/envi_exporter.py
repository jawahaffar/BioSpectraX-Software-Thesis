"""
ENVI BSQ/HDR Exporter for Hyperspectral Data.

This module provides functions for saving hyperspectral data in ENVI BSQ format
with HDR header files for compatibility with Scyven and other hyperspectral
visualization software.
"""

import os
import numpy as np
import datetime

def save_hypercube_as_envi(hypercube, output_path, wavelengths=None, interleave='bsq', data_type=4):
    """
    Save a hyperspectral cube in ENVI format (BSQ/HDR).
    
    Args:
        hypercube (numpy.ndarray): Hyperspectral cube with dimensions (bands, height, width).
        output_path (str): Path to save the output files (without extension).
        wavelengths (dict or list, optional): Dictionary mapping band index to wavelength value, or a list of wavelength values.
        interleave (str, optional): Interleave format ('bsq', 'bil', or 'bip'). Default is 'bsq'.
        data_type (int, optional): ENVI data type code. Default is 4 (float32).
            1 = 8-bit byte
            2 = 16-bit signed integer
            3 = 32-bit signed integer
            4 = 32-bit float
            5 = 64-bit float
            6 = 2x32-bit complex
            9 = 2x64-bit complex
            12 = 16-bit unsigned integer
            13 = 32-bit unsigned integer
            14 = 64-bit signed integer
            15 = 64-bit unsigned integer
    
    Returns:
        tuple: (data_file, header_file) Paths to the created files.
    """
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    data_file = f"{output_path}.{interleave.lower()}"
    header_file = f"{output_path}.hdr"
    
    if hypercube.ndim != 3:
        raise ValueError(f"Hypercube must be 3-dimensional, got shape {hypercube.shape}")
    
    bands, height, width = hypercube.shape
    
    dtype_map = {
        1: np.uint8, 2: np.int16, 3: np.int32, 4: np.float32,
        5: np.float64, 12: np.uint16, 13: np.uint32,
        14: np.int64, 15: np.uint64
    }
    
    if data_type not in dtype_map:
        raise ValueError(f"Unsupported ENVI data type: {data_type}")
    
    if hypercube.dtype != dtype_map[data_type]:
        hypercube = hypercube.astype(dtype_map[data_type])
    
    if interleave.lower() == 'bsq':
        hypercube.tofile(data_file)
    elif interleave.lower() == 'bil':
        hypercube.transpose(1, 0, 2).tofile(data_file)
    elif interleave.lower() == 'bip':
        hypercube.transpose(1, 2, 0).tofile(data_file)
    else:
        raise ValueError(f"Unsupported interleave format: {interleave}")

    # Prepare band-ordered wavelength list (for default bands calculation)
    band_ordered_wavelengths = None
    if wavelengths is not None:
        if isinstance(wavelengths, dict):
            # Ensure wavelengths are extracted in order of band indices 0 to (bands-1)
            band_ordered_wavelengths = [wavelengths.get(i, 0.0) for i in range(bands)]
            if any(wl == 0.0 for wl in band_ordered_wavelengths if not wavelengths.get(band_ordered_wavelengths.index(wl)) == 0.0) : # check if any default 0.0 was due to missing key
                 print(f"Warning: Some wavelengths were missing from the input dictionary and set to 0.0.")
        elif isinstance(wavelengths, list):
            if len(wavelengths) == bands:
                band_ordered_wavelengths = list(wavelengths) # Assume correct order
            else:
                print(f"Warning: Wavelength list length ({len(wavelengths)}) does not match number of bands ({bands}). Omitting wavelength data.")
        else:
            print(f"Warning: Wavelengths provided in an unsupported format: {type(wavelengths)}. Omitting wavelength data.")

    # Prepare sorted wavelength list for HDR display (as per Scyven comment)
    hdr_display_wavelengths = None
    if band_ordered_wavelengths is not None:
        hdr_display_wavelengths = sorted(band_ordered_wavelengths)

    with open(header_file, 'w') as f:
        f.write("ENVI\n")
        f.write(f"description = {{{os.path.basename(output_path)}}}\n")
        f.write(f"sensor type = MQ022HG-IM-SM4X4-VIS\n") # Assuming this sensor type, or make it configurable
        f.write(f"samples = {width}\n")
        f.write(f"lines = {height}\n")
        f.write(f"bands = {bands}\n")
        f.write(f"header offset = 0\n")
        f.write(f"file type = ENVI Standard\n")
        f.write(f"data type = {data_type}\n")
        f.write(f"interleave = {interleave.lower()}\n")
        f.write(f"byte order = 0\n")  # 0 = little endian
        
        if hdr_display_wavelengths is not None:
            f.write("wavelength units = Nanometers\n")
            wavelength_str = "{ " + ", ".join([f"{w:.2f}" for w in hdr_display_wavelengths]) + " }" # Using .2f for precision
            f.write(f"wavelength = {wavelength_str}\n")
        
        f.write(f"acquisition time = {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        if bands >= 3:
            if band_ordered_wavelengths is not None:
                red_target, green_target, blue_target = 650, 550, 450
                # Find original band indices (0-indexed) closest to RGB targets
                red_band_idx = min(range(len(band_ordered_wavelengths)), key=lambda i: abs(band_ordered_wavelengths[i] - red_target))
                green_band_idx = min(range(len(band_ordered_wavelengths)), key=lambda i: abs(band_ordered_wavelengths[i] - green_target))
                blue_band_idx = min(range(len(band_ordered_wavelengths)), key=lambda i: abs(band_ordered_wavelengths[i] - blue_target))
                f.write(f"default bands = {{{red_band_idx+1}, {green_band_idx+1}, {blue_band_idx+1}}}\n")
            else:
                # Fallback if no wavelength info, use first, middle, last bands (1-indexed)
                f.write(f"default bands = {{{1}, {bands//2 +1 if bands > 1 else 1}, {bands}}}\n")
    
    print(f"Saved hypercube to {data_file} with header {header_file}")
    return data_file, header_file

def save_hypercube_for_scyven(hypercube, output_path, wavelengths=None):
    """
    Save a hyperspectral cube in ENVI BSQ format specifically for Scyven.
    
    Args:
        hypercube (numpy.ndarray): Hyperspectral cube with dimensions (bands, height, width).
        output_path (str): Path to save the output files (without extension).
        wavelengths (dict or list, optional): Wavelength information (see save_hypercube_as_envi).
    
    Returns:
        tuple: (data_file, header_file) Paths to the created files.
    """
    return save_hypercube_as_envi(hypercube, output_path, wavelengths, interleave='bsq', data_type=4)

