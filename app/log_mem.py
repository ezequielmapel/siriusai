import os
import psutil

def log_mem(label: str):
    rss_mb = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
    print(f"[MEM] {label}: {rss_mb:.1f} MB", flush=True)