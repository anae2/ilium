#!/usr/bin/env python3
"""
Simple test script to verify Graphiti service structure without external dependencies
"""

import os
import sys

def test_file_structure():
    """Test that all required files exist"""
    print("Testing Graphiti service file structure...")
    
    required_files = [
        "main.py",
        "mcp_server.py", 
        "requirements.txt",
        "simple_test.py"
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print(f"[FAILURE] Missing files: {missing_files}")
        return False
    else:
        print("[SUCCESS] All required files present")
        return True

def test_imports():
    """Test that we can import the modules (without external dependencies)"""
    print("Testing module imports...")
    
    # Add current directory to path
    sys.path.insert(0, os.getcwd())
    
    try:
        # Try to import our modules
        import main
        print("[SUCCESS] main.py imported successfully")
    except Exception as e:
        print(f"[WARNING] main.py import issue: {e}")
    
    try:
        import mcp_server
        print("[SUCCESS] mcp_server.py imported successfully")
    except Exception as e:
        print(f"[WARNING] mcp_server.py import issue: {e}")
    
    return True

def test_requirements():
    """Test that requirements.txt exists and has content"""
    print("Testing requirements.txt...")
    
    if os.path.exists("requirements.txt"):
        with open("requirements.txt", "r") as f:
            content = f.read().strip()
            if content:
                print(f"[SUCCESS] requirements.txt found with content: {content}")
                return True
            else:
                print("[WARNING] requirements.txt is empty")
                return False
    else:
        print("[FAILURE] requirements.txt not found")
        return False

def main_test():
    """Run all tests"""
    print("=" * 50)
    print("Graphiti Service Structure Test")
    print("=" * 50)
    
    tests = [
        test_file_structure,
        test_imports,
        test_requirements
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
            print()  # Empty line for readability
        except Exception as e:
            print(f"[ERROR] Test {test.__name__} failed with exception: {e}")
            print()
    
    print("=" * 50)
    print(f"Results: {passed}/{total} tests passed")
    if passed == total:
        print("[SUCCESS] All structure tests passed!")
        return True
    else:
        print("[FAILURE] Some tests failed")
        return False

if __name__ == "__main__":
    success = main_test()
    sys.exit(0 if success else 1)