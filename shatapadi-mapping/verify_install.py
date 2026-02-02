#!/usr/bin/env python3
"""
Installation verification script for Shatapadi Mapping.
Checks that all dependencies and modules are properly installed.
"""

import sys
from pathlib import Path

def check_python_version():
    """Check Python version."""
    print("Checking Python version...", end=" ")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✓ {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"✗ {version.major}.{version.minor}.{version.micro} (need 3.8+)")
        return False

def check_module(module_name, package_name=None):
    """Check if a module can be imported."""
    if package_name is None:
        package_name = module_name
    
    print(f"Checking {package_name}...", end=" ")
    try:
        __import__(module_name)
        print("✓")
        return True
    except ImportError:
        print("✗ Not installed")
        return False

def check_optional_module(module_name, package_name=None):
    """Check optional module."""
    if package_name is None:
        package_name = module_name
    
    print(f"Checking {package_name} (optional)...", end=" ")
    try:
        __import__(module_name)
        print("✓")
        return True
    except ImportError:
        print("⚠ Not installed (optional)")
        return True  # Don't fail for optional

def check_project_structure():
    """Check project files exist."""
    print("\nChecking project structure...", end=" ")
    
    required_files = [
        "src/main.py",
        "src/gui_main.py",
        "src/lcm_listener.py",
        "src/map_builder.py",
        "src/renderer_2d.py",
        "src/renderer_3d.py",
        "src/simulated_lcm.py",
        "src/utils.py",
        "tests/test_map_builder.py",
        "tests/test_lcm_simulator.py",
        "tests/test_utils.py",
        "README.md",
        "requirements.txt"
    ]
    
    project_root = Path(__file__).parent
    missing = []
    
    for file in required_files:
        if not (project_root / file).exists():
            missing.append(file)
    
    if not missing:
        print("✓")
        return True
    else:
        print("✗")
        print("  Missing files:")
        for file in missing:
            print(f"    - {file}")
        return False

def main():
    """Run all checks."""
    print("=" * 60)
    print("Shatapadi Mapping - Installation Verification")
    print("=" * 60)
    print()
    
    checks = []
    
    # Python version
    checks.append(check_python_version())
    
    print("\nRequired dependencies:")
    checks.append(check_module("numpy"))
    checks.append(check_module("PySide6"))
    checks.append(check_module("pyqtgraph"))
    checks.append(check_module("OpenGL", "PyOpenGL"))
    checks.append(check_module("plyfile"))
    
    print("\nOptional dependencies:")
    check_optional_module("lcm")
    check_optional_module("pytest")
    check_optional_module("scipy")
    
    # Project structure
    checks.append(check_project_structure())
    
    # Summary
    print("\n" + "=" * 60)
    if all(checks):
        print("✓ All checks passed!")
        print("\nYou can now run the application:")
        print("  python src/main.py --simulate")
        print("\nOr run tests:")
        print("  pytest tests/ -v")
        print("=" * 60)
        return 0
    else:
        print("✗ Some checks failed.")
        print("\nPlease install missing dependencies:")
        print("  pip install -r requirements.txt")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
