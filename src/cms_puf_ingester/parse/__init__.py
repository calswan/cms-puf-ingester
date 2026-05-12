"""Parser registry. `REGISTRY` maps canonical PUF name -> PufParser."""

from .base import PufParser, parse_to_lazyframe
from .specs import REGISTRY

__all__ = ["PufParser", "REGISTRY", "parse_to_lazyframe"]
