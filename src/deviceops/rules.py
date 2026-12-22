from dataclasses import dataclass

@dataclass(frozen=True)
class DiskThresholds:
    warn_below: float = 15.0
    fail_below: float = 8.0
    warn_clear_at: float = 18.0
    fail_clear_at: float = 10.0
    version: str = "disk-v1"

def free_percent(free_bytes, total_bytes):
    return free_bytes / total_bytes * 100

def evaluate_disk(free_bytes, total_bytes, thresholds=DiskThresholds(), previous_status=None):
    """Return (status, percent_free, reason)."""
    if (type(free_bytes) is not int or type(total_bytes) is not int
            or total_bytes <= 0 or free_bytes < 0 or free_bytes > total_bytes):
        return "unknown", None, "Invalid disk measurements"

    pct = free_percent(free_bytes, total_bytes)

    if previous_status == "fail" and pct < thresholds.fail_clear_at:
        return "fail", pct, "Still below fail recovery threshold"
    if previous_status in ("warn", "fail") and pct < thresholds.warn_clear_at:
        if pct < thresholds.fail_below:
            return "fail", pct, "Below fail threshold"
        return "warn", pct, "Still below warn recovery threshold"

    if pct < thresholds.fail_below:
        return "fail", pct, "Below fail threshold"
    if pct < thresholds.warn_below:
        return "warn", pct, "Below warn threshold"
    return "pass", pct, "Above warn threshold"