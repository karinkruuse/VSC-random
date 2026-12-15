"""Use the shared beat-note annotation helper from DL Baseline."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / 'DL Baseline' / 'plot_frequency_labels.py'
_spec = spec_from_file_location('_shared_plot_frequency_labels', _path)
_module = module_from_spec(_spec)
_spec.loader.exec_module(_module)
annotate_beat_notes = _module.annotate_beat_notes
