#!/usr/bin/env python3
"""
Setup script for DocTR OCR project
"""

import subprocess
import sys
import os


def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed:")
        print(f"Error: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("✗ Python 3.7 or higher is required")
        print(f"Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    else:
        print(f"✓ Python version {version.major}.{version.minor}.{version.micro} is compatible")
        return True


def install_requirements():
    """Install required packages"""
    if not os.path.exists("requirements.txt"):
        print("✗ requirements.txt not found")
        return False
    
    return run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing required packages"
    )


def test_installation():
    """Test if the installation works"""
    test_code = """
try:
    import torch
    import cv2
    from PIL import Image
    from doctr.io import DocumentFile
    from doctr.models import ocr_predictor
    print("✓ All imports successful")
    
    # Test basic OCR initialization
    predictor = ocr_predictor(pretrained=True)
    print("✓ DocTR OCR predictor initialized successfully")
    
except ImportError as e:
    print(f"✗ Import error: {e}")
    return False
except Exception as e:
    print(f"✗ Initialization error: {e}")
    return False
"""
    
    return run_command(
        f"{sys.executable} -c \"{test_code}\"",
        "Testing installation"
    )


def main():
    """Main setup function"""
    print("DocTR OCR Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Upgrade pip
    run_command(
        f"{sys.executable} -m pip install --upgrade pip",
        "Upgrading pip"
    )
    
    # Install requirements
    if not install_requirements():
        print("\n✗ Setup failed during package installation")
        print("Please check the error messages above and try again.")
        sys.exit(1)
    
    # Test installation
    if not test_installation():
        print("\n✗ Setup failed during testing")
        print("Please check the error messages above and try again.")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✓ Setup completed successfully!")
    print("\nYou can now use DocTR OCR:")
    print("1. Run: python doctr_ocr.py your_image.jpg")
    print("2. Or use the Python API as shown in example_usage.py")
    print("3. Check README.md for detailed usage instructions")


if __name__ == "__main__":
    main()
