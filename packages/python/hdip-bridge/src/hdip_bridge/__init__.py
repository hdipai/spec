"""HDIP Bridge: the reference app for HDIP (High Density Instruction Protocol).

This early release only exposes the HDIP line reader. The full app is coming. https://hdip.ai
"""
from hdip import parse, write, render

__all__ = ["parse", "write", "render"]
__version__ = "0.0.1"
