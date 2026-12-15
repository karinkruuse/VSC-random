"""Synchronize the three-PM SC1 / four-input SC2 recording format.

Run: python "DL Baseline/sync_three_pm_four_input.py"

SC1 PM1: delayed / pilot; PM2: PD / LSB; PM3: LSB / pilot.
SC2 inputs 1..4: PD / delayed / LSB / pilot. These roles come from the
recording headers. Shared LSB and pilot align SC1's PMs. The shared PD
aligns the machines; delayed and pilot channels independently check it.
An early pilot off-to-on event is not assumed to exist.

Saves every measurement, all ten inputs, to a self-describing NPZ. Uses
constant offsets, cubic interpolation and the common overlap; no clock
drift or physical delay is fitted. Calls the plotting script afterward.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import detrend

from sync_two_mokus import (QUANTITIES, common_grid, estimate_shift,
                            load_record, save_aligned)


BASE = Path(__file__).resolve().parent
LABELS = ('SC1_1', 'SC1_2', 'SC1_3', 'SC2')
ROLES = {'SC1_1': {'A': 'delayed', 'B': 'pilot'},
         'SC1_2': {'A': 'PD', 'B': 'LSB'},
         'SC1_3': {'A': 'LSB', 'B': 'pilot'},
         'SC2': {'1': 'PD', '2': 'delayed', '3': 'LSB', '4': 'pilot'}}


def fit_phase_pair(reference, moving, ref_input, moving_input, max_shift=6.,
                   band=(.5, 15.), minimum_correlation=.95):
    dt = reference['dt']
    x = reference['data'][f'Input {ref_input} Phase (cyc)']
    y = moving['data'][f'Input {moving_input} Phase (cyc)']
    n = min(len(x), len(y))
    window = min(int(180 / dt), int(.46 * n))
    guard_s = min(30., .15 * window * dt)
    fits = []
    for start in np.linspace(0, n - window, 3).astype(int):
        stop = start + window
        fit = estimate_shift(detrend(x[start:stop]), detrend(y[start:stop]),
                             dt, max_shift, *band, guard_s=guard_s)
        fit['window_start_s'] = float(start * dt)
        fit['window_duration_s'] = float(window * dt)
        if fit['correlation'] < minimum_correlation:
            raise ValueError(f'Unreliable shared-phase alignment: {fit}')
        fits.append(fit)
    shifts = np.array([fit['shift_s'] for fit in fits])
    if np.ptp(shifts) > dt:
        raise ValueError(f'Window offsets vary by {np.ptp(shifts):.6g} s (> one sample); '
                         'investigate drift before applying a constant shift')
    full = estimate_shift(detrend(x[:n]), detrend(y[:n]), dt, max_shift, *band,
                          guard_s=min(30., .15 * n * dt))
    return dict(reference_file=reference['path'].name, moving_file=moving['path'].name,
                reference_input=ref_input, moving_input=moving_input, quantity='Phase (cyc)',
                band_Hz=list(band), method='Linearly detrended, bandpassed phase correlation; '
                'cubic fractional shift; median of three windows',
                shift_s=float(np.median(shifts)), spread_s=float(np.ptp(shifts)),
                windows=fits, full_record_check=full)


def pilot_status(record, channel):
    """Report whether the pilot is present from the beginning, without inventing an edge."""
    d = record['data']
    amplitude = np.hypot(d[f'Input {channel} I (V)'], d[f'Input {channel} Q (V)'])
    early = amplitude[:max(5, int(.2 / record['dt']))]
    plateau = float(np.median(amplitude))
    present = bool(np.median(early) > .5 * plateau and np.min(early) > .2 * plateau)
    return dict(input=channel, present_at_recording_start=present,
                first_0p2_s_amplitude_V=float(np.median(early)), median_amplitude_V=plateau)


def alignment_plot(path, fits, validations, offsets):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), constrained_layout=True)
    for label, fit in fits.items():
        axes[0].plot([w['window_start_s'] for w in fit['windows']],
                     [(w['shift_s'] - fit['shift_s']) * 1000 for w in fit['windows']],
                     'o-', label=f'{label}: {fit["shift_s"]:+.6f} s')
    axes[0].set(title='Offset stability: three windows per shared signal',
                xlabel='Local window start (s)', ylabel='Offset minus median (ms)')
    axes[0].grid(alpha=.25)
    axes[0].legend(fontsize=8)
    text = 'Start offsets relative to SC1 PM3\n\n'
    text += '\n'.join(f'{label}: {value:+.6f} s' for label, value in offsets.items())
    text += '\n\nIndependent checks of the SC2 start\n'
    text += '\n'.join(f'{label}: discrepancy {v["closure_error_s"] * 1000:+.3f} ms'
                      for label, v in validations.items())
    text += '\n\nPilot already on at start; shared PD sets machine offset.\n'
    text += 'Only constant offsets fitted; no clock-rate correction.'
    axes[1].axis('off')
    axes[1].text(.03, .95, text, va='top', fontsize=11, linespacing=1.6)
    fig.savefig(path, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data-dir', type=Path, default=BASE / 'data' / '2 PM tests')
    for label in LABELS:
        parser.add_argument('--' + label.lower().replace('_', '-'), type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--max-shift-s', type=float, default=6.)
    parser.add_argument('--asd-skip-start-s', type=float, default=5.,
                        help='Exclude first 5 s of common overlap from ASDs as a startup margin')
    parser.add_argument('--overwrite', action='store_true')
    parser.add_argument('--no-plots', action='store_true')
    args = parser.parse_args()
    if args.max_shift_s <= 0 or args.asd_skip_start_s < 0:
        parser.error('Require a positive shift range and nonnegative ASD exclusion')
    records = {}
    for label in LABELS:
        path = getattr(args, label.lower())
        if path is None:
            found = list(args.data_dir.glob(f'2PM_test_{label}_*.npy'))
            if len(found) != 1:
                parser.error(f'Expected one 2PM_test_{label}_*.npy; found {len(found)}. '
                             f'Specify --{label.lower().replace("_", "-")}.')
            path = found[0]
        print(f'Loading {label}: {path.name}', flush=True)
        records[label] = load_record(path)
        if set(records[label]['inputs']) != set(ROLES[label]):
            raise ValueError(f'{label}: unexpected inputs {records[label]["inputs"]}')
    if len({r['path'] for r in records.values()}) != 4:
        raise ValueError('Four distinct recordings are required')
    if not all(np.isclose(r['dt'], records['SC1_3']['dt'], rtol=1e-9) for r in records.values()):
        raise ValueError('Expected equal nominal sampling rates')
    acquired = {label: datetime.strptime(r['acquired'], '%Y-%m-%d T %H:%M:%S %z')
                for label, r in records.items()}
    run_id = acquired['SC1_3'].strftime('%Y%m%d_%H%M%S')
    output = (args.output or args.data_dir / f'synchronized_2pm_{run_id}.npz').resolve()
    if output.suffix.lower() != '.npz':
        parser.error('--output must end in .npz')
    plot_dir = BASE / 'plots' / '2 PM tests' / run_id
    alignment_path = plot_dir / (output.stem + '_alignment.png')
    if any(p.exists() for p in (output, alignment_path)) and not args.overwrite:
        parser.error('Outputs exist; use --overwrite to replace this run')
    edges = [('SC1 pilot', 'SC1_3', 'B', 'SC1_1', 'B'),
             ('SC1 LSB', 'SC1_3', 'A', 'SC1_2', 'B'),
             ('Inter-device PD', 'SC1_2', 'A', 'SC2', '1')]
    fits = {}
    for name, reference, a, moving, b in edges:
        fits[name] = fit_phase_pair(records[reference], records[moving], a, b, args.max_shift_s)
        fit = fits[name]
        print(f'{name}: shift {fit["shift_s"]:+.6f} s; spread {fit["spread_s"] * 1000:.3f} ms; '
              f'min correlation {min(w["correlation"] for w in fit["windows"]):.6f}', flush=True)
    offsets = dict(SC1_3=0., SC1_1=fits['SC1 pilot']['shift_s'], SC1_2=fits['SC1 LSB']['shift_s'])
    offsets['SC2'] = offsets['SC1_2'] + fits['Inter-device PD']['shift_s']
    validations = {}
    for role, reference, a, moving, b, minimum in (
            ('delayed', 'SC1_1', 'A', 'SC2', '2', .7),
            ('pilot', 'SC1_3', 'B', 'SC2', '4', .2)):
        check = fit_phase_pair(records[reference], records[moving], a, b,
                               args.max_shift_s, band=(2., 40.), minimum_correlation=minimum)
        closure = offsets[reference] + check['shift_s'] - offsets[moving]
        if abs(closure) > records[reference]['dt']:
            raise ValueError(f'{role}: independent synchronization disagrees by > one sample')
        check['closure_error_s'] = closure
        validations[role] = check
        print(f'Independent {role} check: {closure * 1000:+.3f} ms discrepancy', flush=True)
    for label in LABELS:
        expected = (acquired[label] - acquired['SC1_3']).total_seconds()
        if abs(expected - offsets[label]) > 5:
            raise ValueError(f'{label}: shift disagrees with header start by >5 seconds')
    pilots = {label: pilot_status(records[label], ch) for label, ch in
              (('SC1_1', 'B'), ('SC1_3', 'B'), ('SC2', '4'))}
    if not all(p['present_at_recording_start'] for p in pilots.values()):
        raise ValueError('Pilot was not already on in every file; inspect onset and choose an explicit settling cut')
    times = common_grid(records, offsets, reference_label='SC1_3')
    if times[-1] - times[0] - args.asd_skip_start_s < 60:
        raise ValueError('Less than 60 seconds remain for the ASDs')
    channel_metadata = {}
    colors = dict(SC1_1='#0072B2', SC1_2='#009E73', SC1_3='#7A49A5', SC2='#D55E00')
    for label, record in records.items():
        for ch, role in ROLES[label].items():
            key = f'{label}_{ch}'
            display = label.replace('SC1_', 'SC1 PM') + f' / {ch}'
            channel_metadata[key] = dict(record=label, input=ch, role=role, label=display,
                                          color=colors[label], linestyle='--' if label == 'SC1_3' else '-')
    groups = [dict(title=title, channels=[key for key, info in channel_metadata.items() if info['role'] == role])
              for role, title in [('PD', 'PD signal (~14.5 MHz)'), ('delayed', 'Delayed signal (~14.5 MHz)'),
                                  ('LSB', 'LSB (~13.5 MHz)'), ('pilot', 'Pilot tone (~41 MHz)')]]
    source_info = {label: dict(path=str(r['path']), samples=len(r['data']), inputs=list(r['inputs']),
                               acquired=r['acquired'], clock=r['clock'], header=r['header'],
                               stored_time_start_s=float(r['data']['Time (s)'][0]), dt_s=r['dt'],
                               start_offset_relative_to_reference_s=offsets[label]) for label, r in records.items()}
    metadata = dict(schema_version=2, run_id=run_id, sources=source_info,
                    reference_record='SC1_3', fits=fits, independent_checks=validations,
                    channels=channel_metadata, plot_groups=groups,
                    offset_convention='Reference elapsed time = source elapsed time + start offset',
                    pilot_status=pilots, pilot_note='Pilot is already on in every file; no turn-on jump is present. '
                    'Machine alignment uses shared PD phase fluctuations, corroborated by delayed and pilot channels.',
                    asd_skip_start_s=args.asd_skip_start_s,
                    asd_exclusion_note='First common seconds excluded as a startup margin, not an observed pilot-jump removal.',
                    limitations='Constant offsets only. No clock-rate or physical-delay correction. '
                    'SC1 delayed and PD are different physical signals and are never directly equated for synchronization.',
                    output=dict(samples=len(times), dt_s=records['SC1_3']['dt'],
                                start_relative_to_reference_s=float(times[0]),
                                end_relative_to_reference_s=float(times[-1]), duration_s=float(times[-1] - times[0]),
                                time_zero='First common sample across all ten inputs',
                                interpolation='Cubic measured quantities; nearest set frequencies; no extrapolation',
                                phase_processing='Original phase zeros and ramps preserved',
                                keys=['time_s'] + [f'{label}_{ch}_{suffix}' for label, r in records.items()
                                                  for ch in r['inputs'] for suffix in QUANTITIES.values()]))
    output.parent.mkdir(parents=True, exist_ok=True)
    plot_dir.mkdir(parents=True, exist_ok=True)
    alignment_plot(alignment_path, fits, validations, offsets)
    save_aligned(output, records, offsets, times, metadata, compress=True)
    print(f'Saved {output}\nCommon overlap: {times[-1] - times[0]:.3f} s; {len(times):,} samples', flush=True)
    if not args.no_plots:
        subprocess.run([sys.executable, str(BASE / 'plot_two_moku_timeseries_asd.py'),
                        str(output), '--output-dir', str(plot_dir)], check=True)


if __name__ == '__main__':
    main()
