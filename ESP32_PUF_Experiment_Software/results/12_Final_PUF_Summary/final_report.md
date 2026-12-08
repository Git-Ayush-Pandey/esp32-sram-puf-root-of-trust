# ESP32 SRAM-PUF — Final Analysis Summary (Analysis 12)

This report aggregates numeric results already produced by Analyses 01-11. It does not recompute any experiment, and it does not select a final production threshold or mask.

Any entry shown as `NOT AVAILABLE` means the corresponding upstream result file (or field) could not be found when this report was generated — it was not estimated or fabricated.

## ✓ Dataset consistency check: PASS

Analyses 01, 02, 03, 04 and 08 agree on device count, readings/device, and total bit counts; the candidate threshold set is consistent across Analyses 08, 09 and 11.

**Consistency check details:**

```json
{
  "checked_analyses": [
    "01_data_integrity",
    "02_raw_response_statistics",
    "03_intra_device_hamming_distance",
    "04_inter_device_hamming_distance",
    "08_population_bit_state"
  ],
  "num_devices_by_analysis": {
    "01_data_integrity": 9,
    "02_raw_response_statistics": 9,
    "03_intra_device_hamming_distance": 9,
    "04_inter_device_hamming_distance": 9,
    "08_population_bit_state:num_devices_A": 9,
    "08_population_bit_state:num_devices_C": 9
  },
  "readings_per_device_by_analysis": {
    "01_data_integrity": 1000,
    "02_raw_response_statistics": 1000,
    "03_intra_device_hamming_distance": 1000,
    "08_population_bit_state:readings_per_device_A": 1000,
    "08_population_bit_state:readings_per_device_C": 1000
  },
  "total_bits_by_region": {
    "A": 655360,
    "C": 131072
  },
  "thresholds_by_analysis": {
    "08_population_bit_state": [
      "99.00",
      "99.50",
      "99.90",
      "99.99"
    ],
    "11_authentication_simulation": [
      "99.00",
      "99.50",
      "99.90",
      "99.99"
    ],
    "09_stable_bit_selection_A": [
      "99.00",
      "99.50",
      "99.90",
      "99.99"
    ],
    "09_stable_bit_selection_C": [
      "99.00",
      "99.50",
      "99.90",
      "99.99"
    ]
  },
  "required_results_missing": [],
  "required_results_present": [
    "01_data_integrity",
    "02_raw_response_statistics",
    "03_intra_device_hamming_distance",
    "04_inter_device_hamming_distance",
    "05_bit_stability",
    "06_bit_bias",
    "07_entropy",
    "08_population_bit_state",
    "09_stable_bit_selection_A",
    "09_stable_bit_selection_C",
    "10_filtered_puf_characterization",
    "11_authentication_simulation"
  ],
  "status": "PASS",
  "dataset_id_propagation": "NOT IMPLEMENTED \u2014 none of Analyses 01-11 currently emit or propagate an explicit dataset_id/content checksum. This check only compares recorded device/reading counts, region bit counts, and threshold sets; it CANNOT detect e.g. an old Device-02 PUF-C result being silently combined with a new result of the same shape. Add a dataset_id to Analysis 01's output and propagate it through 02-11 for that stronger guarantee."
}
```

## Final Candidate Comparison Table

Combines Analysis 11's selected-bit counts and mean HDs with the FAR/FRR actually observed at the EER threshold, for every (region, threshold) combination.

| Region | Threshold % | Selected bits | Genuine HD % | Impostor HD % | Separation % | FAR @ EER | FRR @ EER | EER % | EER threshold % | ROC AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 99.000000 | 57658 | 0.114862 | 49.278048 | 49.163185 | 0.000000 | 0.000000 | 0.000000 | 2.948420 | 1.000000 |
| A | 99.500000 | 44006 | 0.059618 | 49.246793 | 49.187175 | 0.000000 | 0.000000 | 0.000000 | 2.463300 | 1.000000 |
| A | 99.900000 | 26573 | 0.010162 | 49.235165 | 49.225003 | 0.000000 | 0.000000 | 0.000000 | 1.629474 | 1.000000 |
| A | 99.990000 | 18639 | 0.000000 | 49.178544 | 49.178544 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| C | 99.000000 | 11652 | 0.110385 | 49.152685 | 49.042299 | 0.000000 | 0.000000 | 0.000000 | 1.407484 | 1.000000 |
| C | 99.500000 | 8904 | 0.070831 | 49.081883 | 49.011052 | 0.000000 | 0.000000 | 0.000000 | 1.246631 | 1.000000 |
| C | 99.900000 | 5373 | 0.016399 | 49.083957 | 49.067558 | 0.000000 | 0.000000 | 0.000000 | 0.595570 | 1.000000 |
| C | 99.990000 | 3728 | 0.000000 | 49.093944 | 49.093944 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |

## Analysis 01 — Data Integrity

```json
{
  "status": "PASS",
  "expected_devices": 9,
  "passed_devices": 9,
  "failed_devices": 0,
  "total_expected_readings": 9000,
  "total_valid_readings": 9000,
  "total_invalid_readings": 0
}
```

## Analysis 02 — Raw Response Statistics

```json
{
  "num_devices": 9,
  "readings_per_device": 1000,
  "regions": {
    "A": {
      "devices_reported": 9,
      "mean_overall_p1_across_devices": 0.5003301659478081,
      "mean_variable_bit_percentage_across_devices": 32.705485026041664
    },
    "C": {
      "devices_reported": 9,
      "mean_overall_p1_across_devices": 0.5002155371771919,
      "mean_variable_bit_percentage_across_devices": 32.62439303927951
    }
  }
}
```

## Analysis 03 — Intra-Device Hamming Distance

```json
{
  "method": "Exhaustive all-pairs comparison",
  "num_devices": 9,
  "readings_per_device": 1000,
  "regions": {
    "A": {
      "mean_intra_device_hd_percent_across_devices": 5.8410099677585565,
      "pairs_per_device": 499500
    },
    "C": {
      "mean_intra_device_hd_percent_across_devices": 5.837903210149168,
      "pairs_per_device": 499500
    }
  }
}
```

## Analysis 04 — Inter-Device Hamming Distance

```json
{
  "method": "Exhaustive all-pairs cross-device comparison",
  "num_devices": 9,
  "unique_device_pairs": 36,
  "total_comparisons_all_regions": 72000000,
  "regions": {
    "A": {
      "mean_hd_percent": 49.56602694168939,
      "median_hd_percent": 49.523162841796875,
      "std_hd_percent": 0.39838511316683356
    },
    "C": {
      "mean_hd_percent": 49.59551522699992,
      "median_hd_percent": 49.584197998046875,
      "std_hd_percent": 0.3306337471165461
    }
  }
}
```

## Analysis 05 — Bit Stability

```json
{
  "stability_definition": "max(P(1), 1-P(1))",
  "thresholds": [
    0.99,
    0.995,
    0.999,
    0.9999
  ],
  "regions": {
    "A": {
      "mean_stability_across_devices": 0.9586454057481553
    },
    "C": {
      "mean_stability_across_devices": 0.9586824696858725
    }
  }
}
```

## Analysis 06 — Bit Bias / Cross-Device Uniformity

```json
[
  {
    "region": "A",
    "num_bits": 655360,
    "mean_cross_device_p1": 0.5003301659,
    "median_cross_device_p1": 0.5006666667,
    "mean_cross_device_std": 0.4376679902,
    "identical_all_devices": 114,
    "bias_ge_0.05": 522404,
    "bias_ge_0.10": 354700,
    "entropy_ge_0.99": 200128,
    "entropy_ge_0.95": 358027
  },
  {
    "region": "C",
    "num_bits": 131072,
    "mean_cross_device_p1": 0.5002155372,
    "median_cross_device_p1": 0.5001666667,
    "mean_cross_device_std": 0.437865181,
    "identical_all_devices": 19,
    "bias_ge_0.05": 104394,
    "bias_ge_0.10": 70745,
    "entropy_ge_0.99": 40159,
    "entropy_ge_0.95": 71845
  }
]
```

## Analysis 07 — Entropy / Min-Entropy

```json
[
  {
    "region": "A",
    "num_bits": 655360,
    "mean_cross_device_p1": 0.5003301659,
    "mean_shannon_entropy": 0.9188492459,
    "mean_min_entropy": 0.6780352557,
    "shannon_ge_0.99": 200128,
    "shannon_ge_0.95": 358027,
    "shannon_ge_0.90": 495428,
    "min_entropy_ge_0.99": 8086,
    "min_entropy_ge_0.95": 41307,
    "min_entropy_ge_0.90": 87611
  },
  {
    "region": "C",
    "num_bits": 131072,
    "mean_cross_device_p1": 0.5002155372,
    "mean_shannon_entropy": 0.9192758113,
    "mean_min_entropy": 0.678642688,
    "shannon_ge_0.99": 40159,
    "shannon_ge_0.95": 71845,
    "shannon_ge_0.90": 99024,
    "min_entropy_ge_0.99": 1557,
    "min_entropy_ge_0.95": 8106,
    "min_entropy_ge_0.90": 17434
  }
]
```

## Analysis 08 — Population-Level Bit-State Analysis

```json
{
  "regions": {
    "A": {
      "total_bits": 655360,
      "exact_100pct_common_same_value": 114,
      "all_9_stable_and_same_value_99pct": 342,
      "all_9_stable_with_both_values_present_99pct": 634721
    },
    "C": {
      "total_bits": 131072,
      "exact_100pct_common_same_value": 19,
      "all_9_stable_and_same_value_99pct": 80,
      "all_9_stable_with_both_values_present_99pct": 126997
    }
  }
}
```

## Analysis 09 — Stable-Bit Selection (candidate thresholds)

```json
{
  "candidate_thresholds": {
    "A": [
      {
        "region": "A",
        "threshold": 99.0,
        "threshold_fraction": 0.99,
        "total_bits": 655360,
        "common_stable_bits": 57658,
        "common_stable_percentage": 8.7979125977,
        "common_bits_with_device_variation": 57316,
        "common_bits_identical_all_devices": 342,
        "mean_common_pairwise_hd_bits": 28411.6666666667,
        "mean_common_pairwise_hd_percent": 49.2761917976,
        "median_common_pairwise_hd_percent": 49.1388879254,
        "mean_candidate_stability": 0.9995642214
      },
      {
        "region": "A",
        "threshold": 99.5,
        "threshold_fraction": 0.995,
        "total_bits": 655360,
        "common_stable_bits": 44006,
        "common_stable_percentage": 6.7147827148,
        "common_bits_with_device_variation": 43747,
        "common_bits_identical_all_devices": 259,
        "mean_common_pairwise_hd_bits": 21671.5,
        "mean_common_pairwise_hd_percent": 49.2466936327,
        "median_common_pairwise_hd_percent": 49.1421624324,
        "mean_candidate_stability": 0.9997909986
      },
      {
        "region": "A",
        "threshold": 99.9,
        "threshold_fraction": 0.999,
        "total_bits": 655360,
        "common_stable_bits": 26573,
        "common_stable_percentage": 4.0547180176,
        "common_bits_with_device_variation": 26414,
        "common_bits_identical_all_devices": 159,
        "mean_common_pairwise_hd_bits": 13083.0555555556,
        "mean_common_pairwise_hd_percent": 49.2343941428,
        "median_common_pairwise_hd_percent": 49.0083919768,
        "mean_candidate_stability": 0.9999605166
      },
      {
        "region": "A",
        "threshold": 99.99,
        "threshold_fraction": 0.9999,
        "total_bits": 655360,
        "common_stable_bits": 18639,
        "common_stable_percentage": 2.8440856934,
        "common_bits_with_device_variation": 18525,
        "common_bits_identical_all_devices": 114,
        "mean_common_pairwise_hd_bits": 9166.3888888889,
        "mean_common_pairwise_hd_percent": 49.1785443902,
        "median_common_pairwise_hd_percent": 49.0262353131,
        "mean_candidate_stability": 1.0
      }
    ],
    "C": [
      {
        "region": "C",
        "threshold": 99.0,
        "threshold_fraction": 0.99,
        "total_bits": 131072,
        "common_stable_bits": 11652,
        "common_stable_percentage": 8.8897705078,
        "common_bits_with_device_variation": 11572,
        "common_bits_identical_all_devices": 80,
        "mean_common_pairwise_hd_bits": 5727.0,
        "mean_common_pairwise_hd_percent": 49.1503604531,
        "median_common_pairwise_hd_percent": 49.1675248884,
        "mean_candidate_stability": 0.9995642977
      },
      {
        "region": "C",
        "threshold": 99.5,
        "threshold_fraction": 0.995,
        "total_bits": 131072,
        "common_stable_bits": 8904,
        "common_stable_percentage": 6.7932128906,
        "common_bits_with_device_variation": 8840,
        "common_bits_identical_all_devices": 64,
        "mean_common_pairwise_hd_bits": 4369.8888888889,
        "mean_common_pairwise_hd_percent": 49.0778177099,
        "median_common_pairwise_hd_percent": 49.0622192273,
        "mean_candidate_stability": 0.9997914551
      },
      {
        "region": "C",
        "threshold": 99.9,
        "threshold_fraction": 0.999,
        "total_bits": 131072,
        "common_stable_bits": 5373,
        "common_stable_percentage": 4.0992736816,
        "common_bits_with_device_variation": 5335,
        "common_bits_identical_all_devices": 38,
        "mean_common_pairwise_hd_bits": 2637.2777777778,
        "mean_common_pairwise_hd_percent": 49.0838968505,
        "median_common_pairwise_hd_percent": 49.115950121,
        "mean_candidate_stability": 0.99996156
      },
      {
        "region": "C",
        "threshold": 99.99,
        "threshold_fraction": 0.9999,
        "total_bits": 131072,
        "common_stable_bits": 3728,
        "common_stable_percentage": 2.8442382812,
        "common_bits_with_device_variation": 3709,
        "common_bits_identical_all_devices": 19,
        "mean_common_pairwise_hd_bits": 1830.2222222222,
        "mean_common_pairwise_hd_percent": 49.0939437291,
        "median_common_pairwise_hd_percent": 49.1684549356,
        "mean_candidate_stability": 1.0
      }
    ]
  }
}
```

## Analysis 10 — Filtered PUF Characterization

```json
[
  {
    "region": "A",
    "threshold": 99.0,
    "selected_bits": 57658,
    "genuine_mean_hd_percent": 0.0865091426,
    "impostor_mean_hd_percent": 49.2766348359,
    "separation_percent": 49.1901256933,
    "impostor_to_genuine_ratio": 569.6118740027
  },
  {
    "region": "A",
    "threshold": 99.5,
    "selected_bits": 44006,
    "genuine_mean_hd_percent": 0.0417593529,
    "impostor_mean_hd_percent": 49.247015762,
    "separation_percent": 49.2052564091,
    "impostor_to_genuine_ratio": 1179.3050496768
  },
  {
    "region": "A",
    "threshold": 99.9,
    "selected_bits": 26573,
    "genuine_mean_hd_percent": 0.007784008,
    "impostor_mean_hd_percent": 49.2344717148,
    "separation_percent": 49.2266877068,
    "impostor_to_genuine_ratio": 6325.0797979695
  },
  {
    "region": "A",
    "threshold": 99.99,
    "selected_bits": 18639,
    "genuine_mean_hd_percent": 0.0,
    "impostor_mean_hd_percent": 49.1785443902,
    "separation_percent": 49.1785443902,
    "impostor_to_genuine_ratio": null
  },
  {
    "region": "C",
    "threshold": 99.0,
    "selected_bits": 11652,
    "genuine_mean_hd_percent": 0.0860223938,
    "impostor_mean_hd_percent": 49.1512249442,
    "separation_percent": 49.0652025504,
    "impostor_to_genuine_ratio": 571.3770886228
  },
  {
    "region": "C",
    "threshold": 99.5,
    "selected_bits": 8904,
    "genuine_mean_hd_percent": 0.0422122582,
    "impostor_mean_hd_percent": 49.0784748746,
    "separation_percent": 49.0362626164,
    "impostor_to_genuine_ratio": 1162.6593077579
  },
  {
    "region": "C",
    "threshold": 99.9,
    "selected_bits": 5373,
    "genuine_mean_hd_percent": 0.0079988419,
    "impostor_mean_hd_percent": 49.0840178009,
    "separation_percent": 49.076018959,
    "impostor_to_genuine_ratio": 6136.3905087901
  },
  {
    "region": "C",
    "threshold": 99.99,
    "selected_bits": 3728,
    "genuine_mean_hd_percent": 0.0,
    "impostor_mean_hd_percent": 49.0939437291,
    "separation_percent": 49.0939437291,
    "impostor_to_genuine_ratio": null
  }
]
```

## Analysis 11 — Authentication Simulation (FAR/FRR/EER/AUC)

```json
[
  {
    "region": "A",
    "threshold": 99.0,
    "selected_bits": 57658,
    "genuine_mean_hd_percent": 0.1148621652,
    "impostor_mean_hd_percent": 49.2780475678,
    "eer_percent": 0.0,
    "eer_threshold_percent": 2.9484199938,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "A",
    "threshold": 99.5,
    "selected_bits": 44006,
    "genuine_mean_hd_percent": 0.059618416,
    "impostor_mean_hd_percent": 49.2467931141,
    "eer_percent": 0.0,
    "eer_threshold_percent": 2.463300459,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "A",
    "threshold": 99.9,
    "selected_bits": 26573,
    "genuine_mean_hd_percent": 0.0101616521,
    "impostor_mean_hd_percent": 49.2351649753,
    "eer_percent": 0.0,
    "eer_threshold_percent": 1.6294735258,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "A",
    "threshold": 99.99,
    "selected_bits": 18639,
    "genuine_mean_hd_percent": 0.0,
    "impostor_mean_hd_percent": 49.1785443902,
    "eer_percent": 0.0,
    "eer_threshold_percent": 0.0,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "C",
    "threshold": 99.0,
    "selected_bits": 11652,
    "genuine_mean_hd_percent": 0.1103852069,
    "impostor_mean_hd_percent": 49.1526845654,
    "eer_percent": 0.0,
    "eer_threshold_percent": 1.4074836938,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "C",
    "threshold": 99.5,
    "selected_bits": 8904,
    "genuine_mean_hd_percent": 0.070830539,
    "impostor_mean_hd_percent": 49.0818829864,
    "eer_percent": 0.0,
    "eer_threshold_percent": 1.2466307278,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "C",
    "threshold": 99.9,
    "selected_bits": 5373,
    "genuine_mean_hd_percent": 0.0163987219,
    "impostor_mean_hd_percent": 49.0839568211,
    "eer_percent": 0.0,
    "eer_threshold_percent": 0.5955704448,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  },
  {
    "region": "C",
    "threshold": 99.99,
    "selected_bits": 3728,
    "genuine_mean_hd_percent": 0.0,
    "impostor_mean_hd_percent": 49.0939437291,
    "eer_percent": 0.0,
    "eer_threshold_percent": 0.0,
    "roc_auc": 1.0,
    "minimum_total_error": 0.0
  }
]
```

## Notes for the report

- EER = 0% / AUC = 1.0 (if shown above) describes zero *observed* error on this 9-device dataset under these test conditions. It is not a claim of zero real-world authentication error.
- The final 4 KB mask and production authentication threshold must be chosen from this evidence, not hard-coded in advance.
- This summary should be regenerated after any change to the underlying dataset (e.g. after the Device-02 PUF-C recapture), and only after Analyses 01-11 have all been rerun on the frozen dataset.
- NOT IMPLEMENTED — none of Analyses 01-11 currently emit or propagate an explicit dataset_id/content checksum. This check only compares recorded device/reading counts, region bit counts, and threshold sets; it CANNOT detect e.g. an old Device-02 PUF-C result being silently combined with a new result of the same shape. Add a dataset_id to Analysis 01's output and propagate it through 02-11 for that stronger guarantee.
