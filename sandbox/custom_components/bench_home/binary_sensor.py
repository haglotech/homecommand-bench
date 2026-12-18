"""Plattform binary_sensor des Testhauses."""
from .entities import make_setup

async_setup_platform = make_setup("binary_sensor")
