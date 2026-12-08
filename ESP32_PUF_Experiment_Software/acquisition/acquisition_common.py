from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from acquisition.serial_client import (
    PUFSerialClient,
    DeviceInfo,
)

from common.config import (
    DATA_ROOT,
    PUF_A_START,
    PUF_A_SIZE,
    PUF_C_START,
    PUF_C_SIZE,
    TOTAL_PUF_SIZE,
)


# ---------------------------------------------------------------------------
# Windows filesystem retry configuration
# ---------------------------------------------------------------------------

# Windows, OneDrive, antivirus software, indexing services, or other
# processes can briefly hold a newly-created file/directory open.
#
# A transient PermissionError during an atomic commit should not destroy
# an otherwise valid PUF reading.
ATOMIC_REPLACE_ATTEMPTS = 5
ATOMIC_REPLACE_DELAY_SECONDS = 2.0


def _replace_with_retry(
    source: Path,
    target: Path,
    *,
    attempts: int = ATOMIC_REPLACE_ATTEMPTS,
    delay_seconds: float = ATOMIC_REPLACE_DELAY_SECONDS,
) -> None:
    """
    Replace source with target.

    A transient Windows PermissionError is retried several times.
    Any other exception is immediately propagated.
    """

    last_error: PermissionError | None = None

    for attempt in range(
        1,
        attempts + 1,
    ):

        try:
            source.replace(target)
            return

        except PermissionError as error:

            last_error = error

            if attempt >= attempts:
                break

            print(
                f"\n    [FILESYSTEM] PermissionError "
                f"while committing '{target.name}' "
                f"(attempt {attempt}/{attempts})."
            )

            print(
                f"    Waiting "
                f"{delay_seconds:.1f}s before retry..."
            )

            time.sleep(
                delay_seconds
            )

    raise PermissionError(
        f"Could not atomically commit "
        f"'{source}' to '{target}' "
        f"after {attempts} attempts."
    ) from last_error


def atomic_write(
    path: Path,
    data: bytes,
) -> None:

    tmp = path.with_suffix(
        path.suffix + ".tmp"
    )

    with tmp.open(
        "wb"
    ) as f:

        f.write(data)
        f.flush()

    _replace_with_retry(
        tmp,
        path,
    )


def atomic_json(
    path: Path,
    obj: dict,
) -> None:

    tmp = path.with_suffix(
        path.suffix + ".tmp"
    )

    with tmp.open(
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            obj,
            f,
            indent=2,
            sort_keys=True,
        )

        f.write("\n")
        f.flush()

    _replace_with_retry(
        tmp,
        path,
    )


def validate_blocks(
    blocks: dict[str, bytes],
) -> None:

    if set(blocks.keys()) != {
        "A",
        "C",
    }:
        raise ValueError(
            f"Unexpected regions: "
            f"{sorted(blocks.keys())}"
        )

    if len(blocks["A"]) != PUF_A_SIZE:
        raise ValueError(
            f"Region A size error: "
            f"{len(blocks['A'])} != "
            f"{PUF_A_SIZE}"
        )

    if len(blocks["C"]) != PUF_C_SIZE:
        raise ValueError(
            f"Region C size error: "
            f"{len(blocks['C'])} != "
            f"{PUF_C_SIZE}"
        )

    total = (
        len(blocks["A"])
        + len(blocks["C"])
    )

    if total != TOTAL_PUF_SIZE:
        raise ValueError(
            f"Total PUF size error: "
            f"{total} != "
            f"{TOTAL_PUF_SIZE}"
        )


def next_reading_number(
    condition_dir: Path,
) -> int:

    numbers = []

    if condition_dir.exists():

        for path in condition_dir.glob(
            "reading_*"
        ):

            if not path.is_dir():
                continue

            try:
                numbers.append(
                    int(
                        path.name.split("_")[1]
                    )
                )

            except (
                IndexError,
                ValueError,
            ):
                pass

    return max(
        numbers,
        default=0,
    ) + 1


def count_valid_readings(
    condition_dir: Path,
) -> int:

    count = 0

    if not condition_dir.exists():
        return 0

    for reading_dir in condition_dir.glob(
        "reading_*"
    ):

        if not reading_dir.is_dir():
            continue

        a = reading_dir / "A.bin"
        c = reading_dir / "C.bin"
        meta = reading_dir / "metadata.json"

        if not (
            a.exists()
            and c.exists()
            and meta.exists()
        ):
            continue

        if a.stat().st_size != PUF_A_SIZE:
            continue

        if c.stat().st_size != PUF_C_SIZE:
            continue

        count += 1

    return count


def update_device_metadata(
    device_dir: Path,
    info: DeviceInfo,
) -> None:

    software_count = count_valid_readings(
        device_dir / "software_reset"
    )

    deep_sleep_count = count_valid_readings(
        device_dir / "deep_sleep"
    )

    total_readings = (
        software_count
        + deep_sleep_count
    )

    metadata = {
        "chip_model": "ESP32-D0WDQ6",

        "chip_revision": (
            info.chip_revision
        ),

        "cpu_mhz": (
            info.cpu_mhz
        ),

        "device_id": (
            device_dir.name
        ),

        "efuse_mac": (
            info.mac
        ),

        "firmware": (
            info.firmware_version
        ),

        "memory_map_revision": (
            "v2.3"
        ),

        "readings": {
            "software_reset": (
                software_count
            ),
            "deep_sleep": (
                deep_sleep_count
            ),
        },

        "regions": {
            "A": {
                "start": (
                    f"0x{PUF_A_START:08X}"
                ),
                "size_bytes": (
                    PUF_A_SIZE
                ),
            },

            "C": {
                "start": (
                    f"0x{PUF_C_START:08X}"
                ),
                "size_bytes": (
                    PUF_C_SIZE
                ),
            },
        },

        "synthetic": False,

        "total_readings": (
            total_readings
        ),

        "total_bytes": (
            total_readings
            * TOTAL_PUF_SIZE
        ),

        "updated_unix": (
            time.time()
        ),
    }

    atomic_json(
        device_dir / "metadata.json",
        metadata,
    )


def get_next_measurement_id(
    data_root: Path = DATA_ROOT,
) -> int:

    data_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    counter_file = (
        data_root
        / "measurement_counter.json"
    )

    current_val = 0

    if counter_file.exists():

        try:

            with counter_file.open(
                "r",
                encoding="utf-8",
            ) as f:

                data = json.load(f)

                current_val = int(
                    data.get(
                        "last_measurement_id",
                        0,
                    )
                )

        except Exception:

            current_val = 0

    next_val = (
        current_val + 1
    )

    atomic_json(
        counter_file,
        {
            "last_measurement_id": (
                next_val
            ),
            "updated_unix": (
                time.time()
            ),
        },
    )

    return next_val


def save_reading(
    client: PUFSerialClient,
    condition_dir: Path,
    condition: str,
    device_id: str,
    info: DeviceInfo,
) -> str:

    condition_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    reading_number = (
        next_reading_number(
            condition_dir
        )
    )

    reading_name = (
        f"reading_{reading_number:04d}"
    )

    final_dir = (
        condition_dir
        / reading_name
    )

    temp_dir = (
        condition_dir
        / f".{reading_name}.tmp"
    )

    if temp_dir.exists():

        shutil.rmtree(
            temp_dir,
            ignore_errors=True,
        )

    temp_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # One measurement ID represents one logical reading.
    #
    # read_all() may retry the transport transaction internally, but it
    # deliberately reuses this same ID for all retries.
    measurement_id = (
        get_next_measurement_id()
    )

    try:

        # Strict CRC-verified READ_ALL.
        #
        # CRC mismatch / timeout recovery is handled inside read_all().
        blocks = client.read_all(
            measurement_id
        )

        # Final size validation before anything can be committed.
        validate_blocks(
            blocks
        )

        atomic_write(
            temp_dir / "A.bin",
            blocks["A"],
        )

        atomic_write(
            temp_dir / "C.bin",
            blocks["C"],
        )

        metadata = {
            "boot_counter": (
                info.boot_counter
            ),

            "chip_model": (
                "ESP32-D0WDQ6"
            ),

            "chip_revision": (
                info.chip_revision
            ),

            "condition": (
                condition
            ),

            "crc32_verified": True,

            "device_id": (
                device_id
            ),

            "efuse_mac": (
                info.mac
            ),

            "firmware": (
                info.firmware_version
            ),

            "measurement_id": (
                measurement_id
            ),

            "memory_map_revision": (
                "v2.3"
            ),

            "reading_id": (
                reading_name
            ),

            "reading_number": (
                reading_number
            ),

            "regions": {
                "A": {
                    "start": (
                        f"0x{PUF_A_START:08X}"
                    ),
                    "size_bytes": (
                        PUF_A_SIZE
                    ),
                },

                "C": {
                    "start": (
                        f"0x{PUF_C_START:08X}"
                    ),
                    "size_bytes": (
                        PUF_C_SIZE
                    ),
                },
            },

            "reset_reason": (
                info.reset_reason
            ),

            "sleep_counter": (
                info.sleep_counter
            ),

            "timestamp_unix": (
                time.time()
            ),

            "validation_status": (
                "PASSED"
            ),

            "wakeup_cause": (
                info.wakeup_cause
            ),
        }

        atomic_json(
            temp_dir
            / "metadata.json",
            metadata,
        )

        # Commit the COMPLETE reading directory atomically.
        #
        # If Windows temporarily locks the directory, retry instead of
        # immediately terminating the overnight acquisition.
        _replace_with_retry(
            temp_dir,
            final_dir,
        )

        return reading_name

    except Exception:

        # Never leave an incomplete reading behind.
        shutil.rmtree(
            temp_dir,
            ignore_errors=True,
        )

        raise


def connect_ready(
    port: str,
    baud: int,
    timeout: float = 10.0,
) -> PUFSerialClient:

    client = PUFSerialClient(
        port,
        baud,
    )

    try:

        time.sleep(0.3)

        client.ser.reset_input_buffer()

        client._rx.clear()

        client.wait_for_ready(
            timeout=timeout
        )

        return client

    except Exception:

        client.close()

        raise


def reconnect(
    port: str,
    baud: int,
    wait_seconds: float,
) -> PUFSerialClient:

    time.sleep(
        wait_seconds
    )

    deadline = (
        time.monotonic()
        + 20.0
    )

    while (
        time.monotonic()
        < deadline
    ):

        client = None

        try:

            client = PUFSerialClient(
                port,
                baud,
                timeout=1.0,
            )

            time.sleep(0.3)

            client.ser.reset_input_buffer()

            client._rx.clear()

            client.wait_for_ready(
                timeout=3.0
            )

            return client

        except Exception:

            if client is not None:
                client.close()

            time.sleep(0.3)

    raise TimeoutError(
        f"ESP32 on {port} did not "
        "reconnect within 20 seconds."
    )