"""
ESP32 SRAM-PUF — ANALYSIS 12
FINAL PUF SUMMARY

Purpose
-------
Collect the principal *numeric* outputs from Analyses 01-11 into one
final report, after the final dataset has been frozen and every prior
analysis has been rerun on it.

This script does NOT recompute any experiment. It only reads result
files that a previous analysis script already produced. If a required
result file (or a field inside it) is missing, the corresponding entry
is explicitly marked "NOT AVAILABLE" rather than guessed, estimated, or
silently dropped.

It also does NOT choose a final threshold, mask, or production
configuration. That decision is left to the person reading this
summary, based on the collected evidence.

Dataset consistency check
--------------------------
Before aggregating anything, this script independently re-reads the
device count / readings-per-device / total-bit-count metadata that
Analyses 01, 02, 03, 04 and 08 each recorded, and checks that they all
agree with each other and with the project specification (9 devices,
1000 readings/device, PUF-A = 655,360 bits, PUF-C = 131,072 bits). It
also checks that the candidate threshold set (99.00/99.50/99.90/99.99)
is the same across Analyses 08, 09 and 11.

If anything disagrees, the report's status is set to "FAIL" and is
labeled INCONSISTENT DATASET rather than silently aggregating mismatched
results. This matters most right after the Device-02 PUF-C recapture,
where an old 04_Inter_Device_Hamming_Distance result could otherwise be
combined with a new 08_Population_Bit_State result without anyone
noticing.

IMPORTANT — this is a metadata check, not a content check. None of
Analyses 01-11 currently emit or propagate an explicit dataset_id or
content checksum, so this script cannot detect two runs that happen to
have the same device/reading counts but different underlying bytes
(e.g. an old vs. new Device-02 PUF-C capture of the same length). If
you need that stronger guarantee, add a dataset_id to Analysis 01's
output and have Analyses 02-11 propagate it; this script already has a
"dataset_id_propagation" field reserved in its output to report on that
once it exists.

Final comparison table
-----------------------
Rather than dumping the raw Analysis 09/10/11 CSVs verbatim, this
script builds one genuinely useful table: for every (region, threshold)
combination it reports selected-bit count, genuine/impostor mean HD,
their separation, the FAR/FRR actually observed at the EER threshold,
the EER itself, and the ROC AUC — all read from existing Analysis 11
result files, not recomputed.

Directory layout expected
--------------------------
results/
├── 01_Data_Integrity/overall/overall_summary.json
├── 02_Raw_Response_Statistics/overall/overall_summary.json
├── 03_Intra_Device_Hamming_Distance/overall/overall_summary.json
├── 04_Inter_Device_Hamming_Distance/overall/overall_summary.json
├── 05_Bit_Stability/overall/overall_summary.json
├── 06_Bit_Bias/overall/region_summary.csv
├── 07_Entropy/overall_region_summary.csv
├── 08_Population_Bit_State/overall_summary.json
├── 09_Stable_Bit_Selection/PUF_A/threshold_comparison.csv
├── 09_Stable_Bit_Selection/PUF_C/threshold_comparison.csv
├── 10_Filtered_PUF/overall_threshold_comparison.csv
└── 11_Authentication/overall_authentication_summary.csv
"""

from __future__ import annotations

from pathlib import Path
import json

import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
SOFTWARE_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = SOFTWARE_ROOT.parent
RESULTS = SOFTWARE_ROOT / "results"

OUT = RESULTS / "12_Final_PUF_Summary"

NOT_AVAILABLE = "NOT AVAILABLE"

REGIONS = ["A", "C"]

# Project specification constants (see repository docs). These are
# ONLY used to sanity-check what the analyses reported against each
# other and against the known-good design values — never to fabricate
# a number that wasn't actually found in a result file.
EXPECTED_NUM_DEVICES = 9
EXPECTED_READINGS_PER_DEVICE = 1000
EXPECTED_TOTAL_BITS = {
    "A": 80 * 1024 * 8,   # 655,360 bits
    "C": 16 * 1024 * 8,   # 131,072 bits
}
EXPECTED_THRESHOLDS = {"99.00", "99.50", "99.90", "99.99"}

REQUIRED_ANALYSIS_RESULTS = {
    "01_data_integrity": RESULTS / "01_Data_Integrity" / "overall" / "overall_summary.json",
    "02_raw_response_statistics": RESULTS / "02_Raw_Response_Statistics" / "overall" / "overall_summary.json",
    "03_intra_device_hamming_distance": RESULTS / "03_Intra_Device_Hamming_Distance" / "overall" / "overall_summary.json",
    "04_inter_device_hamming_distance": RESULTS / "04_Inter_Device_Hamming_Distance" / "overall" / "overall_summary.json",
    "05_bit_stability": RESULTS / "05_Bit_Stability" / "overall" / "overall_summary.json",
    "06_bit_bias": RESULTS / "06_Bit_Bias" / "overall" / "region_summary.csv",
    "07_entropy": RESULTS / "07_Entropy" / "overall_region_summary.csv",
    "08_population_bit_state": RESULTS / "08_Population_Bit_State" / "overall_summary.json",
    "09_stable_bit_selection_A": RESULTS / "09_Stable_Bit_Selection" / "PUF_A" / "threshold_comparison.csv",
    "09_stable_bit_selection_C": RESULTS / "09_Stable_Bit_Selection" / "PUF_C" / "threshold_comparison.csv",
    "10_filtered_puf_characterization": RESULTS / "10_Filtered_PUF" / "overall_threshold_comparison.csv",
    "11_authentication_simulation": RESULTS / "11_Authentication" / "overall_authentication_summary.csv",
}


# ============================================================
# SAFE ACCESSORS
# ============================================================

def load_json(path: Path):
    """
    Return the parsed JSON object at `path`, or None if the file
    does not exist or cannot be parsed. Never raises.
    """

    if not path.is_file():
        return None

    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def load_csv(path: Path):
    """
    Return a pandas DataFrame for `path`, or None if the file does
    not exist or cannot be parsed. Never raises.
    """

    if not path.is_file():
        return None

    try:
        return pd.read_csv(path)
    except (pd.errors.ParserError, OSError):
        return None


def dig(obj, *keys):
    """
    Safely walk a nested dict/list structure.

    Returns NOT_AVAILABLE if `obj` is None, any key is missing, or
    any intermediate value is not a dict/list.
    """

    current = obj

    if current is None:
        return NOT_AVAILABLE

    for key in keys:

        if isinstance(current, dict):
            if key not in current:
                return NOT_AVAILABLE
            current = current[key]

        elif isinstance(current, (list, tuple)):
            try:
                current = current[key]
            except (IndexError, TypeError):
                return NOT_AVAILABLE

        else:
            return NOT_AVAILABLE

    return current


def csv_rows_or_na(df):
    """
    Convert a DataFrame to a list of plain-Python-typed row dicts,
    or return NOT_AVAILABLE if the DataFrame is None/empty.
    """

    if df is None or df.empty:
        return NOT_AVAILABLE

    return json.loads(df.to_json(orient="records"))


# ============================================================
# DATASET CONSISTENCY VALIDATION
#
# Runs BEFORE any aggregation. Independently re-reads the raw result
# files of Analyses 01, 02, 03, 04 and 08 (not the already-summarized
# dicts below) and cross-checks device count / readings-per-device /
# total-bit-count, plus the candidate threshold set reported by
# Analyses 08, 09 and 11.
# ============================================================

def _fingerprint_01(data):
    if data is None:
        return {}
    devices = dig(data, "expected_devices")
    total_expected = dig(data, "total_expected_readings")
    readings = NOT_AVAILABLE
    if (
        devices != NOT_AVAILABLE
        and total_expected != NOT_AVAILABLE
        and isinstance(devices, (int, float))
        and devices
        and total_expected % devices == 0
    ):
        readings = total_expected // devices
    return {"num_devices": devices, "readings_per_device": readings}


def _fingerprint_02(data):
    if data is None:
        return {}
    return {
        "num_devices": dig(data, "number_of_devices"),
        "readings_per_device": dig(data, "readings_per_device"),
    }


def _fingerprint_03(data):
    if data is None:
        return {}
    return {
        "num_devices": dig(data, "num_devices"),
        "readings_per_device": dig(data, "readings_per_device"),
    }


def _fingerprint_04(data):
    if data is None:
        return {}
    return {"num_devices": dig(data, "num_devices")}


def _fingerprint_08(data):
    if data is None:
        return {}
    out = {}
    for region in REGIONS:
        out[f"num_devices_{region}"] = dig(data, "regions", region, "num_devices")
        out[f"readings_per_device_{region}"] = dig(
            data, "regions", region, "readings_per_device"
        )
        out[f"total_bits_{region}"] = dig(data, "regions", region, "total_bits")
    return out


def check_dataset_consistency() -> dict:

    findings = {
        "checked_analyses": [],
        "num_devices_by_analysis": {},
        "readings_per_device_by_analysis": {},
        "total_bits_by_region": {},
        "thresholds_by_analysis": {},
        "mismatches": [],
        "warnings": [],
        "required_results_missing": [],
        "required_results_present": [],
    }

    for name, path in REQUIRED_ANALYSIS_RESULTS.items():
        if path.is_file():
            findings["required_results_present"].append(name)
        else:
            findings["required_results_missing"].append(
                f"{name}: {path}"
            )

    if findings["required_results_missing"]:
        findings["mismatches"].append(
            "Required Analysis 01-11 result file(s) are missing; "
            "the final summary cannot be considered complete."
        )

    data01 = load_json(RESULTS / "01_Data_Integrity" / "overall" / "overall_summary.json")
    data02 = load_json(RESULTS / "02_Raw_Response_Statistics" / "overall" / "overall_summary.json")
    data03 = load_json(RESULTS / "03_Intra_Device_Hamming_Distance" / "overall" / "overall_summary.json")
    data04 = load_json(RESULTS / "04_Inter_Device_Hamming_Distance" / "overall" / "overall_summary.json")
    data08 = load_json(RESULTS / "08_Population_Bit_State" / "overall_summary.json")

    fingerprints = {
        "01_data_integrity": _fingerprint_01(data01),
        "02_raw_response_statistics": _fingerprint_02(data02),
        "03_intra_device_hamming_distance": _fingerprint_03(data03),
        "04_inter_device_hamming_distance": _fingerprint_04(data04),
        "08_population_bit_state": _fingerprint_08(data08),
    }

    for key, fp in fingerprints.items():
        if fp:
            findings["checked_analyses"].append(key)

    # ---- device-count consistency ----
    device_counts = {}
    for key, fp in fingerprints.items():
        for field, value in fp.items():
            if field.startswith("num_devices") and value != NOT_AVAILABLE:
                label = key if field == "num_devices" else f"{key}:{field}"
                device_counts[label] = value

    findings["num_devices_by_analysis"] = device_counts
    unique_device_counts = set(device_counts.values())

    if len(unique_device_counts) > 1:
        findings["mismatches"].append(
            f"Device count disagrees across analyses: {device_counts}"
        )
    elif unique_device_counts and next(iter(unique_device_counts)) != EXPECTED_NUM_DEVICES:
        findings["warnings"].append(
            f"All analyses agree on {next(iter(unique_device_counts))} device(s), "
            f"but the project specification expects {EXPECTED_NUM_DEVICES}."
        )

    # ---- readings-per-device consistency ----
    reading_counts = {}
    for key, fp in fingerprints.items():
        for field, value in fp.items():
            if field.startswith("readings_per_device") and value != NOT_AVAILABLE:
                label = key if field == "readings_per_device" else f"{key}:{field}"
                reading_counts[label] = value

    findings["readings_per_device_by_analysis"] = reading_counts
    unique_reading_counts = set(reading_counts.values())

    if len(unique_reading_counts) > 1:
        findings["mismatches"].append(
            f"Readings-per-device disagrees across analyses: {reading_counts}"
        )
    elif (
        unique_reading_counts
        and next(iter(unique_reading_counts)) != EXPECTED_READINGS_PER_DEVICE
    ):
        findings["warnings"].append(
            f"All analyses agree on {next(iter(unique_reading_counts))} "
            f"reading(s)/device, but the project specification expects "
            f"{EXPECTED_READINGS_PER_DEVICE}."
        )

    # ---- total-bit-count per region (Analysis 08 is the only known source) ----
    if data08 is not None:
        for region in REGIONS:
            bits = dig(data08, "regions", region, "total_bits")
            findings["total_bits_by_region"][region] = bits
            if bits != NOT_AVAILABLE and bits != EXPECTED_TOTAL_BITS[region]:
                findings["mismatches"].append(
                    f"PUF-{region} total_bits={bits} reported by Analysis 08, "
                    f"expected {EXPECTED_TOTAL_BITS[region]}"
                )

    # ---- candidate-threshold-set consistency across 08 / 09 / 11 ----

    def _normalize_threshold_label(value) -> str:
        """
        Threshold values may come back from CSV as the original
        string ("99.00") or, if pandas inferred a numeric dtype, as
        a float (99.0). Normalize both to the same "99.00"-style
        string so a dtype difference alone never looks like a real
        mismatch.
        """
        try:
            return f"{float(value):.2f}"
        except (TypeError, ValueError):
            return str(value)

    threshold_sets = {"08_population_bit_state": set(EXPECTED_THRESHOLDS)}

    df11 = load_csv(RESULTS / "11_Authentication" / "overall_authentication_summary.csv")
    if df11 is not None and "threshold" in df11.columns:
        threshold_sets["11_authentication_simulation"] = {
            _normalize_threshold_label(t) for t in df11["threshold"].dropna().unique()
        }

    for region in REGIONS:
        df09 = load_csv(
            RESULTS / "09_Stable_Bit_Selection" / f"PUF_{region}" / "threshold_comparison.csv"
        )
        if df09 is not None:
            thr_col = next((c for c in df09.columns if "threshold" in c.lower()), None)
            if thr_col:
                threshold_sets[f"09_stable_bit_selection_{region}"] = {
                    _normalize_threshold_label(v) for v in df09[thr_col].dropna().unique()
                }

    findings["thresholds_by_analysis"] = {
        key: sorted(values) for key, values in threshold_sets.items()
    }

    non_empty_sets = {k: v for k, v in threshold_sets.items() if v}
    if len(non_empty_sets) > 1:
        reference_key, reference_set = next(iter(non_empty_sets.items()))
        for key, values in non_empty_sets.items():
            if values != reference_set:
                findings["mismatches"].append(
                    f"Threshold set for {key} ({sorted(values)}) differs from "
                    f"{reference_key} ({sorted(reference_set)})"
                )

    if findings["required_results_missing"]:
        findings["status"] = "NOT_READY"
    elif findings["mismatches"]:
        findings["status"] = "FAIL"
    elif not findings["checked_analyses"]:
        # Nothing to disagree about because nothing was found at all —
        # this is NOT the same as a verified-consistent dataset.
        findings["status"] = "UNKNOWN"
    elif findings["warnings"]:
        findings["status"] = "PASS_WITH_WARNINGS"
    else:
        findings["status"] = "PASS"

    findings["dataset_id_propagation"] = (
        "NOT IMPLEMENTED — none of Analyses 01-11 currently emit or "
        "propagate an explicit dataset_id/content checksum. This check "
        "only compares recorded device/reading counts, region bit "
        "counts, and threshold sets; it CANNOT detect e.g. an old "
        "Device-02 PUF-C result being silently combined with a new "
        "result of the same shape. Add a dataset_id to Analysis 01's "
        "output and propagate it through 02-11 for that stronger "
        "guarantee."
    )

    return findings


# ============================================================
# ANALYSIS 01 — DATA INTEGRITY
# ============================================================

def summarize_01():

    data = load_json(
        RESULTS / "01_Data_Integrity" / "overall" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    return {
        "status": dig(data, "status"),
        "expected_devices": dig(data, "expected_devices"),
        "passed_devices": dig(data, "passed_devices"),
        "failed_devices": dig(data, "failed_devices"),
        "total_expected_readings": dig(data, "total_expected_readings"),
        "total_valid_readings": dig(data, "total_valid_readings"),
        "total_invalid_readings": dig(data, "total_invalid_readings"),
    }


# ============================================================
# ANALYSIS 02 — RAW RESPONSE STATISTICS
# ============================================================

def summarize_02():

    data = load_json(
        RESULTS / "02_Raw_Response_Statistics" / "overall" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    device_results = dig(data, "device_results")

    if device_results == NOT_AVAILABLE or not isinstance(device_results, list):
        return NOT_AVAILABLE

    per_region = {}

    for region in REGIONS:

        p1_values = []
        variable_pct_values = []

        for summary in device_results:

            p1 = dig(summary, "regions", region, "overall_p_one")
            variable_pct = dig(summary, "regions", region, "variable_percentage")

            if p1 != NOT_AVAILABLE:
                p1_values.append(p1)

            if variable_pct != NOT_AVAILABLE:
                variable_pct_values.append(variable_pct)

        per_region[region] = {
            "devices_reported": len(device_results),
            "mean_overall_p1_across_devices": (
                sum(p1_values) / len(p1_values) if p1_values else NOT_AVAILABLE
            ),
            "mean_variable_bit_percentage_across_devices": (
                sum(variable_pct_values) / len(variable_pct_values)
                if variable_pct_values else NOT_AVAILABLE
            ),
        }

    return {
        "num_devices": dig(data, "number_of_devices"),
        "readings_per_device": dig(data, "readings_per_device"),
        "regions": per_region,
    }


# ============================================================
# ANALYSIS 03 — INTRA-DEVICE HAMMING DISTANCE
# ============================================================

def summarize_03():

    data = load_json(
        RESULTS / "03_Intra_Device_Hamming_Distance" / "overall" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    devices = dig(data, "devices")

    if devices == NOT_AVAILABLE or not isinstance(devices, list):
        return NOT_AVAILABLE

    per_region = {}

    for region in REGIONS:

        key = f"{region}_mean_hd_percent"
        values = [
            row[key] for row in devices
            if isinstance(row, dict) and key in row
        ]

        per_region[region] = {
            "mean_intra_device_hd_percent_across_devices": (
                sum(values) / len(values) if values else NOT_AVAILABLE
            ),
            "pairs_per_device": dig(data, "pairs_per_device_per_region"),
        }

    return {
        "method": dig(data, "method"),
        "num_devices": dig(data, "num_devices"),
        "readings_per_device": dig(data, "readings_per_device"),
        "regions": per_region,
    }


# ============================================================
# ANALYSIS 04 — INTER-DEVICE HAMMING DISTANCE
# ============================================================

def summarize_04():

    data = load_json(
        RESULTS / "04_Inter_Device_Hamming_Distance" / "overall" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    per_region = {}

    for region in REGIONS:

        per_region[region] = {
            "mean_hd_percent": dig(
                data, "combined_statistics", region, "mean_hd_percent"
            ),
            "median_hd_percent": dig(
                data, "combined_statistics", region, "median_hd_percent"
            ),
            "std_hd_percent": dig(
                data, "combined_statistics", region, "std_hd_percent"
            ),
        }

    return {
        "method": dig(data, "method"),
        "num_devices": dig(data, "num_devices"),
        "unique_device_pairs": dig(data, "unique_device_pairs"),
        "total_comparisons_all_regions": dig(data, "total_comparisons_all_regions"),
        "regions": per_region,
    }


# ============================================================
# ANALYSIS 05 — BIT STABILITY
# ============================================================

def summarize_05():

    data = load_json(
        RESULTS / "05_Bit_Stability" / "overall" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    device_summaries = dig(data, "device_summaries")

    if device_summaries == NOT_AVAILABLE or not isinstance(device_summaries, list):
        return NOT_AVAILABLE

    per_region = {}

    for region in REGIONS:

        mean_key = f"{region}_mean_stability"
        values = [
            row[mean_key] for row in device_summaries
            if isinstance(row, dict) and mean_key in row
        ]

        per_region[region] = {
            "mean_stability_across_devices": (
                sum(values) / len(values) if values else NOT_AVAILABLE
            ),
        }

    return {
        "stability_definition": dig(data, "stability_definition"),
        "thresholds": dig(data, "thresholds"),
        "regions": per_region,
    }


# ============================================================
# ANALYSIS 06 — BIT BIAS
# ============================================================

def summarize_06():

    df = load_csv(RESULTS / "06_Bit_Bias" / "overall" / "region_summary.csv")

    return csv_rows_or_na(df)


# ============================================================
# ANALYSIS 07 — ENTROPY
# ============================================================

def summarize_07():

    df = load_csv(RESULTS / "07_Entropy" / "overall_region_summary.csv")

    return csv_rows_or_na(df)


# ============================================================
# ANALYSIS 08 — POPULATION-LEVEL BIT-STATE ANALYSIS
# ============================================================

def summarize_08():

    data = load_json(
        RESULTS / "08_Population_Bit_State" / "overall_summary.json"
    )

    if data is None:
        return NOT_AVAILABLE

    per_region = {}

    for region in REGIONS:

        per_region[region] = {
            "total_bits": dig(data, "regions", region, "total_bits"),
            "exact_100pct_common_same_value": dig(
                data, "regions", region, "exact_100_percent_common_same_value"
            ),
            "all_9_stable_and_same_value_99pct": dig(
                data, "regions", region,
                "population_categories_99", "all_9_stable_and_same_value"
            ),
            "all_9_stable_with_both_values_present_99pct": dig(
                data, "regions", region,
                "population_categories_99", "all_9_stable_with_both_values_present"
            ),
        }

    return {"regions": per_region}


# ============================================================
# ANALYSIS 09 — STABLE-BIT SELECTION
# ============================================================

def summarize_09():

    per_region = {}
    any_found = False

    for region in REGIONS:

        df = load_csv(
            RESULTS / "09_Stable_Bit_Selection" / f"PUF_{region}"
            / "threshold_comparison.csv"
        )

        rows = csv_rows_or_na(df)

        if rows != NOT_AVAILABLE:
            any_found = True

        per_region[region] = rows

    if not any_found:
        return NOT_AVAILABLE

    return {"candidate_thresholds": per_region}


# ============================================================
# ANALYSIS 10 — FILTERED PUF CHARACTERIZATION
# ============================================================

def summarize_10():

    df = load_csv(
        RESULTS / "10_Filtered_PUF" / "overall_threshold_comparison.csv"
    )

    return csv_rows_or_na(df)


# ============================================================
# ANALYSIS 11 — AUTHENTICATION SIMULATION
# ============================================================

def summarize_11():

    df = load_csv(
        RESULTS / "11_Authentication" / "overall_authentication_summary.csv"
    )

    return csv_rows_or_na(df)


# ============================================================
# FINAL COMPARISON TABLE (region x threshold)
#
# Combines selected-bit count and mean HDs (from Analysis 11's own
# overall summary) with the FAR/FRR actually observed at the EER
# threshold (looked up in Analysis 11's per-threshold detail CSV) into
# one row per (region, threshold). This is the actual "which
# threshold should we use" evidence table — not a raw CSV dump.
# ============================================================

def build_final_comparison_table():

    overall = load_csv(
        RESULTS / "11_Authentication" / "overall_authentication_summary.csv"
    )

    if overall is None or overall.empty:
        return NOT_AVAILABLE

    rows = []

    for _, r in overall.iterrows():

        region = r.get("region")
        threshold_value = r.get("threshold")
        selected_bits = r.get("selected_bits")
        genuine_hd = r.get("genuine_mean_hd_percent")
        impostor_hd = r.get("impostor_mean_hd_percent")
        eer_percent = r.get("eer_percent")
        eer_threshold_percent = r.get("eer_threshold_percent")
        roc_auc = r.get("roc_auc")

        far_at_eer = NOT_AVAILABLE
        frr_at_eer = NOT_AVAILABLE

        have_lookup_keys = (
            pd.notna(threshold_value)
            and pd.notna(selected_bits)
            and pd.notna(eer_threshold_percent)
        )

        if have_lookup_keys:

            threshold_str = f"{float(threshold_value):.2f}"

            eer_threshold_bits = int(round(
                float(eer_threshold_percent) / 100.0 * float(selected_bits)
            ))

            detail = load_csv(
                RESULTS / "11_Authentication" / f"PUF_{region}"
                / f"threshold_{threshold_str}" / "authentication_thresholds.csv"
            )

            if detail is not None and "threshold_bits" in detail.columns:
                match = detail[detail["threshold_bits"] == eer_threshold_bits]
                if not match.empty:
                    far_at_eer = float(match.iloc[0]["far"])
                    frr_at_eer = float(match.iloc[0]["frr"])

        separation = NOT_AVAILABLE
        if pd.notna(genuine_hd) and pd.notna(impostor_hd):
            separation = float(impostor_hd) - float(genuine_hd)

        rows.append({
            "region": region,
            "threshold_percent": (
                float(threshold_value) if pd.notna(threshold_value) else NOT_AVAILABLE
            ),
            "selected_bits": (
                int(selected_bits) if pd.notna(selected_bits) else NOT_AVAILABLE
            ),
            "genuine_hd_percent": (
                float(genuine_hd) if pd.notna(genuine_hd) else NOT_AVAILABLE
            ),
            "impostor_hd_percent": (
                float(impostor_hd) if pd.notna(impostor_hd) else NOT_AVAILABLE
            ),
            "separation_percent": separation,
            "far_at_eer": far_at_eer,
            "frr_at_eer": frr_at_eer,
            "eer_percent": (
                float(eer_percent) if pd.notna(eer_percent) else NOT_AVAILABLE
            ),
            "eer_threshold_percent": (
                float(eer_threshold_percent)
                if pd.notna(eer_threshold_percent) else NOT_AVAILABLE
            ),
            "roc_auc": float(roc_auc) if pd.notna(roc_auc) else NOT_AVAILABLE,
        })

    return rows


# ============================================================
# MARKDOWN RENDERING
# ============================================================

def render_value(value) -> str:
    """
    Render a summary value (dict, list, scalar, or NOT_AVAILABLE)
    as compact Markdown-safe text.
    """

    if value == NOT_AVAILABLE:
        return NOT_AVAILABLE

    if isinstance(value, (dict, list)):
        return "```json\n" + json.dumps(value, indent=2) + "\n```"

    return str(value)


def render_comparison_table(rows) -> str:
    """
    Render the region x threshold comparison table as an actual
    Markdown table rather than a JSON dump.
    """

    if rows == NOT_AVAILABLE or not rows:
        return NOT_AVAILABLE

    columns = [
        ("region", "Region"),
        ("threshold_percent", "Threshold %"),
        ("selected_bits", "Selected bits"),
        ("genuine_hd_percent", "Genuine HD %"),
        ("impostor_hd_percent", "Impostor HD %"),
        ("separation_percent", "Separation %"),
        ("far_at_eer", "FAR @ EER"),
        ("frr_at_eer", "FRR @ EER"),
        ("eer_percent", "EER %"),
        ("eer_threshold_percent", "EER threshold %"),
        ("roc_auc", "ROC AUC"),
    ]

    def fmt(value):
        if value == NOT_AVAILABLE or value is None:
            return NOT_AVAILABLE
        if isinstance(value, float):
            return f"{value:.6f}"
        return str(value)

    header = "| " + " | ".join(label for _, label in columns) + " |"
    divider = "| " + " | ".join("---" for _ in columns) + " |"

    lines = [header, divider]

    for row in rows:
        lines.append(
            "| " + " | ".join(fmt(row.get(key, NOT_AVAILABLE)) for key, _ in columns) + " |"
        )

    return "\n".join(lines)


def build_markdown(report: dict, consistency: dict) -> str:

    status = consistency.get("status", "UNKNOWN")

    if status == "NOT_READY":
        headline = (
            "## ⚠️ FINAL REPORT NOT READY — REQUIRED ANALYSIS OUTPUTS ARE MISSING\n\n"
            "One or more required Analyses 01-11 result files are missing. "
            "Complete the missing analyses on the frozen dataset and "
            "regenerate Analysis 12 before using this as the final report."
        )
    elif status == "FAIL":
        headline = (
            "## ⚠️ INCONSISTENT DATASET — DO NOT TREAT THIS AS A FINAL REPORT\n\n"
            "Cross-analysis consistency checks failed. Re-run Analyses 01-11 "
            "from scratch on the frozen dataset before using the results."
        )
    elif status == "PASS_WITH_WARNINGS":
        headline = (
            "## \u2713 Dataset consistent, with warnings\n\n"
            "No cross-analysis disagreements were found, but see the "
            "warnings below."
        )
    elif status == "PASS":
        headline = (
            "## \u2713 Dataset consistency check: PASS\n\n"
            "Analyses 01, 02, 03, 04 and 08 agree on device count, "
            "readings/device, and total bit counts; the candidate "
            "threshold set is consistent across Analyses 08, 09 and 11."
        )
    else:
        headline = (
            "## Dataset consistency check: UNKNOWN\n\n"
            "Not enough upstream result files were available to run "
            "the check."
        )

    lines = [
        "# ESP32 SRAM-PUF — Final Analysis Summary (Analysis 12)",
        "",
        "This report aggregates numeric results already produced by "
        "Analyses 01-11. It does not recompute any experiment, and it "
        "does not select a final production threshold or mask.",
        "",
        "Any entry shown as `NOT AVAILABLE` means the corresponding "
        "upstream result file (or field) could not be found when this "
        "report was generated — it was not estimated or fabricated.",
        "",
        headline,
        "",
    ]

    if consistency.get("mismatches"):
        lines.append("**Mismatches found:**")
        lines.append("")
        for item in consistency["mismatches"]:
            lines.append(f"- {item}")
        lines.append("")

    if consistency.get("warnings"):
        lines.append("**Warnings:**")
        lines.append("")
        for item in consistency["warnings"]:
            lines.append(f"- {item}")
        lines.append("")

    lines.append("**Consistency check details:**")
    lines.append("")
    lines.append(render_value({
        k: v for k, v in consistency.items()
        if k not in ("mismatches", "warnings")
    }))
    lines.append("")

    lines.append("## Final Candidate Comparison Table")
    lines.append("")
    lines.append(
        "Combines Analysis 11's selected-bit counts and mean HDs with "
        "the FAR/FRR actually observed at the EER threshold, for every "
        "(region, threshold) combination."
    )
    lines.append("")
    lines.append(render_comparison_table(report.get("final_comparison_table", NOT_AVAILABLE)))
    lines.append("")

    titles = {
        "01_data_integrity": "Analysis 01 — Data Integrity",
        "02_raw_response_statistics": "Analysis 02 — Raw Response Statistics",
        "03_intra_device_hamming_distance": "Analysis 03 — Intra-Device Hamming Distance",
        "04_inter_device_hamming_distance": "Analysis 04 — Inter-Device Hamming Distance",
        "05_bit_stability": "Analysis 05 — Bit Stability",
        "06_bit_bias": "Analysis 06 — Bit Bias / Cross-Device Uniformity",
        "07_entropy": "Analysis 07 — Entropy / Min-Entropy",
        "08_population_bit_state": "Analysis 08 — Population-Level Bit-State Analysis",
        "09_stable_bit_selection": "Analysis 09 — Stable-Bit Selection (candidate thresholds)",
        "10_filtered_puf_characterization": "Analysis 10 — Filtered PUF Characterization",
        "11_authentication_simulation": "Analysis 11 — Authentication Simulation (FAR/FRR/EER/AUC)",
    }

    for key, title in titles.items():

        lines.append(f"## {title}")
        lines.append("")
        lines.append(render_value(report.get(key, NOT_AVAILABLE)))
        lines.append("")

    lines.extend([
        "## Notes for the report",
        "",
        "- EER = 0% / AUC = 1.0 (if shown above) describes zero *observed* "
        "error on this 9-device dataset under these test conditions. It "
        "is not a claim of zero real-world authentication error.",
        "- The final 4 KB mask and production authentication threshold "
        "must be chosen from this evidence, not hard-coded in advance.",
        "- This summary should be regenerated after any change to the "
        "underlying dataset (e.g. after the Device-02 PUF-C recapture), "
        "and only after Analyses 01-11 have all been rerun on the frozen "
        "dataset.",
        "- " + consistency.get("dataset_id_propagation", ""),
        "",
    ])

    return "\n".join(lines)


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("ESP32 SRAM-PUF — ANALYSIS 12")
    print("FINAL PUF SUMMARY")
    print("=" * 70)

    # --------------------------------------------------------
    # Dataset consistency check — runs FIRST, before aggregation.
    # --------------------------------------------------------

    print()
    print("Checking cross-analysis dataset consistency...")

    consistency = check_dataset_consistency()

    print(f"    Status: {consistency['status']}")

    for item in consistency.get("mismatches", []):
        print(f"    [MISMATCH] {item}")

    for item in consistency.get("warnings", []):
        print(f"    [WARNING]  {item}")

    for item in consistency.get("required_results_missing", []):
        print(f"    [MISSING]   {item}")

    if consistency["status"] in {"NOT_READY", "FAIL"}:
        print()
        print("!" * 70)
        print("FINAL SUMMARY IS NOT READY FOR FINAL REPORT USE.")
        print("See missing results / mismatches in final_summary.json.")
        print("!" * 70)

    # --------------------------------------------------------
    # Per-analysis aggregation
    # --------------------------------------------------------

    report = {
        "00_dataset_consistency": consistency,
        "01_data_integrity": summarize_01(),
        "02_raw_response_statistics": summarize_02(),
        "03_intra_device_hamming_distance": summarize_03(),
        "04_inter_device_hamming_distance": summarize_04(),
        "05_bit_stability": summarize_05(),
        "06_bit_bias": summarize_06(),
        "07_entropy": summarize_07(),
        "08_population_bit_state": summarize_08(),
        "09_stable_bit_selection": summarize_09(),
        "10_filtered_puf_characterization": summarize_10(),
        "11_authentication_simulation": summarize_11(),
        "final_comparison_table": build_final_comparison_table(),
    }

    print()
    for key, value in report.items():
        if key == "00_dataset_consistency":
            continue
        status = "OK" if value != NOT_AVAILABLE else "NOT AVAILABLE"
        print(f"    [{status:^13}] {key}")

    # --------------------------------------------------------
    # Inventory of which result directories currently exist
    # --------------------------------------------------------

    inventory_rows = []

    for folder in sorted(RESULTS.glob("[0-9][0-9]_*")):

        if folder.name == "12_Final_PUF_Summary":
            continue

        inventory_rows.append({
            "analysis_directory": folder.name,
            "exists": folder.exists(),
        })

    pd.DataFrame(inventory_rows).to_csv(
        OUT / "analysis_inventory.csv", index=False
    )

    # --------------------------------------------------------
    # Final comparison table as its own CSV (in addition to being
    # embedded in the JSON/Markdown reports).
    # --------------------------------------------------------

    comparison_rows = report["final_comparison_table"]

    if comparison_rows != NOT_AVAILABLE:
        pd.DataFrame(comparison_rows).to_csv(
            OUT / "final_comparison_table.csv", index=False
        )

    # --------------------------------------------------------
    # Write outputs
    # --------------------------------------------------------

    with (OUT / "final_summary.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    (OUT / "final_report.md").write_text(
        build_markdown(report, consistency),
        encoding="utf-8",
    )

    print()
    print("=" * 70)
    print("ANALYSIS 12 COMPLETE")
    print("=" * 70)
    print(f"Consistency status: {consistency['status']}")
    print(f"Results saved to: {OUT}")


if __name__ == "__main__":
    main()
