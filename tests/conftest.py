import sys
from pathlib import Path

# Ensure tests can import top-level project modules when pytest is launched
# from either the repository root or the tests directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
