"""Launch the Experiment 001 settings editor from the repository root."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from experiment_001.configuration_gui import main

if __name__ == "__main__":
    main()
