"""Black-box verification of a running TraceLens server (native or Docker).

Usage:  python tests/e2e/verify_api.py http://127.0.0.1:8502 [--out results.json]
Standard library only, so it runs from any host Python without the project venv.

Prediction tolerance (justified in docs/EVIDENCE.md):
  * verdict, top artifact category and evidence-region count must match exactly;
  * ai_probability and artifact_score must be within ABS_TOL = 1e-3 of the baseline.
  The recorded SageMaker GPU (torch 2.8) vs Intel-Mac CPU (torch 2.2.2) drift was ~1e-6.
  Different CPU kernels (MKL/oneDNN on Linux vs Accelerate on macOS) can add more,
  so 1e-3 leaves headroom while staying far below the smallest decision margin of the
  baseline images (|0.0784 - 0.5141| = 0.436), so a pass cannot hide a flipped verdict.
  Differences above WARN_TOL = 1e-4 are reported as warnings, not hidden.
"""

import argparse
import io
import json
import re
import struct
import sys
import time
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "outputs" / "vlm" / "step78_live_crops"
ABS_TOL = 1e-3
WARN_TOL = 1e-4

# Baseline = values recorded on SageMaker GPU in outputs/vlm/step78_live_crops/summary.json
BASELINE = {
    "image_17_original.png": {"verdict": "AI-generated", "ai_probability": 0.9669132828712463,
                              "artifact_category": "Edge / shape inconsistency",
                              "artifact_score": 0.9620969295501709, "evidence_regions": 1},
    "image_0_original.png": {"verdict": "Authentic", "ai_probability": 0.07837976515293121,
                             "artifact_category": "Symbol / text inconsistency",
                             "artifact_score": 0.7367660999298096, "evidence_regions": 0},
}

# The baseline records the verdict labels used before 2026-12-10. The API now returns these display labels for
# the same decision rule (score >= threshold); the saved research record is not edited.
VERDICT_LABELS = {"AI-generated": "Flagged as AI-generated", "Authentic": "Not flagged as AI-generated"}

results = []


def record(name, ok, detail=""):
    status = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
    results.append({"check": name, "status": status, "detail": detail})
    print(f"{status}  {name}" + (f"  — {detail}" if detail else ""), flush=True)


def request(url, data=None, headers=None, method=None, timeout=300):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body, status, ctype = resp.read(), resp.status, resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as err:
        body, status, ctype = err.read(), err.code, err.headers.get("Content-Type", "")
    return status, body, ctype, time.perf_counter() - start


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    out = io.BytesIO()
    for name, value in fields.items():
        out.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    for name, (filename, content, ctype) in files.items():
        out.write(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{filename}\"\r\n"
                  f"Content-Type: {ctype}\r\n\r\n".encode())
        out.write(content + b"\r\n")
    out.write(f"--{boundary}--\r\n".encode())
    return out.getvalue(), {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def analyze(base, filename, content, ctype="image/png", include_vlm="false", fields=None):
    data, headers = multipart(fields if fields is not None else {"include_vlm": include_vlm},
                              {"file": (filename, content, ctype)} if content is not None else {})
    return request(f"{base}/api/analyze", data=data, headers=headers, method="POST")


def png_bytes(width, height):
    """Minimal valid black RGB PNG (no Pillow needed)."""
    raw = b"".join(b"\x00" + b"\x00" * (width * 3) for _ in range(height))
    def chunk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("--out")
    parser.add_argument("--ready-timeout", type=float, default=300)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    base = args.base.rstrip("/")
    metrics = {}

    # Liveness vs readiness
    status, body, _, _ = request(f"{base}/api/health")
    health = json.loads(body) if status == 200 else {}
    record("liveness /api/health returns 200", status == 200, json.dumps(health))
    record("VLM disabled by default", health.get("vlm_enabled") is False)
    status, body, _, _ = request(f"{base}/api/ready")
    metrics["ready_state_at_first_probe"] = json.loads(body).get("state")
    start = time.perf_counter()
    while status != 200 and time.perf_counter() - start < args.ready_timeout:
        time.sleep(1)
        status, body, _, _ = request(f"{base}/api/ready")
    ready = json.loads(body)
    metrics["seconds_waited_for_ready"] = round(time.perf_counter() - start, 1)
    metrics["warmup_seconds"] = ready.get("warmup_seconds")
    record("readiness /api/ready returns 200 (models loaded + inference ran)",
           status == 200 and ready.get("ready") is True and ready.get("cv_loaded") is True,
           f"first probe state={metrics['ready_state_at_first_probe']}; final={json.dumps(ready)}")

    # Frontend and its assets
    status, body, ctype, _ = request(f"{base}/")
    record("GET / serves the React index", status == 200 and "text/html" in ctype, f"HTTP {status} {ctype}")
    assets = re.findall(r'(?:src|href)="\./?([^"]+\.(?:js|css|svg))"', body.decode("utf-8", "replace"))
    for asset in assets:
        s, b, c, _ = request(f"{base}/{asset}")
        record(f"GET /{asset}", s == 200 and len(b) > 0, f"HTTP {s} {c} {len(b)} bytes")
    record("index references JS and CSS bundles", any(a.endswith(".js") for a in assets) and any(a.endswith(".css") for a in assets), str(assets))

    # Real images vs recorded baseline
    for i, (name, expected) in enumerate(BASELINE.items()):
        content = (SAMPLES / name).read_bytes()
        status, body, _, seconds = analyze(base, name, content)
        if i == 0:
            metrics["first_analyze_request_seconds"] = round(seconds, 3)
        if status != 200:
            record(f"{name}: analyze 200", False, f"HTTP {status} {body[:200]!r}")
            continue
        got = json.loads(body)
        record(f"{name}: analyze 200", True, f"{seconds:.2f}s, server inference_seconds={got.get('inference_seconds')}")
        want = dict(expected, verdict=VERDICT_LABELS[expected["verdict"]])
        for key in ("verdict", "artifact_category", "evidence_regions"):
            record(f"{name}: {key} matches baseline", got[key] == want[key], f"got {got[key]!r}, baseline {want[key]!r}")
        for key in ("ai_probability", "artifact_score"):
            diff = abs(got[key] - expected[key])
            ok = diff <= ABS_TOL
            record(f"{name}: {key} within {ABS_TOL:g}", ok, f"got {got[key]:.7f}, baseline {expected[key]:.7f}, |diff|={diff:.2e}")
            if ok and diff > WARN_TOL:
                record(f"{name}: {key} drift above {WARN_TOL:g}", None, f"|diff|={diff:.2e}")
            metrics.setdefault("prediction_abs_diffs", {})[f"{name}:{key}"] = diff
        record(f"{name}: evidence images are data URIs",
               all(str(got[k]).startswith("data:image/png;base64,") for k in ("evidence_image", "evidence_probability_map", "evidence_boundaries")))

    # Warm latency
    content = (SAMPLES / "image_17_original.png").read_bytes()
    timings = []
    for _ in range(args.repeats):
        status, _, _, seconds = analyze(base, "image_17_original.png", content)
        timings.append(round(seconds, 3))
    metrics["warm_request_seconds"] = timings
    metrics["warm_request_median_seconds"] = sorted(timings)[len(timings) // 2]
    record(f"{args.repeats} warm requests succeed", status == 200, f"seconds={timings}")

    # VLM requested on a VLM-disabled server
    status, body, _, _ = analyze(base, "image_0_original.png", (SAMPLES / "image_0_original.png").read_bytes(), include_vlm="true")
    got = json.loads(body) if status == 200 else {}
    record("VLM requested: CV result still returned with explicit vlm_error",
           status == 200 and got.get("vlm_invoked") is False and "disabled" in str(got.get("vlm_error")), str(got.get("vlm_error")))

    # Invalid inputs
    cases = [
        ("text/plain upload -> 415", ("notes.txt", b"hello", "text/plain"), 415),
        ("empty file -> 400", ("empty.png", b"", "image/png"), 400),
        ("corrupt PNG bytes -> 400", ("corrupt.png", b"not really a png", "image/png"), 400),
        ("21 MB upload -> 413", ("big.png", b"\x00" * (21 * 1024 * 1024), "image/png"), 413),
        ("5000x5000 (25 MP) PNG -> 413", ("huge.png", png_bytes(5000, 5000), "image/png"), 413),
    ]
    for label, (fname, content, ctype), expected in cases:
        status, body, _, _ = analyze(base, fname, content, ctype)
        record(label, status == expected, f"HTTP {status} {body[:90].decode('utf-8', 'replace')}")
    status, body, _, _ = analyze(base, None, None, fields={"include_vlm": "false"})
    record("missing file field -> 422", status == 422, f"HTTP {status}")

    status, body, _, _ = request(f"{base}/api/health")
    record("server still healthy after invalid inputs", status == 200)

    failed = sum(r["status"] == "FAIL" for r in results)
    summary = {"base": base, "passed": sum(r["status"] == "PASS" for r in results), "failed": failed,
               "warnings": sum(r["status"] == "WARN" for r in results), "metrics": metrics, "results": results}
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(summary, indent=2))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
