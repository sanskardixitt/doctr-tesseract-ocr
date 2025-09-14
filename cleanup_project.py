#!/usr/bin/env python3
"""
Project Cleanup Script
Removes unnecessary files to clean up the DocTR OCR project
"""

import os
import shutil
from pathlib import Path

def cleanup_project():
    """Clean up unnecessary files from the project"""
    
    print("🧹 DocTR OCR Project Cleanup")
    print("=" * 40)
    
    # Files and directories to remove
    cleanup_items = {
        # Python cache
        "__pycache__": "Python cache directory",
        
        # Test images and sample files
        "english para.jpg": "Test image file",
        "hindicheck.png": "Test image file", 
        "hindipara.png": "Test image file",
        "sample_mixed_document.txt": "Sample document file",
        
        # Redundant documentation (optional)
        "HINDI_OCR_GUIDE.md": "Redundant guide (info in main README)",
        "MIXED_LANGUAGE_GUIDE.md": "Redundant guide (info in main README)",
        "TESSERACT_ONLY_GUIDE.md": "Redundant guide (info in main README)",
        
        # Test scripts (optional)
        "test_hybrid_ocr.py": "Test script",
        "test_mixed_language.py": "Test script", 
        "test_ocr.py": "Test script",
        
        # Output directories
        "hybrid_ocr_results": "Test output directory",
        "tesseract_results": "Test output directory (if exists)",
    }
    
    removed_count = 0
    skipped_count = 0
    
    for item, description in cleanup_items.items():
        if os.path.exists(item):
            try:
                if os.path.isdir(item):
                    shutil.rmtree(item)
                    print(f"✅ Removed directory: {item} ({description})")
                else:
                    os.remove(item)
                    print(f"✅ Removed file: {item} ({description})")
                removed_count += 1
            except Exception as e:
                print(f"❌ Failed to remove {item}: {e}")
                skipped_count += 1
        else:
            print(f"⏭️  Skipped: {item} (not found)")
            skipped_count += 1
    
    print(f"\n📊 Cleanup Summary:")
    print(f"   Removed: {removed_count} items")
    print(f"   Skipped: {skipped_count} items")
    
    # Show remaining files
    print(f"\n📁 Remaining Project Files:")
    remaining_files = [f for f in os.listdir('.') if os.path.isfile(f)]
    remaining_dirs = [d for d in os.listdir('.') if os.path.isdir(d)]
    
    for file in sorted(remaining_files):
        print(f"   📄 {file}")
    
    for dir in sorted(remaining_dirs):
        print(f"   📁 {dir}/")
    
    print(f"\n🎉 Project cleanup completed!")
    print(f"   Core files preserved: hybrid_ocr.py, doctr_ocr.py, tesseract_only.py")
    print(f"   Documentation preserved: README.md, HYBRID_OCR_README.md")
    print(f"   Configuration preserved: requirements.txt, setup.py")

def show_cleanup_options():
    """Show different cleanup options"""
    print("\n🔧 Cleanup Options:")
    print("1. Full cleanup (recommended)")
    print("2. Keep test images")
    print("3. Keep documentation guides")
    print("4. Keep test scripts")
    print("5. Custom cleanup")

def custom_cleanup():
    """Allow user to choose what to remove"""
    print("\n🎯 Custom Cleanup")
    print("Choose what to remove:")
    
    options = {
        "1": ("__pycache__", "Python cache"),
        "2": ("english para.jpg", "Test image"),
        "3": ("hindicheck.png", "Test image"),
        "4": ("hindipara.png", "Test image"),
        "5": ("sample_mixed_document.txt", "Sample document"),
        "6": ("HINDI_OCR_GUIDE.md", "Hindi guide"),
        "7": ("MIXED_LANGUAGE_GUIDE.md", "Mixed language guide"),
        "8": ("TESSERACT_ONLY_GUIDE.md", "Tesseract guide"),
        "9": ("test_hybrid_ocr.py", "Test script"),
        "10": ("test_mixed_language.py", "Test script"),
        "11": ("test_ocr.py", "Test script"),
        "12": ("hybrid_ocr_results", "Output directory"),
    }
    
    print("\nAvailable options:")
    for key, (item, desc) in options.items():
        status = "✅" if os.path.exists(item) else "❌"
        print(f"  {key}. {status} {item} - {desc}")
    
    print("\nEnter numbers separated by commas (e.g., 1,2,3) or 'all' for full cleanup:")
    choice = input("Choice: ").strip()
    
    if choice.lower() == 'all':
        cleanup_project()
        return
    
    try:
        selected = [options[num.strip()] for num in choice.split(',') if num.strip() in options]
        
        for item, desc in selected:
            if os.path.exists(item):
                try:
                    if os.path.isdir(item):
                        shutil.rmtree(item)
                        print(f"✅ Removed: {item}")
                    else:
                        os.remove(item)
                        print(f"✅ Removed: {item}")
                except Exception as e:
                    print(f"❌ Failed to remove {item}: {e}")
            else:
                print(f"⏭️  Skipped: {item} (not found)")
                
    except Exception as e:
        print(f"❌ Invalid selection: {e}")

def main():
    """Main cleanup function"""
    print("DocTR OCR Project Cleanup Tool")
    print("=" * 40)
    
    show_cleanup_options()
    
    choice = input("\nEnter your choice (1-5): ").strip()
    
    if choice == "1":
        cleanup_project()
    elif choice == "2":
        # Keep test images
        print("Keeping test images...")
        # Remove everything except test images
        pass
    elif choice == "3":
        # Keep documentation
        print("Keeping documentation guides...")
        # Remove everything except documentation
        pass
    elif choice == "4":
        # Keep test scripts
        print("Keeping test scripts...")
        # Remove everything except test scripts
        pass
    elif choice == "5":
        custom_cleanup()
    else:
        print("Invalid choice. Running full cleanup...")
        cleanup_project()

if __name__ == "__main__":
    main()
