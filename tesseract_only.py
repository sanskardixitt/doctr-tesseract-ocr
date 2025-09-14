#!/usr/bin/env python3
"""
Standalone Tesseract OCR for Hindi and English text extraction
Simple script to test Tesseract output without DocTR
"""

import os
import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import pytesseract


class TesseractOCR:
    """
    Standalone Tesseract OCR class for Hindi and English text extraction
    """
    
    def __init__(self, tesseract_path: str = None):
        """
        Initialize Tesseract OCR
        
        Args:
            tesseract_path: Path to Tesseract executable (if not in PATH)
        """
        # Set Tesseract path if provided
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # Test Tesseract installation
        self._test_installation()
    
    def _test_installation(self):
        """Test Tesseract installation and language support"""
        try:
            # Get Tesseract version
            version = pytesseract.get_tesseract_version()
            print(f"✓ Tesseract version: {version}")
            
            # Get available languages
            langs = pytesseract.get_languages()
            print(f"✓ Available languages: {langs}")
            
            # Check Hindi support
            if 'hin' in langs:
                print("✓ Hindi language support available")
                self.hindi_available = True
            else:
                print("⚠ Hindi language not available")
                self.hindi_available = False
                
        except Exception as e:
            print(f"✗ Tesseract error: {e}")
            self.hindi_available = False
    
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
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Apply noise reduction
        denoised = cv2.medianBlur(gray, 3)
        
        # Apply adaptive thresholding for better text clarity
        processed = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        return processed
    
    def extract_text_simple(self, image_path: str, lang: str = 'hin+eng') -> str:
        """
        Simple text extraction using Tesseract
        
        Args:
            image_path: Path to the image file
            lang: Language configuration for Tesseract
            
        Returns:
            Extracted text as string
        """
        try:
            # Read image
            image = Image.open(image_path)
            
            # Extract text
            text = pytesseract.image_to_string(image, lang=lang)
            
            return text.strip()
            
        except Exception as e:
            print(f"Error: {e}")
            return ""
    
    def extract_text_with_confidence(self, image_path: str, lang: str = 'hin+eng') -> dict:
        """
        Extract text with confidence scores using Tesseract
        
        Args:
            image_path: Path to the image file
            lang: Language configuration for Tesseract
            
        Returns:
            Dictionary with text and confidence information
        """
        try:
            # Read image
            image = Image.open(image_path)
            
            # Extract text with confidence scores
            data = pytesseract.image_to_data(
                image, 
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
                'total_lines': len(text_lines),
                'avg_confidence': np.mean([line['confidence'] for line in text_lines]) if text_lines else 0
            }
            
        except Exception as e:
            print(f"Error: {e}")
            return {'text': '', 'lines': [], 'total_lines': 0, 'avg_confidence': 0}
    
    def extract_text_preprocessed(self, image_path: str, lang: str = 'hin+eng') -> dict:
        """
        Extract text with image preprocessing for better results
        
        Args:
            image_path: Path to the image file
            lang: Language configuration for Tesseract
            
        Returns:
            Dictionary with text and confidence information
        """
        try:
            # Preprocess image
            processed_image = self.preprocess_image(image_path)
            
            # Convert to PIL Image
            pil_image = Image.fromarray(processed_image)
            
            # Extract text with confidence scores
            data = pytesseract.image_to_data(
                pil_image, 
                lang=lang, 
                output_type=pytesseract.Output.DICT,
                config='--psm 6'
            )
            
            # Process the results (same as above)
            text_lines = []
            current_line = ""
            current_confidence = []
            
            for i in range(len(data['text'])):
                word = data['text'][i].strip()
                conf = int(data['conf'][i])
                
                if word and conf > 0:
                    current_line += word + " "
                    current_confidence.append(conf)
                elif current_line.strip():
                    text_lines.append({
                        'text': current_line.strip(),
                        'confidence': np.mean(current_confidence) if current_confidence else 0
                    })
                    current_line = ""
                    current_confidence = []
            
            if current_line.strip():
                text_lines.append({
                    'text': current_line.strip(),
                    'confidence': np.mean(current_confidence) if current_confidence else 0
                })
            
            full_text = "\n".join([line['text'] for line in text_lines])
            
            return {
                'text': full_text,
                'lines': text_lines,
                'total_lines': len(text_lines),
                'avg_confidence': np.mean([line['confidence'] for line in text_lines]) if text_lines else 0,
                'preprocessed': True
            }
            
        except Exception as e:
            print(f"Error: {e}")
            return {'text': '', 'lines': [], 'total_lines': 0, 'avg_confidence': 0, 'preprocessed': True}
    
    def test_different_configs(self, image_path: str) -> dict:
        """
        Test different Tesseract configurations
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with results from different configurations
        """
        configs = {
            'default': '--psm 6',
            'single_line': '--psm 7',
            'single_word': '--psm 8',
            'raw_line': '--psm 13',
            'hindi_only': '--psm 6 -l hin',
            'english_only': '--psm 6 -l eng'
        }
        
        results = {}
        
        for config_name, config in configs.items():
            try:
                image = Image.open(image_path)
                text = pytesseract.image_to_string(image, config=config)
                results[config_name] = {
                    'text': text.strip(),
                    'config': config
                }
            except Exception as e:
                results[config_name] = {
                    'text': f"Error: {e}",
                    'config': config
                }
        
        return results
    
    def save_results(self, result: dict, image_path: str, output_dir: str = "tesseract_results"):
        """Save OCR results to files"""
        os.makedirs(output_dir, exist_ok=True)
        
        filename = Path(image_path).stem
        
        # Save simple text
        with open(os.path.join(output_dir, f"{filename}_text.txt"), 'w', encoding='utf-8') as f:
            f.write(result['text'])
        
        # Save detailed results
        with open(os.path.join(output_dir, f"{filename}_detailed.txt"), 'w', encoding='utf-8') as f:
            f.write(f"Image: {image_path}\n")
            f.write(f"Total lines: {result['total_lines']}\n")
            f.write(f"Average confidence: {result['avg_confidence']:.2f}%\n")
            f.write(f"Preprocessed: {result.get('preprocessed', False)}\n\n")
            
            f.write("=== EXTRACTED TEXT ===\n")
            f.write(result['text'])
            f.write("\n\n=== LINE-BY-LINE ANALYSIS ===\n")
            
            for i, line in enumerate(result['lines']):
                f.write(f"Line {i+1}: {line['text']}\n")
                f.write(f"  Confidence: {line['confidence']:.2f}%\n\n")


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description="Standalone Tesseract OCR for Hindi and English text")
    parser.add_argument("input", help="Input image file")
    parser.add_argument("-o", "--output", default="tesseract_results", help="Output directory for results")
    parser.add_argument("--tesseract-path", help="Path to Tesseract executable")
    parser.add_argument("--lang", default="hin+eng", help="Language configuration (default: hin+eng)")
    parser.add_argument("--preprocess", action="store_true", help="Apply image preprocessing")
    parser.add_argument("--test-configs", action="store_true", help="Test different Tesseract configurations")
    parser.add_argument("--simple", action="store_true", help="Simple text extraction only")
    
    args = parser.parse_args()
    
    # Initialize Tesseract OCR
    ocr = TesseractOCR(tesseract_path=args.tesseract_path)
    
    if not ocr.hindi_available and 'hin' in args.lang:
        print("⚠ Warning: Hindi language not available, using English only")
        args.lang = 'eng'
    
    # Check if input file exists
    if not os.path.exists(args.input):
        print(f"Error: {args.input} is not a valid file")
        return
    
    print(f"Processing: {args.input}")
    print(f"Language: {args.lang}")
    
    if args.test_configs:
        # Test different configurations
        print("\n=== Testing Different Configurations ===")
        results = ocr.test_different_configs(args.input)
        
        for config_name, result in results.items():
            print(f"\n--- {config_name.upper()} ---")
            print(f"Config: {result['config']}")
            print(f"Text: {result['text'][:200]}...")
        
        # Save results
        os.makedirs(args.output, exist_ok=True)
        filename = Path(args.input).stem
        with open(os.path.join(args.output, f"{filename}_configs.txt"), 'w', encoding='utf-8') as f:
            for config_name, result in results.items():
                f.write(f"=== {config_name.upper()} ===\n")
                f.write(f"Config: {result['config']}\n")
                f.write(f"Text: {result['text']}\n\n")
        
        print(f"\nResults saved to: {args.output}")
        
    elif args.simple:
        # Simple text extraction
        text = ocr.extract_text_simple(args.input, args.lang)
        print(f"\nExtracted text:\n{text}")
        
        # Save simple result
        os.makedirs(args.output, exist_ok=True)
        filename = Path(args.input).stem
        with open(os.path.join(args.output, f"{filename}_simple.txt"), 'w', encoding='utf-8') as f:
            f.write(text)
        
    else:
        # Detailed extraction with confidence scores
        if args.preprocess:
            result = ocr.extract_text_preprocessed(args.input, args.lang)
        else:
            result = ocr.extract_text_with_confidence(args.input, args.lang)
        
        print(f"\nExtracted text:\n{result['text']}")
        print(f"\nTotal lines: {result['total_lines']}")
        print(f"Average confidence: {result['avg_confidence']:.2f}%")
        
        # Save results
        ocr.save_results(result, args.input, args.output)
        print(f"\nResults saved to: {args.output}")


if __name__ == "__main__":
    main()
