import requests
import os
import concurrent.futures
import time
import signal
import sys

# Constants
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "MediBangPaintAndroid/22.3 SDKVersion 35",
    "x-medibang-app-key": "Fj36smELpN-TGgSO8vTE6Aso6iG4t5V9",
    "x-medibang-api-key": "26012147d97e4d34e442d4815474b6174ad3cdmW"
}
BODY = '{"body":{"multiBrushSupported":"true"}}'
URL_TEMPLATE = "https://medibang.com/drive-api/v1/materials/brushes/{}/"
OUT_DIR = "out"
MAX_WORKERS = 20  # Increase parallelism
BATCH_SIZE = 1000

# Ensure output directory exists
if not os.path.exists(OUT_DIR):
    os.makedirs(OUT_DIR)

# Global flag for graceful shutdown
running = True

def signal_handler(sig, frame):
    global running
    print("\nInterrupt received, stopping...")
    running = False

signal.signal(signal.SIGINT, signal_handler)

def download_brush(brush_id):
    if not running:
        return None

    url = URL_TEMPLATE.format(brush_id)
    file_path = os.path.join(OUT_DIR, f"{brush_id}.json")

    # Skip if already downloaded
    if os.path.exists(file_path):
        return f"Skipped {brush_id} (Already exists)"

    try:
        # Use a session or simple request? Simple request is easier for threading here
        # unless we pass session around. requests.post creates a new connection each time
        # if not using session, but ThreadPoolExecutor threads reuse connections?
        # Actually requests.Session is not thread-safe if shared directly without care,
        # but creating one per thread is good. For simplicity, we'll just use requests.post
        # or we could use a thread-local session.

        response = requests.post(url, headers=HEADERS, data=BODY, timeout=10)

        if response.status_code == 200:
            with open(file_path, "w", encoding='utf-8') as f:
                f.write(response.text)
            return f"Saved {brush_id}"
        elif response.status_code in [403, 404]:
            # Do not save, just skip
            return None # f"Skipped {brush_id} (Status {response.status_code})"
        else:
            return f"Error {brush_id}: {response.status_code}"
    except Exception as e:
        return f"Exception {brush_id}: {e}"

def process_batch(executor, batch_ids):
    futures = {executor.submit(download_brush, bid): bid for bid in batch_ids}
    results = []
    for future in concurrent.futures.as_completed(futures):
        if not running:
            executor.shutdown(wait=False, cancel_futures=True)
            break
        try:
            res = future.result()
            if res:
                results.append(res)
        except Exception as e:
            results.append(f"Future Exception: {e}")
    return results

def main():
    # Define ranges
    # Range 1: 606753 to 606800 (inclusive)
    range1 = range(606753, 606800 + 1)

    # Range 2: 73216963 to 75719067 (inclusive)
    range2 = range(73216963, 75719067 + 1)

    # We will process range1 first, then range2
    # We will generate IDs lazily for range2 to avoid memory issues

    print(f"Starting download...")
    print(f"Range 1: {len(range1)} items")
    print(f"Range 2: {len(range2)} items")

    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Process Range 1
        print("Processing Range 1...")
        results = process_batch(executor, list(range1))
        for res in results:
            print(res)

        if not running:
            return

        # Process Range 2
        print("Processing Range 2...")
        # Since range2 is large, we chunk it
        chunk = []
        count = 0
        total_range2 = len(range2)

        for brush_id in range2:
            if not running:
                break

            chunk.append(brush_id)
            if len(chunk) >= BATCH_SIZE:
                results = process_batch(executor, chunk)
                # Print progress (optional, maybe too verbose)
                # for res in results: print(res)
                # Just print summary of batch
                saved_count = sum(1 for r in results if r and r.startswith("Saved"))
                count += len(chunk)
                print(f"Processed {count}/{total_range2} (Saved {saved_count} in this batch)")
                chunk = []

        # Process remaining
        if chunk and running:
            results = process_batch(executor, chunk)
            saved_count = sum(1 for r in results if r and r.startswith("Saved"))
            count += len(chunk)
            print(f"Processed {count}/{total_range2} (Saved {saved_count} in this batch)")

    print("Done.")

if __name__ == "__main__":
    main()
