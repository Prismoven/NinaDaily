"""Generate a local NinaDaily report."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from nina_daily.runner import run

if __name__ == "__main__":
    sys.exit(run(ROOT))
