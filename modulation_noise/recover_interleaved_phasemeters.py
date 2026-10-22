"""Recover two phasemeter recordings whose channel fields were interleaved."""
from pathlib import Path
import argparse
import json
import re

import numpy as np


def header_value(header, channel):
    match = re.search(
        rf"^#\s*%\s*Input {channel} .*?set frequency\s+([0-9. ]+)\s*MHz",
        header,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if not match:
        raise ValueError(f"Could not find input {channel} set frequency in header")
    return float(match.group(1).replace(" ", "")) * 1e6


def clustered_roles(values, tolerance=1e3):
    """Map the three ordered beat frequencies to LSB, carrier and USB."""
    centers = []
    for value in sorted(values):
        if not centers or abs(value - centers[-1]) > tolerance:
            centers.append(float(value))
        else:
            centers[-1] = (centers[-1] + float(value)) / 2
    if len(centers) != 3:
        raise ValueError(
            "Expected three distinct tone setpoints to infer LSB/carrier/USB; "
            f"found {centers}"
        )
    names = ("LSB", "carrier", "USB")
    return lambda value: names[int(np.argmin(np.abs(np.asarray(centers) - value)))]


def recover(source, overwrite=False):
    source = Path(source).resolve()
    header_path = source.with_suffix(".txt")
    header = header_path.read_text(encoding="utf-8")
    data = np.load(source, mmap_mode="r", allow_pickle=False)
    required = ("Time (s)", "Input A Set Frequency (Hz)",
                "Input B Set Frequency (Hz)")
    missing = [field for field in required if field not in data.dtype.names]
    if missing:
        raise ValueError(f"Missing fields: {missing}")

    a_values = np.unique(data["Input A Set Frequency (Hz)"])
    b_values = np.unique(data["Input B Set Frequency (Hz)"])
    if len(a_values) != 2 or len(b_values) != 2:
        raise ValueError(
            "Recovery expects exactly two set frequencies in each input; "
            f"found A={a_values}, B={b_values}"
        )
    header_a = header_value(header, "A")
    header_b = header_value(header, "B")
    primary_a = float(a_values[np.argmin(abs(a_values - header_a))])
    primary_b = float(b_values[np.argmin(abs(b_values - header_b))])
    secondary_a = float(a_values[a_values != primary_a][0])
    secondary_b = float(b_values[b_values != primary_b][0])
    pairs = ((primary_a, primary_b, "header stream"),
             (secondary_a, secondary_b, "additional stream"))

    role_for = clustered_roles([*a_values, *b_values])
    time_step = float(np.median(np.diff(data["Time (s)"])))
    rate_match = re.search(r"Acquisition rate:\s*([0-9.eE+-]+)\s*Hz", header)
    if rate_match:
        header_step = 1 / float(rate_match.group(1))
        if not np.isclose(time_step, header_step, rtol=1e-6):
            raise ValueError("Header acquisition rate disagrees with the stored row spacing")
        time_step = header_step
    acquired_match = re.search(
        r"^#\s*%\s*Acquired\s+(.+)$", header, flags=re.MULTILINE)
    if not acquired_match:
        raise ValueError("No acquisition timestamp found in source header")
    acquired = acquired_match.group(1).strip()

    outputs = []
    stream_reports = []
    a_set = data["Input A Set Frequency (Hz)"]
    b_set = data["Input B Set Frequency (Hz)"]
    for a_value, b_value, origin in pairs:
        a_mask = a_set == a_value
        b_mask = b_set == b_value
        a_count, b_count = int(a_mask.sum()), int(b_mask.sum())
        if a_count != b_count:
            raise ValueError(
                f"Cannot pair {origin}: input A has {a_count} samples and "
                f"input B has {b_count} samples"
            )
        role_a, role_b = role_for(a_value), role_for(b_value)
        suffix = f"recovered_{role_a}_{role_b}"
        output = source.with_name(f"{source.stem}_{suffix}.npy")
        if output.exists() and not overwrite:
            raise FileExistsError(f"Output already exists: {output}")

        recovered = np.empty(a_count, dtype=data.dtype)
        recovered["Time (s)"] = np.arange(a_count) * time_step
        for field in data.dtype.names:
            if field == "Time (s)":
                continue
            if field.startswith("Input A "):
                recovered[field] = data[field][a_mask]
            elif field.startswith("Input B "):
                recovered[field] = data[field][b_mask]
            else:
                raise ValueError(f"Do not know how to recover field: {field}")
        np.save(output, recovered)
        del recovered

        columns = ", ".join(data.dtype.names)
        output.with_suffix(".txt").write_text(
            "# % Recovered interleaved Moku:Pro Phasemeter stream\n"
            f"# % Source file: {source.name}; {origin}\n"
            f"# % Input A set frequency {a_value / 1e6:.12f} MHz\n"
            f"# % Input B set frequency {b_value / 1e6:.12f} MHz\n"
            f"# % Acquisition rate: {1 / time_step:.12g} Hz\n"
            "# % Time reconstructed from sample order because the combined "
            "file advanced time once per interleaved row\n"
            f"# % Acquired {acquired}\n"
            f"# % {role_a},{role_b}\n"
            f"# % {columns}\n",
            encoding="utf-8",
        )
        outputs.append(output)
        stream_reports.append({
            "output": str(output),
            "origin": origin,
            "samples": a_count,
            "duration_seconds": (a_count - 1) * time_step,
            "input_A": {"set_frequency_Hz": a_value, "role": role_a},
            "input_B": {"set_frequency_Hz": b_value, "role": role_b},
        })

    report = {
        "source": str(source),
        "method": (
            "Each input channel was separated independently by its recorded set "
            "frequency. The nth recovered A and B samples were paired, and each "
            "stream received a uniform time axis at the header acquisition rate."
        ),
        "source_rows": len(data),
        "sample_rate_Hz": 1 / time_step,
        "streams": stream_reports,
    }
    report_path = source.with_name(source.stem + "_interleaving_recovery.json")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    recover(args.source, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
