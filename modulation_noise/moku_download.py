"""Download selected phasemeter recordings with the Moku command-line tool."""
from pathlib import Path
import subprocess


CARRIER_USB_MOKU_IP = "10.117.25.159"  # Replace with the carrier/USB Moku IP.
LSB_USB_MOKU_IP = "10.117.25.159"      # Replace with the LSB/USB Moku IP.
CARRIER_LSB_MOKU_IP = "10.117.25.159"  # Replace with the carrier/LSB Moku IP.


def download_moku_recording(npy_path, moku_ip):
    """Download and convert the native Moku log matching a local NPY name."""
    npy_path = Path(npy_path).resolve()
    li_path = npy_path.with_suffix(".li")
    if li_path.exists():
        li_path.unlink()
    print(f"Downloading {li_path.name} from Moku at {moku_ip} ...")
    try:
        subprocess.run(
            ["mokucli", "files", "download", moku_ip,
             "--name", li_path.name],
            cwd=npy_path.parent,
            check=True,
        )
        print(f"Converting {li_path.name} to NPY and TXT ...")
        subprocess.run(
            ["mokucli", "convert", str(li_path), "--format", "npy"],
            check=True,
        )
    except FileNotFoundError as error:
        raise RuntimeError(
            "mokucli was not found on PATH; install the Moku CLI first"
        ) from error
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Moku download or conversion failed for {li_path.name}"
        ) from error
    if not npy_path.is_file() or not npy_path.with_suffix(".txt").is_file():
        raise RuntimeError(
            f"Moku conversion did not create {npy_path.name} and its TXT header"
        )
    li_path.unlink(missing_ok=True)


def download_selected_recordings(files):
    """Refresh all recordings in a selected two- or three-PM set."""
    from plot_two_pm_absolute_time import recording_role_pair

    pair_to_ip = {
        frozenset(("carrier", "USB")): CARRIER_USB_MOKU_IP,
        frozenset(("LSB", "USB")): LSB_USB_MOKU_IP,
        frozenset(("carrier", "LSB")): CARRIER_LSB_MOKU_IP,
    }
    selected = []
    for path in map(Path, files):
        _, roles = recording_role_pair(path)
        pair = frozenset(roles)
        if pair not in pair_to_ip:
            raise ValueError(f"Unsupported Moku channel roles: {roles}")
        selected.append((path, pair_to_ip[pair]))
    placeholders = [ip for _, ip in selected if "XXX" in ip]
    if placeholders:
        raise ValueError(
            "Set the Moku IP constants in moku_download.py before using --download 1"
        )
    for path, moku_ip in selected:
        download_moku_recording(path, moku_ip)
