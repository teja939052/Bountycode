"""Run externally: python scripts/render-health-monitor.py
Stop with Ctrl+C. Uses only Python standard library.
This is a diagnostic monitor, not an always-on hosting guarantee.
"""
import argparse
import datetime
import time
import urllib.request
import urllib.error

URL = "https://bountycode-api.onrender.com/health/ready"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=int, default=300)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.interval < 60:
        parser.error("Use an interval of at least 60 seconds.")
    while True:
        started = time.monotonic()
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        ok = False
        try:
            with urllib.request.urlopen(URL, timeout=120) as response:
                ok = response.status == 200
                print(f"{stamp} HTTP {response.status} ({time.monotonic()-started:.1f}s)", flush=True)
        except (OSError, urllib.error.URLError) as exc:
            print(f"{stamp} readiness check failed: {exc}", flush=True)
        if args.once:
            return 0 if ok else 1
        time.sleep(max(0, args.interval - (time.monotonic()-started)))

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
