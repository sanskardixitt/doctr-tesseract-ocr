#!/usr/bin/env python3
"""
DocTR OCR Script for English and Hindi Text Extraction
Supports both single image and batch processing
"""

import os
import argparse
from pathlib import Path
from typing import List, Union, Dict, Any
import cv2
import numpy as np
from PIL import Image
import torch

from doctr.io import DocumentFile
from doctr.models import ocr_predictor
from doctr.models.detection.predictor import DetectionPredictor
from doctr.models.recognition.predictor import RecognitionPredictor


class DocTROCR:
    """
    DocTR-based OCR class for extracting text from images containing English and Hindi text
    """
    
    def __init__(self, 
                 det_arch: str = "db_mobilenet_v3_large",
                 reco_arch: str = "crnn_mobilenet_v3_small",
                 pretrained: bool = True,
                 device: str = None):
        """
        Initialize DocTR OCR model
        
        Args:
            det_arch: Detection architecture to use
            reco_arch: Recognition architecture to use  
            pretrained: Whether to use pretrained weights
            device: Device to run inference on ('cpu', 'cuda', or None for auto)
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}")
        
        # Try to initialize with fallback options
        self.predictor = self._initialize_predictor(det_arch, reco_arch, pretrained)
        
        # Move model to device
        self.predictor = self.predictor.to(self.device)
    
    def _initialize_predictor(self, det_arch, reco_arch, pretrained):
        """Initialize predictor with fallback options for download issues"""
        # List of fallback configurations
        fallback_configs = [
            (det_arch, reco_arch),  # Original config
            ("db_mobilenet_v3_large", "crnn_mobilenet_v3_small"),  # Mobile config
            ("db_mobilenet_v3_small", "crnn_mobilenet_v3_small"),  # Small config
        ]
        
        for i, (det, reco) in enumerate(fallback_configs):
            try:
                print(f"Attempting to initialize with {det} + {reco}...")
                predictor = ocr_predictor(
                    det_arch=det,
                    reco_arch=reco,
                    pretrained=pretrained
                )
                print(f"✓ Successfully initialized with {det} + {reco}")
                return predictor
            except Exception as e:
                print(f"✗ Failed with {det} + {reco}: {str(e)}")
                if i < len(fallback_configs) - 1:
                    print("Trying next configuration...")
                    continue
                else:
                    print("All configurations failed. Trying without pretrained weights...")
                    try:
                        predictor = ocr_predictor(
                            det_arch="db_mobilenet_v3_small",
                            reco_arch="crnn_mobilenet_v3_small",
                            pretrained=False
                        )
                        print("✓ Successfully initialized without pretrained weights")
                        return predictor
                    except Exception as final_e:
                        raise RuntimeError(f"Failed to initialize OCR predictor: {str(final_e)}")
        
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess image for better OCR results
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image as numpy array
        """
        # Read image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")
            
        # Convert BGR to RGB
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Optional preprocessing for better results
        # Convert to grayscale for better text detection
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Apply adaptive thresholding to improve text clarity
        processed = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Convert back to 3-channel for DocTR
        processed = cv2.cvtColor(processed, cv2.COLOR_GRAY2RGB)
        
        return processed
    
    def preprocess_image_array(self, image_array: np.ndarray) -> np.ndarray:
        """
        Preprocess image array for better OCR results
        
        Args:
            image_array: Image as numpy array
            
        Returns:
            Preprocessed image as numpy array
        """
        # Convert to grayscale for better text detection
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = image_array
            
        # Apply adaptive thresholding to improve text clarity
        processed = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Convert back to 3-channel for DocTR
        processed = cv2.cvtColor(processed, cv2.COLOR_GRAY2RGB)
        
        return processed
    
    def extract_text_from_image(self, 
                               image_path: str, 
                               preprocess: bool = True,
                               return_boxes: bool = False) -> Union[str, Dict[str, Any]]:
        """
        Extract text from a single image
        
        Args:
            image_path: Path to the image file
            preprocess: Whether to apply preprocessing
            return_boxes: Whether to return bounding box information
            
        Returns:
            Extracted text string or dictionary with text and box information
        """
        try:
            # Load image with DocTR (it handles preprocessing internally)
            image = DocumentFile.from_images(image_path)
            image = image[0]
            
            # Run OCR inference
            result = self.predictor([image])
            
            # Extract text from results
            extracted_text = []
            boxes_info = []
            
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        line_text = ""
                        line_boxes = []
                        
                        for word in line.words:
                            if word.value.strip():  # Skip empty words
                                line_text += word.value + " "
                                if return_boxes:
                                    line_boxes.append({
                                        'text': word.value,
                                        'confidence': word.confidence,
                                        'geometry': word.geometry
                                    })
                        
                        if line_text.strip():
                            extracted_text.append(line_text.strip())
                            if return_boxes:
                                boxes_info.append({
                                    'line_text': line_text.strip(),
                                    'words': line_boxes
                                })
            
            # Join all lines
            full_text = "\n".join(extracted_text)
            
            if return_boxes:
                return {
                    'text': full_text,
                    'boxes': boxes_info,
                    'page_count': len(result.pages)
                }
            else:
                return full_text
                
        except Exception as e:
            print(f"Error processing image {image_path}: {str(e)}")
            return "" if not return_boxes else {'text': '', 'boxes': [], 'page_count': 0}
    
    def extract_text_from_batch(self, 
                               image_paths: List[str],
                               preprocess: bool = True,
                               return_boxes: bool = False) -> List[Union[str, Dict[str, Any]]]:
        """
        Extract text from multiple images
        
        Args:
            image_paths: List of paths to image files
            preprocess: Whether to apply preprocessing
            return_boxes: Whether to return bounding box information
            
        Returns:
            List of extracted text or dictionaries with text and box information
        """
        results = []
        
        for image_path in image_paths:
            print(f"Processing: {image_path}")
            result = self.extract_text_from_image(
                image_path, preprocess=preprocess, return_boxes=return_boxes
            )
            results.append(result)
            
        return results
    
    def save_results(self, 
                    results: List[Union[str, Dict[str, Any]]], 
                    image_paths: List[str],
                    output_dir: str = "ocr_results"):
        """
        Save OCR results to text files
        
        Args:
            results: List of OCR results
            image_paths: List of corresponding image paths
            output_dir: Directory to save results
        """
        os.makedirs(output_dir, exist_ok=True)
        
        for result, image_path in zip(results, image_paths):
            # Get filename without extension
            filename = Path(image_path).stem
            
            if isinstance(result, dict):
                # Save text
                text_file = os.path.join(output_dir, f"{filename}_text.txt")
                with open(text_file, 'w', encoding='utf-8') as f:
                    f.write(result['text'])
                
                # Save detailed results with boxes
                details_file = os.path.join(output_dir, f"{filename}_details.txt")
                with open(details_file, 'w', encoding='utf-8') as f:
                    f.write(f"Image: {image_path}\n")
                    f.write(f"Pages: {result['page_count']}\n")
                    f.write(f"Lines found: {len(result['boxes'])}\n\n")
                    
                    for i, line_info in enumerate(result['boxes']):
                        f.write(f"Line {i+1}: {line_info['line_text']}\n")
                        for j, word_info in enumerate(line_info['words']):
                            f.write(f"  Word {j+1}: '{word_info['text']}' "
                                   f"(confidence: {word_info['confidence']:.3f})\n")
                        f.write("\n")
            else:
                # Save simple text result
                text_file = os.path.join(output_dir, f"{filename}_text.txt")
                with open(text_file, 'w', encoding='utf-8') as f:
                    f.write(result)


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description="DocTR OCR for English and Hindi text extraction")
    parser.add_argument("input", help="Input image file or directory")
    parser.add_argument("-o", "--output", default="ocr_results", help="Output directory for results")
    parser.add_argument("--no-preprocess", action="store_true", help="Skip image preprocessing")
    parser.add_argument("--boxes", action="store_true", help="Include bounding box information")
    parser.add_argument("--det-arch", default="db_resnet50", help="Detection architecture")
    parser.add_argument("--reco-arch", default="crnn_vgg16_bn", help="Recognition architecture")
    parser.add_argument("--device", help="Device to use (cpu/cuda)")
    
    args = parser.parse_args()
    
    # Initialize OCR
    ocr = DocTROCR(
        det_arch=args.det_arch,
        reco_arch=args.reco_arch,
        device=args.device
    )
    
    # Determine input files
    input_path = Path(args.input)
    if input_path.is_file():
        image_paths = [str(input_path)]
    elif input_path.is_dir():
        # Find all image files in directory
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        image_paths = [
            str(p) for p in input_path.rglob('*') 
            if p.suffix.lower() in image_extensions
        ]
    else:
        print(f"Error: {args.input} is not a valid file or directory")
        return
    
    if not image_paths:
        print("No image files found")
        return
    
    print(f"Found {len(image_paths)} image(s) to process")
    
    # Process images
    results = ocr.extract_text_from_batch(
        image_paths,
        preprocess=not args.no_preprocess,
        return_boxes=args.boxes
    )
    
    # Save results
    ocr.save_results(results, image_paths, args.output)
    print(f"Results saved to: {args.output}")


if __name__ == "__main__":
    main()
