#!/usr/bin/env python3
"""Consistency checks that need no game files: the translation data is well-formed and the tests pass."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', os.path.join(HERE, '..', 'tests')])
print('ok' if r.returncode == 0 else 'tests failed')
sys.exit(r.returncode)
