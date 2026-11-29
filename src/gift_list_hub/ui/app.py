"""Legacy Streamlit entry path for Streamlit Cloud (forwards to gift_manager)."""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from gift_manager.ui.app import main  # noqa: E402

main()
