#!/usr/bin/env python3
"""
Hybrid OCR Script combining DocTR and Tesseract for English and Hindi text extraction
Uses DocTR for English text and Tesseract for Hindi/Devanagari script
"""

import os
import argparse
from pathlib import Path
from typing import List, Union, Dict, Any, Tuple
import cv2
import numpy as np
from PIL import Image
import torch
import pytesseract

from doctr.io import DocumentFile
from doctr.models import ocr_predictor


class HybridOCR:
    """
    Hybrid OCR class combining DocTR and Tesseract for optimal English and Hindi text extraction
    """
    
    def __init__(self, 
                 det_arch: str = "db_mobilenet_v3_large",
                 reco_arch: str = "crnn_mobilenet_v3_small",
                 pretrained: bool = True,
                 device: str = None,
                 tesseract_path: str = None):
        """
        Initialize Hybrid OCR model
        
        Args:
            det_arch: Detection architecture to use for DocTR
            reco_arch: Recognition architecture to use for DocTR
            pretrained: Whether to use pretrained weights for DocTR
            device: Device to run inference on ('cpu', 'cuda', or None for auto)
            tesseract_path: Path to Tesseract executable (if not in PATH)
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}")
        
        # Set Tesseract path if provided
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # Initialize DocTR for English text
        self.doctr_predictor = self._initialize_doctr(det_arch, reco_arch, pretrained)
        
        # Configure Tesseract for Hindi
        self._configure_tesseract()
        
    def _initialize_doctr(self, det_arch, reco_arch, pretrained):
        """Initialize DocTR predictor with fallback options"""
        fallback_configs = [
            (det_arch, reco_arch),
            ("db_mobilenet_v3_large", "crnn_mobilenet_v3_small"),
            ("db_mobilenet_v3_small", "crnn_mobilenet_v3_small"),
        ]
        
        for i, (det, reco) in enumerate(fallback_configs):
            try:
                print(f"Initializing DocTR with {det} + {reco}...")
                predictor = ocr_predictor(
                    det_arch=det,
                    reco_arch=reco,
                    pretrained=pretrained
                )
                print(f"✓ DocTR initialized successfully")
                return predictor
            except Exception as e:
                print(f"✗ DocTR failed with {det} + {reco}: {str(e)}")
                if i < len(fallback_configs) - 1:
                    continue
                else:
                    print("DocTR initialization failed, will use Tesseract only")
                    return None
    
    def _configure_tesseract(self):
        """Configure Tesseract for Hindi text recognition"""
        try:
            # Test Tesseract installation
            pytesseract.get_tesseract_version()
            print("✓ Tesseract is available")
            
            # Check for Hindi language support
            langs = pytesseract.get_languages()
            if 'hin' in langs:
                print("✓ Hindi language support available")
                self.hindi_available = True
            else:
                print("⚠ Hindi language not available, using English only")
                self.hindi_available = False
                
        except Exception as e:
            print(f"⚠ Tesseract not available: {e}")
            self.hindi_available = False
    
    def preprocess_for_hindi(self, image_path: str) -> np.ndarray:
        """
        Preprocess image specifically for Hindi text recognition
        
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
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Apply noise reduction
        denoised = cv2.medianBlur(gray, 3)
        
        # Apply adaptive thresholding for better text clarity
        processed = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Morphological operations to clean up the image
        kernel = np.ones((1, 1), np.uint8)
        processed = cv2.morphologyEx(processed, cv2.MORPH_CLOSE, kernel)
        
        return processed
    
    def extract_text_with_tesseract(self, image_path: str, lang: str = 'hin+eng') -> Dict[str, Any]:
        """
        Extract text using Tesseract with Hindi and English support
        
        Args:
            image_path: Path to the image file
            lang: Language configuration for Tesseract
            
        Returns:
            Dictionary with extracted text and confidence information
        """
        try:
            # Preprocess image for better Hindi recognition
            processed_image = self.preprocess_for_hindi(image_path)
            
            # Extract text with confidence scores
            data = pytesseract.image_to_data(
                processed_image, 
                lang=lang, 
                output_type=pytesseract.Output.DICT,
                config='--psm 6'  # Assume uniform block of text
            )
            
            # Process the results
            text_lines = []
            current_line = ""
            current_confidence = []
            
            for i in range(len(data['text'])):
                word = data['text'][i].strip()
                conf = int(data['conf'][i])
                
                if word and conf > 0:  # Valid word
                    current_line += word + " "
                    current_confidence.append(conf)
                elif current_line.strip():  # End of line
                    text_lines.append({
                        'text': current_line.strip(),
                        'confidence': np.mean(current_confidence) if current_confidence else 0
                    })
                    current_line = ""
                    current_confidence = []
            
            # Add the last line if exists
            if current_line.strip():
                text_lines.append({
                    'text': current_line.strip(),
                    'confidence': np.mean(current_confidence) if current_confidence else 0
                })
            
            # Combine all text
            full_text = "\n".join([line['text'] for line in text_lines])
            
            return {
                'text': full_text,
                'lines': text_lines,
                'method': 'tesseract',
                'language': lang
            }
            
        except Exception as e:
            print(f"Tesseract error: {e}")
            return {'text': '', 'lines': [], 'method': 'tesseract', 'error': str(e)}
    
    def extract_text_with_doctr(self, image_path: str) -> Dict[str, Any]:
        """
        Extract text using DocTR
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with extracted text and confidence information
        """
        if not self.doctr_predictor:
            return {'text': '', 'lines': [], 'method': 'doctr', 'error': 'DocTR not available'}
        
        try:
            # Load image with DocTR
            image = DocumentFile.from_images(image_path)
            image = image[0]
            
            # Run OCR inference
            result = self.doctr_predictor([image])
            
            # Extract text from results
            text_lines = []
            
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        line_text = ""
                        line_confidence = []
                        
                        for word in line.words:
                            if word.value.strip():
                                line_text += word.value + " "
                                line_confidence.append(word.confidence)
                        
                        if line_text.strip():
                            text_lines.append({
                                'text': line_text.strip(),
                                'confidence': np.mean(line_confidence) if line_confidence else 0
                            })
            
            # Combine all text
            full_text = "\n".join([line['text'] for line in text_lines])
            
            return {
                'text': full_text,
                'lines': text_lines,
                'method': 'doctr'
            }
            
        except Exception as e:
            print(f"DocTR error: {e}")
            return {'text': '', 'lines': [], 'method': 'doctr', 'error': str(e)}
    
    def extract_text_hybrid(self, image_path: str) -> Dict[str, Any]:
        """
        Extract text using both DocTR and Tesseract, combining results
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with combined results
        """
        print(f"Processing: {image_path}")
        
        # Get results from both methods
        doctr_result = self.extract_text_with_doctr(image_path)
        tesseract_result = self.extract_text_with_tesseract(image_path)
        
        # Combine results
        combined_lines = []
        
        # Add DocTR results (better for English)
        for line in doctr_result['lines']:
            if line['confidence'] > 0.5:  # Only high-confidence results
                combined_lines.append({
                    'text': line['text'],
                    'confidence': line['confidence'],
                    'method': 'doctr'
                })
        
        # Add Tesseract results (better for Hindi)
        for line in tesseract_result['lines']:
            if line['confidence'] > 30:  # Tesseract confidence is 0-100
                combined_lines.append({
                    'text': line['text'],
                    'confidence': line['confidence'] / 100,  # Normalize to 0-1
                    'method': 'tesseract'
                })
        
        # Sort by confidence and remove duplicates
        combined_lines = sorted(combined_lines, key=lambda x: x['confidence'], reverse=True)
        
        # Remove similar lines (simple deduplication)
        unique_lines = []
        for line in combined_lines:
            is_duplicate = False
            for existing in unique_lines:
                if self._similarity(line['text'], existing['text']) > 0.8:
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique_lines.append(line)
        
        # Combine text
        full_text = "\n".join([line['text'] for line in unique_lines])
        
        return {
            'text': full_text,
            'lines': unique_lines,
            'doctr_result': doctr_result,
            'tesseract_result': tesseract_result,
            'method': 'hybrid'
        }
    
    def _similarity(self, text1: str, text2: str) -> float:
        """Calculate simple text similarity"""
        if not text1 or not text2:
            return 0.0
        
        # Simple character-based similarity
        set1 = set(text1.lower())
        set2 = set(text2.lower())
        
        if not set1 and not set2:
            return 1.0
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def save_results(self, results: Dict[str, Any], image_path: str, output_dir: str = "hybrid_ocr_results"):
        """Save OCR results to files"""
        os.makedirs(output_dir, exist_ok=True)
        
        filename = Path(image_path).stem
        
        # Save combined results
        with open(os.path.join(output_dir, f"{filename}_combined.txt"), 'w', encoding='utf-8') as f:
            f.write(results['text'])
        
        # Save detailed results
        with open(os.path.join(output_dir, f"{filename}_detailed.txt"), 'w', encoding='utf-8') as f:
            f.write(f"Image: {image_path}\n")
            f.write(f"Method: {results['method']}\n")
            f.write(f"Lines found: {len(results['lines'])}\n\n")
            
            f.write("=== COMBINED RESULTS ===\n")
            for i, line in enumerate(results['lines']):
                f.write(f"Line {i+1}: {line['text']}\n")
                method = line.get('method', 'unknown')
                f.write(f"  Confidence: {line['confidence']:.3f} | Method: {method}\n\n")
            
            if 'doctr_result' in results:
                f.write("\n=== DocTR RESULTS ===\n")
                f.write(f"Text: {results['doctr_result']['text']}\n")
            
            if 'tesseract_result' in results:
                f.write("\n=== TESSERACT RESULTS ===\n")
                f.write(f"Text: {results['tesseract_result']['text']}\n")


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description="Hybrid OCR for English and Hindi text extraction")
    parser.add_argument("input", help="Input image file or directory")
    parser.add_argument("-o", "--output", default="hybrid_ocr_results", help="Output directory for results")
    parser.add_argument("--tesseract-path", help="Path to Tesseract executable")
    parser.add_argument("--method", choices=['hybrid', 'doctr', 'tesseract'], default='hybrid', 
                       help="OCR method to use")
    
    args = parser.parse_args()
    
    # Initialize Hybrid OCR
    ocr = HybridOCR(tesseract_path=args.tesseract_path)
    
    # Determine input files
    input_path = Path(args.input)
    if input_path.is_file():
        image_paths = [str(input_path)]
    elif input_path.is_dir():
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
    for image_path in image_paths:
        if args.method == 'hybrid':
            result = ocr.extract_text_hybrid(image_path)
        elif args.method == 'doctr':
            result = ocr.extract_text_with_doctr(image_path)
        elif args.method == 'tesseract':
            result = ocr.extract_text_with_tesseract(image_path)
        
        # Save results
        ocr.save_results(result, image_path, args.output)
        print(f"Results saved for: {image_path}")


if __name__ == "__main__":
    main()
