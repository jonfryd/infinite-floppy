"""Read the NVIDIA board's energy counter directly. No sampling or TDP estimates."""

import ctypes
import os


class Meter:
    def __init__(self):
        self.lib = None
        self.name = None
        self.handle = ctypes.c_void_p()
        try:
            nvml = ctypes.CDLL("libnvidia-ml.so.1")
            if nvml.nvmlInit_v2():
                return
            self.lib = nvml
            device = int(os.getenv("CUDA_VISIBLE_DEVICES", "0").split(",")[0])
            if nvml.nvmlDeviceGetHandleByIndex_v2(device, ctypes.byref(self.handle)):
                return
            name = ctypes.create_string_buffer(128)
            if not nvml.nvmlDeviceGetName(self.handle, name, len(name)):
                self.name = name.value.decode("utf-8", "replace")
        except (AttributeError, OSError, ValueError):
            pass

    def millijoules(self):
        if not self.lib or not self.handle.value:
            return None
        value = ctypes.c_ulonglong()
        try:
            if not self.lib.nvmlDeviceGetTotalEnergyConsumption(
                self.handle, ctypes.byref(value)
            ):
                return value.value
        except AttributeError:
            pass
        return None

    def close(self):
        if self.lib:
            self.lib.nvmlShutdown()
            self.lib = None


def charge(before, after, rate):
    energy = None
    if before is not None and after is not None and after > before:
        energy = (after - before) / 3_600_000  # mJ -> Wh
    return {
        "api_usd": 0.0,
        "gpu_wh": round(energy, 4) if energy is not None else None,
        "usd_per_kwh": rate,
        "estimated_gpu_usd": round(energy * rate / 1000, 7)
        if energy is not None
        else None,
    }
