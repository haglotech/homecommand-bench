"""Plattform climate des Testhauses."""
from .entities import make_setup

async_setup_platform = make_setup("climate")
