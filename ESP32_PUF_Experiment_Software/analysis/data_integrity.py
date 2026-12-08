from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from datetime import datetime


# ============================================================
# Configuration
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = SOFTWARE_ROOT.parent

DATA_ROOT = PROJECT_ROOT / "data_v2"
RESULTS_ROOT = SOFTWARE_ROOT / "results" / "01_Data_Integrity"

EXPECTED_DEVICES = [f"device_{i:02d}" for i in range(1, 10)]

EXPECTED_READINGS = 1000

EXPECTED_A_SIZE = 80 * 1024       # 81,920 bytes
EXPECTED_C_SIZE = 16 * 1024       # 16,384 bytes
EXPECTED_TOTAL_SIZE = EXPECTED_A_SIZE + EXPECTED_C_SIZE

READING_PATTERN = re.compile(r"^reading_(\d{4})$")


# ============================================================
# Utility functions
# ============================================================

def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        f.write(text)


# ============================================================
# Reading validation
# ============================================================

def validate_reading(reading_dir: Path) -> dict:
    match = READING_PATTERN.match(reading_dir.name)

    if match:
        reading_number = int(match.group(1))
    else:
        reading_number = None

    a_file = reading_dir / "A.bin"
    c_file = reading_dir / "C.bin"
    metadata_file = reading_dir / "metadata.json"

    a_exists = a_file.is_file()
    c_exists = c_file.is_file()
    metadata_exists = metadata_file.is_file()

    a_size = a_file.stat().st_size if a_exists else 0
    c_size = c_file.stat().st_size if c_exists else 0

    metadata_valid = False
    metadata_error = ""

    if metadata_exists:
        try:
            with metadata_file.open("r", encoding="utf-8") as f:
                metadata = json.load(f)

            if not isinstance(metadata, dict):
                metadata_error = "metadata.json is not a JSON object"
            else:
                metadata_valid = True

        except Exception as exc:
            metadata_error = str(exc)
    else:
        metadata_error = "metadata.json missing"

    a_valid = a_exists and a_size == EXPECTED_A_SIZE
    c_valid = c_exists and c_size == EXPECTED_C_SIZE

    complete = (
        reading_number is not None
        and a_valid
        and c_valid
        and metadata_valid
    )

    errors = []

    if reading_number is None:
        errors.append("invalid_reading_directory_name")

    if not a_exists:
        errors.append("A.bin_missing")
    elif a_size != EXPECTED_A_SIZE:
        errors.append(f"A.bin_wrong_size_{a_size}")

    if not c_exists:
        errors.append("C.bin_missing")
    elif c_size != EXPECTED_C_SIZE:
        errors.append(f"C.bin_wrong_size_{c_size}")

    if not metadata_exists:
        errors.append("metadata.json_missing")
    elif not metadata_valid:
        errors.append("metadata.json_invalid")

    return {
        "reading": reading_dir.name,
        "reading_number": reading_number,
        "A_exists": a_exists,
        "A_size": a_size,
        "A_valid": a_valid,
        "C_exists": c_exists,
        "C_size": c_size,
        "C_valid": c_valid,
        "metadata_exists": metadata_exists,
        "metadata_valid": metadata_valid,
        "complete": complete,
        "errors": ";".join(errors),
    }


# ============================================================
# Device validation
# ============================================================

def validate_device(device_name: str) -> dict:
    device_dir = DATA_ROOT / device_name
    deep_sleep_dir = device_dir / "deep_sleep"

    result_dir = RESULTS_ROOT / device_name
    result_dir.mkdir(parents=True, exist_ok=True)

    rows = []

    if not device_dir.is_dir():
        summary = {
            "device": device_name,
            "status": "FAIL",
            "reason": "device_directory_missing",
            "expected_readings": EXPECTED_READINGS,
            "found_readings": 0,
            "valid_readings": 0,
            "invalid_readings": 0,
        }

        write_json(result_dir / "integrity_summary.json", summary)

        write_text(
            result_dir / "summary.md",
            f"# {device_name}\n\n"
            f"**Status:** FAIL\n\n"
            f"Device directory does not exist.\n"
        )

        return summary

    if not deep_sleep_dir.is_dir():
        summary = {
            "device": device_name,
            "status": "FAIL",
            "reason": "deep_sleep_directory_missing",
            "expected_readings": EXPECTED_READINGS,
            "found_readings": 0,
            "valid_readings": 0,
            "invalid_readings": 0,
        }

        write_json(result_dir / "integrity_summary.json", summary)

        write_text(
            result_dir / "summary.md",
            f"# {device_name}\n\n"
            f"**Status:** FAIL\n\n"
            f"`deep_sleep` directory does not exist.\n"
        )

        return summary

    reading_dirs = sorted(
        [
            p for p in deep_sleep_dir.iterdir()
            if p.is_dir() and READING_PATTERN.match(p.name)
        ],
        key=lambda p: int(READING_PATTERN.match(p.name).group(1))
    )

    for reading_dir in reading_dirs:
        rows.append(validate_reading(reading_dir))

    reading_numbers = [
        row["reading_number"]
        for row in rows
        if row["reading_number"] is not None
    ]

    duplicates = sorted(
        number
        for number in set(reading_numbers)
        if reading_numbers.count(number) > 1
    )

    expected_numbers = set(range(1, EXPECTED_READINGS + 1))
    actual_numbers = set(reading_numbers)

    missing_numbers = sorted(expected_numbers - actual_numbers)
    unexpected_numbers = sorted(actual_numbers - expected_numbers)

    valid_readings = sum(row["complete"] for row in rows)
    invalid_readings = len(rows) - valid_readings

    all_sizes_correct = all(
        row["A_valid"] and row["C_valid"]
        for row in rows
    )

    all_metadata_valid = all(
        row["metadata_valid"]
        for row in rows
    )

    count_correct = len(rows) == EXPECTED_READINGS

    numbering_correct = (
        not duplicates
        and not missing_numbers
        and not unexpected_numbers
    )

    device_pass = (
        count_correct
        and numbering_correct
        and valid_readings == EXPECTED_READINGS
        and all_sizes_correct
        and all_metadata_valid
    )

    status = "PASS" if device_pass else "FAIL"

    summary = {
        "device": device_name,
        "status": status,
        "expected_readings": EXPECTED_READINGS,
        "found_readings": len(rows),
        "valid_readings": valid_readings,
        "invalid_readings": invalid_readings,
        "count_correct": count_correct,
        "numbering_correct": numbering_correct,
        "missing_readings": missing_numbers,
        "unexpected_readings": unexpected_numbers,
        "duplicate_readings": duplicates,
        "all_A_sizes_correct": all_sizes_correct,
        "all_C_sizes_correct": all_sizes_correct,
        "all_metadata_valid": all_metadata_valid,
        "expected_A_size_bytes": EXPECTED_A_SIZE,
        "expected_C_size_bytes": EXPECTED_C_SIZE,
        "expected_total_size_bytes": EXPECTED_TOTAL_SIZE,
    }

    # Per-reading CSV
    write_csv(
        result_dir / "integrity_report.csv",
        rows,
        [
            "reading",
            "reading_number",
            "A_exists",
            "A_size",
            "A_valid",
            "C_exists",
            "C_size",
            "C_valid",
            "metadata_exists",
            "metadata_valid",
            "complete",
            "errors",
        ],
    )

    # Device JSON
    write_json(
        result_dir / "integrity_summary.json",
        summary
    )

    # Device Markdown report
    report = f"""# {device_name} — Data Integrity Report

## Result

**Status:** {status}

## Dataset

- Expected readings: {EXPECTED_READINGS}
- Found readings: {len(rows)}
- Valid readings: {valid_readings}
- Invalid readings: {invalid_readings}

## Binary Size Validation

- Expected A.bin size: {EXPECTED_A_SIZE:,} bytes
- Expected C.bin size: {EXPECTED_C_SIZE:,} bytes
- Expected combined size: {EXPECTED_TOTAL_SIZE:,} bytes

- All A.bin sizes correct: {all_sizes_correct}
- All C.bin sizes correct: {all_sizes_correct}

## Metadata

- All metadata files valid: {all_metadata_valid}

## Reading Number Validation

- Count correct: {count_correct}
- Numbering correct: {numbering_correct}
- Missing readings: {missing_numbers if missing_numbers else "None"}
- Unexpected readings: {unexpected_numbers if unexpected_numbers else "None"}
- Duplicate readings: {duplicates if duplicates else "None"}

## Conclusion

{"The device dataset passed the integrity checks and is ready for PUF analysis."
 if device_pass
 else
 "The device dataset failed one or more integrity checks and should NOT be used for final PUF characterization until the problem is investigated."}
"""

    write_text(
        result_dir / "summary.md",
        report
    )

    return summary


# ============================================================
# Overall validation
# ============================================================

def main() -> None:
    start_time = datetime.now()

    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)

    device_summaries = []

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 01: DATA INTEGRITY")
    print("=" * 70)

    print(f"Data root    : {DATA_ROOT}")
    print(f"Results root : {RESULTS_ROOT}")
    print()

    for device_name in EXPECTED_DEVICES:
        print(f"[CHECK] {device_name} ...")

        summary = validate_device(device_name)
        device_summaries.append(summary)

        print(
            f"        {summary['status']} | "
            f"{summary.get('valid_readings', 0)}/"
            f"{EXPECTED_READINGS} valid readings"
        )

    total_expected = len(EXPECTED_DEVICES) * EXPECTED_READINGS

    total_found = sum(
        summary.get("found_readings", 0)
        for summary in device_summaries
    )

    total_valid = sum(
        summary.get("valid_readings", 0)
        for summary in device_summaries
    )

    passed_devices = sum(
        summary["status"] == "PASS"
        for summary in device_summaries
    )

    failed_devices = len(EXPECTED_DEVICES) - passed_devices

    overall_pass = (
        passed_devices == len(EXPECTED_DEVICES)
        and total_valid == total_expected
    )

    overall_summary = {
        "analysis": "01_Data_Integrity",
        "status": "PASS" if overall_pass else "FAIL",
        "timestamp": start_time.isoformat(),
        "expected_devices": len(EXPECTED_DEVICES),
        "devices": EXPECTED_DEVICES,
        "expected_readings_per_device": EXPECTED_READINGS,
        "total_expected_readings": total_expected,
        "total_found_readings": total_found,
        "total_valid_readings": total_valid,
        "total_invalid_readings": total_found - total_valid,
        "passed_devices": passed_devices,
        "failed_devices": failed_devices,
        "expected_A_size_bytes": EXPECTED_A_SIZE,
        "expected_C_size_bytes": EXPECTED_C_SIZE,
        "expected_total_size_bytes": EXPECTED_TOTAL_SIZE,
    }

    # Overall CSV
    overall_dir = RESULTS_ROOT / "overall"
    overall_dir.mkdir(parents=True, exist_ok=True)

    device_rows = []

    for summary in device_summaries:
        device_rows.append({
            "device": summary["device"],
            "status": summary["status"],
            "expected_readings": summary.get(
                "expected_readings",
                EXPECTED_READINGS
            ),
            "found_readings": summary.get("found_readings", 0),
            "valid_readings": summary.get("valid_readings", 0),
            "invalid_readings": summary.get("invalid_readings", 0),
            "count_correct": summary.get("count_correct", False),
            "numbering_correct": summary.get("numbering_correct", False),
            "all_A_sizes_correct": summary.get(
                "all_A_sizes_correct",
                False
            ),
            "all_C_sizes_correct": summary.get(
                "all_C_sizes_correct",
                False
            ),
            "all_metadata_valid": summary.get(
                "all_metadata_valid",
                False
            ),
        })

    write_csv(
        overall_dir / "device_summary.csv",
        device_rows,
        [
            "device",
            "status",
            "expected_readings",
            "found_readings",
            "valid_readings",
            "invalid_readings",
            "count_correct",
            "numbering_correct",
            "all_A_sizes_correct",
            "all_C_sizes_correct",
            "all_metadata_valid",
        ],
    )

    write_json(
        overall_dir / "overall_summary.json",
        overall_summary
    )

    overall_report = f"""# Analysis 01 — Overall Data Integrity

## Final Result

**Status:** {"PASS" if overall_pass else "FAIL"}

## Dataset

- Devices expected: {len(EXPECTED_DEVICES)}
- Devices passed: {passed_devices}
- Devices failed: {failed_devices}

- Readings expected: {total_expected}
- Readings found: {total_found}
- Valid readings: {total_valid}
- Invalid readings: {total_found - total_valid}

## PUF Response Size

- PUF-A: {EXPECTED_A_SIZE:,} bytes
- PUF-C: {EXPECTED_C_SIZE:,} bytes
- Combined: {EXPECTED_TOTAL_SIZE:,} bytes

## Conclusion

{"All nine device datasets passed the data-integrity qualification gate. The dataset is ready for subsequent PUF characterization."
 if overall_pass
 else
 "The complete dataset did NOT pass the integrity qualification gate. PUF characterization should not proceed until the failed device(s) or reading(s) are investigated."}
"""

    write_text(
        overall_dir / "overall_report.md",
        overall_report
    )

    print()
    print("=" * 70)
    print("OVERALL RESULT")
    print("=" * 70)
    print(f"Devices passed : {passed_devices}/{len(EXPECTED_DEVICES)}")
    print(f"Valid readings : {total_valid}/{total_expected}")
    print(f"Status         : {'PASS' if overall_pass else 'FAIL'}")
    print()
    print(f"Results saved to:")
    print(f"{RESULTS_ROOT}")


if __name__ == "__main__":
    main()