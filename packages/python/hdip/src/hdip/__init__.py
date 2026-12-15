"""HDIP: High Density Instruction Protocol. Reference reader for HDIP 0.1 instruction lines.

Spec and docs: https://hdip.ai
"""
from .line import Instruction, ParseError, parse, write, render

__all__ = ["Instruction", "ParseError", "parse", "write", "render"]
__version__ = "0.1.0a1"
