"""FTIR spectroscopy extractor — see spectro_common.py for the actual work."""

from spectro_common import SpectroBaseMethod


class SpectroFTIRMethod(SpectroBaseMethod):
    """FTIR spectroscopy data extractor."""

    DISPLAY_NAME = "Spectro FTIR"
    OUTPUT_SUFFIX = "ftir"
