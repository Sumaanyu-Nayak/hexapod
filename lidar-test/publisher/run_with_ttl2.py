#!/usr/bin/env python3
"""
Quick test wrapper to run main with explicit LCM URL.
"""
import sys
import os

# Set environment variable for LCM
os.environ['LCM_DEFAULT_URL'] = 'udpm://239.255.76.67:7667?ttl=2'

# Import and run main
sys.path.insert(0, os.path.dirname(__file__))
from src.main import main

if __name__ == '__main__':
    main()
