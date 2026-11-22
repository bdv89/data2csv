"""UV-Visible spectroscopy extractor — see spectro_common.py for the actual work."""

from spectro_common import SpectroBaseMethod


class SpectroUVVisibleMethod(SpectroBaseMethod):
    """UV-Visible spectroscopy data extractor."""

    DISPLAY_NAME = "Spectro UV-Visible"
    OUTPUT_SUFFIX = "uvv"
