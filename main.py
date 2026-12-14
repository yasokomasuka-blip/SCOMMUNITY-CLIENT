#!/usr/bin/env python3
"""SCommunity Client giriş noktası."""

import sys
from pathlib import Path

# `python main.py` ile doğrudan çalıştırıldığında src/ paketini görünür yap.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from scommunity_client.cli import main

if __name__ == "__main__":
    main()
