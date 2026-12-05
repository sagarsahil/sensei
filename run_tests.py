#!/usr/bin/env python3
"""Run the Sensei test suite (stdlib unittest, no extra deps).

Usage:
  python3 run_tests.py
  python3 run_tests.py -v
"""
import sys
import unittest


def main():
    verbose = 2 if "-v" in sys.argv or "--verbose" in sys.argv else 1
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=verbose).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
