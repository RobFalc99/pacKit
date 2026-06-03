"""PackIt entry point. Launch GUI when no arguments, otherwise CLI."""

import sys
import os


def _fix_path():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)


_fix_path()

from cli import main

if __name__ == "__main__":
    main()
