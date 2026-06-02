#!/usr/bin/env python3
"""
Debug test script to verify Graphiti service file structure
"""

import os
import sys

def test_file_structure():
    """Test that all required files exist"""
    print("Testing Graphiti service file structure...")
    print(f"Current working directory: {os.getcwd()}")
    
    # List all files in current directory
    print("Files in current directory:")
    for file in os.listdir('.'):
        print(f"  {file}")
    
    required_files = [
        "main.py",
        "mcp_server.py", 
        "requirements.txt",
        "simple_test.py"
    ]
    
    print(f"Looking for required files: {required_files}")
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
            print(f"  MISSING: {file}")
        else:
            print(f"  FOUND: {file}")
    
    if missing_files:
        print(f"[FAILURE] Missing files: {missing_files}")
        return False
    else:
        print("[SUCCESS] All required files present")
        return True

if __name__ == "__main__":
    test_file_structure()