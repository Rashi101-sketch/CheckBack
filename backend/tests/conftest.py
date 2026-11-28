import os
import sys
import tempfile
from pathlib import Path

# Isolated database, and a port nothing listens on (so loss events take the direct path).
os.environ["CHECKBACK_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["PORT"] = "59999"
os.environ["TELSTRA_MODE"] = "mock"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
