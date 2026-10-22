"""Plot two or three raw phasemeter recordings against acquisition clock time."""
from pathlib import Path
from datetime import datetime
import argparse
import re

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import detrend


PHASE_COUNTER_PERIOD_CYCLES = 2**22


def is_recovered_interleaving_source(path):
    """Return whether a combined raw file has already been split into streams."""
    path = Path(path)
    return path.with_name(path.stem + "_interleaving_recovery.json").is_file()


def recording_role_pair(path):
    """Return acquisition time and the roles of inputs A and B."""
    path = Path(path).resolve()
    header = path.with_suffix(".txt").read_text(encoding="utf-8")
    match = re.search(
        r"Acquired\s+(\d{4}-\d{2}-\d{2})\s+T\s+(\d{2}:\d{2}:\d{2})\s+([+-]\d{4})",
        header,
    )
    if not match:
        raise ValueError(f"No acquisition timestamp found in {path.with_suffix('.txt')}")
    acquired = datetime.strptime(" ".join(match.groups()), "%Y-%m-%d %H:%M:%S %z")
    role_match = re.search(
        r"^#\s*%\s*(carrier|LSB|USB)\s*,\s*(carrier|LSB|USB)(?:\s*,.*)?$",
        header,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if not role_match:
        raise ValueError(f"No two-channel carrier/LSB/USB role label found in {path.with_suffix('.txt')}")
    normalize = {"carrier": "carrier", "lsb": "LSB", "usb": "USB"}
    roles = tuple(normalize[value.lower()] for value in role_match.groups())
    if roles[0] == roles[1]:
        raise ValueError(f"Duplicate channel roles in {path.with_suffix('.txt')}: {roles}")
    return acquired, roles


def recording_metadata(path):
    """Return metadata for the legacy carrier/USB or LSB/USB layout."""
    acquired, roles = recording_role_pair(path)
    if roles == ("carrier", "USB"):
        role = "carrier"
    elif roles == ("LSB", "USB"):
        role = "lsb"
    else:
        raise ValueError(
            f"Expected carrier,USB or LSB,USB in {Path(path).with_suffix('.txt')}; "
            f"found {roles[0]},{roles[1]}"
        )
    return acquired, role


def shared_two_pm_role(first_roles, second_roles):
    """Return the one tone shared by a valid two-PM three-signal pair."""
    first_roles, second_roles = set(first_roles), set(second_roles)
    shared = first_roles & second_roles
    if (first_roles | second_roles) != {"carrier", "LSB", "USB"} or len(shared) != 1:
        return None
    return next(iter(shared))


def order_two_pm_pair(first, second):
    """Put the preferred synchronization reference first."""
    priority = {
        frozenset(("LSB", "USB")): 0,
        frozenset(("carrier", "LSB")): 1,
        frozenset(("carrier", "USB")): 2,
    }
    return tuple(sorted((first, second), key=lambda item: priority[frozenset(item[2])]))


def discover_measurements(search_dir, maximum_start_difference=10):
    """Find supported two- and three-phasemeter measurement sets."""
    search_dir = Path(search_dir).resolve()
    if not search_dir.is_dir():
        raise ValueError(f"Search directory does not exist: {search_dir}")
    candidates = []
    for path in search_dir.rglob("*.npy"):
        if (path.stem.endswith("_synced") or
                is_recovered_interleaving_source(path) or
                not path.with_suffix(".txt").is_file()):
            continue
        try:
            acquired, roles = recording_role_pair(path)
        except (OSError, UnicodeError, ValueError):
            continue
        candidates.append((path.resolve(), acquired, roles))

    measurements = []
    used = set()
    required_three = {
        frozenset(("carrier", "LSB")),
        frozenset(("LSB", "USB")),
        frozenset(("carrier", "USB")),
    }
    parents = sorted({path.parent for path, _, _ in candidates})
    for parent in parents:
        local = [item for item in candidates if item[0].parent == parent]
        carrier_lsb = [item for item in local
                       if frozenset(item[2]) == frozenset(("carrier", "LSB"))]
        for anchor in sorted(carrier_lsb, key=lambda item: item[1]):
            if anchor[0] in used:
                continue
            choices = []
            for lsb_usb in local:
                if (lsb_usb[0] in used or
                        frozenset(lsb_usb[2]) != frozenset(("LSB", "USB"))):
                    continue
                for carrier_usb in local:
                    if (carrier_usb[0] in used or
                            frozenset(carrier_usb[2]) != frozenset(("carrier", "USB"))):
                        continue
                    group = (anchor, lsb_usb, carrier_usb)
                    role_sets = {frozenset(item[2]) for item in group}
                    times = [item[1] for item in group]
                    span = (max(times) - min(times)).total_seconds()
                    if role_sets == required_three and span <= maximum_start_difference:
                        choices.append((span, group))
            if choices:
                _, group = min(choices, key=lambda item: item[0])
                paths = tuple(item[0] for item in group)
                used.update(paths)
                measurements.append((paths, min(item[1] for item in group), "three-PM"))

    # A two-PM set may share any one of the three tones. The older layout
    # shared USB; newer measurements duplicate the carrier on both PMs.
    for parent in parents:
        remaining = [item for item in candidates
                     if item[0].parent == parent and item[0] not in used]
        while True:
            choices = []
            for index, first in enumerate(remaining):
                for second in remaining[index + 1:]:
                    if first[1].utcoffset() != second[1].utcoffset():
                        continue
                    shared_role = shared_two_pm_role(first[2], second[2])
                    if shared_role is None:
                        continue
                    span = abs((second[1] - first[1]).total_seconds())
                    if span <= maximum_start_difference:
                        choices.append((span, min(first[1], second[1]),
                                        shared_role, first, second))
            if not choices:
                break
            _, acquired, shared_role, first, second = min(
                choices, key=lambda item: (item[0], item[1]))
            reference, moving = order_two_pm_pair(first, second)
            paths = (reference[0], moving[0])
            measurements.append(
                (paths, acquired, f"two-PM, shared {shared_role}"))
            used.update(paths)
            remaining = [item for item in remaining if item[0] not in paths]
    return sorted(measurements, key=lambda item: item[1], reverse=True)


def choose_measurement(search_dir):
    """Show a menu containing both supported two- and three-PM sets."""
    measurements = discover_measurements(search_dir)
    if not measurements:
        raise ValueError(
            f"No usable phasemeter measurement sets found under {Path(search_dir).resolve()}"
        )
    root = Path(search_dir).resolve()
    print(f"Phasemeter measurements under {root}:")
    for number, (paths, acquired, kind) in enumerate(measurements, start=1):
        location = paths[0].parent.relative_to(root)
        print(f"  [{number}] {acquired.strftime('%Y-%m-%d %H:%M:%S %z')}  "
              f"{location}  ({kind})")
        for path in paths:
            _, roles = recording_role_pair(path)
            print(f"      {roles[0]}/{roles[1]}: {path.name}")
    while True:
        try:
            choice = input(f"Select measurement [1-{len(measurements)}]: ").strip()
        except EOFError as error:
            raise SystemExit("No selection received") from error
        try:
            selected = int(choice)
        except ValueError:
            selected = 0
        if 1 <= selected <= len(measurements):
            return measurements[selected - 1][0]
        print(f"Enter a number from 1 to {len(measurements)}.")


def discover_pairs(search_dir, maximum_start_difference=10):
    """Find any supported two-PM three-signal sets acquired together."""
    measurements = discover_measurements(search_dir, maximum_start_difference)
    return [(paths[0], paths[1], acquired) for paths, acquired, _ in measurements
            if len(paths) == 2]


def choose_pair(search_dir):
    pairs = discover_pairs(search_dir)
    if not pairs:
        raise ValueError(
            f"No usable two-phasemeter pairs found under {Path(search_dir).resolve()}\n"
            "Each raw NPY needs a same-name TXT containing an acquisition time and "
            "a carrier,USB or LSB,USB role line."
        )
    root = Path(search_dir).resolve()
    print(f"Two-phasemeter measurements under {root}:")
    for number, (carrier, lower, acquired) in enumerate(pairs, start=1):
        location = carrier.parent.relative_to(root)
        print(f"  [{number}] {acquired.strftime('%Y-%m-%d %H:%M:%S %z')}  {location}")
        for path in (carrier, lower):
            _, roles = recording_role_pair(path)
            print(f"      {roles[0]}/{roles[1]}: {path.name}")
    while True:
        try:
            choice = input(f"Select measurement [1-{len(pairs)}]: ").strip()
        except EOFError as error:
            raise SystemExit("No selection received") from error
        try:
            selected = int(choice)
        except ValueError:
            selected = 0
        if 1 <= selected <= len(pairs):
            return pairs[selected - 1][:2]
        print(f"Enter a number from 1 to {len(pairs)}.")


def unwrap_phase_counter(phase, frequency_residual, seconds):
    """Remove the Moku phase-counter rollover before detrending.

    Samples whose circular phase average is corrupted while crossing the counter
    boundary are advanced using the simultaneously measured frequency residual.
    """
    dt = np.diff(seconds)
    expected_step = (frequency_residual[:-1] + frequency_residual[1:]) * dt / 2
    measured_step = np.diff(phase)
    measured_step -= np.rint(
        (measured_step - expected_step) / PHASE_COUNTER_PERIOD_CYCLES
    ) * PHASE_COUNTER_PERIOD_CYCLES
    corrupt = np.abs(measured_step - expected_step) > PHASE_COUNTER_PERIOD_CYCLES / 64
    measured_step[corrupt] = expected_step[corrupt]
    unwrapped = np.empty_like(phase, dtype=float)
    unwrapped[0] = phase[0]
    unwrapped[1:] = phase[0] + np.cumsum(measured_step)
    return unwrapped


def load_recording(path, include_phase=False):
    path = Path(path).resolve()
    acquired, roles = recording_role_pair(path)
    data = np.load(path, allow_pickle=False)
    seconds = np.asarray(data["Time (s)"])
    if not np.all(np.isfinite(seconds)) or not np.all(np.diff(seconds) > 0):
        raise ValueError(f"Invalid time data in {path}")
    clock_time = mdates.date2num(acquired) + seconds / 86400.0
    frequency_residuals = {}
    detrended_phases = {} if include_phase else None
    for channel in ("A", "B"):
        frequency = np.asarray(data[f"Input {channel} Frequency (Hz)"])
        set_frequency = np.asarray(data[f"Input {channel} Set Frequency (Hz)"])
        if not all(np.all(np.isfinite(values))
                   for values in (frequency, set_frequency)):
            raise ValueError(f"Non-finite input-{channel} data in {path}")
        frequency_residuals[channel] = frequency - set_frequency
        if include_phase:
            phase = np.asarray(data[f"Input {channel} Phase (cyc)"])
            if not np.all(np.isfinite(phase)):
                raise ValueError(f"Non-finite input-{channel} phase data in {path}")
            unwrapped_phase = unwrap_phase_counter(
                phase, frequency_residuals[channel], seconds)
            detrended_phases[channel] = detrend(unwrapped_phase, type="linear")
    return acquired, clock_time, frequency_residuals, detrended_phases, roles


def save_timeseries(rows, acquired, zoom_seconds, ylabel,
                    title, processing_note, output):
    all_times = [clock_time for _, traces in rows
                 for clock_time, _, _, _ in traces]
    start = min(clock_time[0] for clock_time in all_times)
    end = max(clock_time[-1] for clock_time in all_times)
    zoom_start = max(start, end - zoom_seconds / 86400)
    timezone = acquired[0].tzinfo

    fig, axes = plt.subplots(3, 2, figsize=(14, 9), sharex="col")
    for row, (row_title, traces) in enumerate(rows):
        for column in range(2):
            ax = axes[row, column]
            for clock_time, values, label, color in traces:
                if column == 1:
                    visible = clock_time >= zoom_start
                    plot_time, plot_values = clock_time[visible], values[visible]
                else:
                    plot_time, plot_values = clock_time, values
                ax.plot(plot_time, plot_values, "-", linewidth=.45,
                        color=color, label=label, rasterized=True)
            ax.set_title(row_title, fontsize=10)
            ax.set_ylabel(ylabel)
            ax.grid(True, alpha=.25)
            if len(traces) > 1:
                ax.legend(fontsize=8)
        axes[row, 0].set_xlim(start, end)
        axes[row, 1].set_xlim(zoom_start, end)
    formatter = mdates.DateFormatter("%H:%M:%S", tz=timezone)
    for ax in axes.flat:
        ax.xaxis.set_major_formatter(formatter)
        ax.tick_params(axis="x", rotation=25)
    axes[0, 0].set_title(rows[0][0] + " — full recording", fontsize=10)
    axes[0, 1].set_title(rows[0][0] + f" — final {zoom_seconds:g} s", fontsize=10)
    def date_to_elapsed(value):
        return (np.asarray(value) - start) * 86400

    def elapsed_to_date(value):
        return start + np.asarray(value) / 86400

    for ax in axes[0]:
        elapsed_axis = ax.secondary_xaxis(
            "top", functions=(date_to_elapsed, elapsed_to_date))
        elapsed_axis.set_xlabel("Elapsed time from first acquisition (s)", fontsize=9)
        elapsed_axis.tick_params(axis="x", labelsize=8)
    for ax in axes[-1]:
        ax.set_xlabel(f"Local time ({acquired[0].strftime('%z')})")
    fig.suptitle(
        f"{title}\n"
        + "; ".join(f"PM{index} acquired {timestamp.isoformat()}"
                    for index, timestamp in enumerate(acquired, start=1))
        + "\n"
        f"{processing_note}",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, .91))
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=200)
    plt.close(fig)
    print(f"Saved: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "recordings", nargs="*", type=Path,
        help="Two or three raw phasemeter NPY files; omit for the selection menu",
    )
    parser.add_argument(
        "--search-dir", type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Directory searched recursively in interactive mode (default: modulation_noise/data)",
    )
    parser.add_argument(
        "--download", "--download-from-moku", type=int, choices=(0, 1),
        default=0, metavar="{0,1}",
        help=("After selecting a measurement, download its two or three logs "
              "again from their Mokus before plotting (default: 0)"),
    )
    parser.add_argument("--zoom-seconds", type=float, default=180,
                        help="Duration shown in the right column (default: 180 s)")
    parser.add_argument("--output", type=Path, help="Frequency-plot output path")
    parser.add_argument("--phase", action="store_true",
                        help="Also save the unwrapped, linearly detrended phase time series")
    parser.add_argument("--phase-output", type=Path, help="Phase-plot output path")
    args = parser.parse_args()

    if len(args.recordings) not in (0, 2, 3):
        parser.error("Supply two or three NPY files, or no files to use the menu")
    if args.phase_output and not args.phase:
        parser.error("--phase-output requires --phase")
    paths = tuple(path.resolve() for path in args.recordings)
    if not paths:
        paths = choose_measurement(args.search_dir)
    if args.download:
        from moku_download import download_selected_recordings
        download_selected_recordings(paths)

    loaded = [load_recording(path, include_phase=args.phase) for path in paths]
    acquired = [item[0] for item in loaded]
    if len({timestamp.utcoffset() for timestamp in acquired}) != 1:
        raise ValueError("Recordings use different UTC offsets")

    trace_colors = ("black", "#295f24", "#821770")

    def rows(value_index):
        output = []
        for role in ("carrier", "LSB", "USB"):
            traces = []
            for pm_index, item in enumerate(loaded, start=1):
                _, clock_time, frequency, phase, roles = item
                if role not in roles:
                    continue
                channel = "AB"[roles.index(role)]
                values = (frequency if value_index == "frequency" else phase)[channel]
                traces.append((clock_time, values,
                               f"PM{pm_index} input {channel}",
                               trace_colors[pm_index - 1]))
            if not traces:
                raise ValueError(f"Selected recordings contain no {role} channel")
            output.append(("Carrier" if role == "carrier" else role, traces))
        return output

    set_name = "three_pm" if len(paths) == 3 else "two_pm"
    frequency_output = args.output or paths[0].with_name(
        paths[0].stem + f"_{set_name}_absolute_timeseries.png")
    save_timeseries(
        rows("frequency"), acquired,
        args.zoom_seconds, "Frequency − setpoint (Hz)",
        f"{len(paths)}-phasemeter frequency time series",
        "no synchronization, detrending, or filtering", frequency_output,
    )
    if args.phase:
        if args.phase_output:
            phase_output = args.phase_output
        elif args.output:
            phase_output = args.output.with_name(
                args.output.stem + "_phase" + args.output.suffix)
        else:
            phase_output = paths[0].with_name(
                paths[0].stem + f"_{set_name}_absolute_phase_timeseries.png")
        save_timeseries(
            rows("phase"), acquired,
            args.zoom_seconds, "Linearly detrended phase (cycles)",
            f"{len(paths)}-phasemeter phase time series",
            "phase-counter unwrapping and linear detrending per trace; "
            "no synchronization or filtering", phase_output,
        )


if __name__ == "__main__":
    main()
