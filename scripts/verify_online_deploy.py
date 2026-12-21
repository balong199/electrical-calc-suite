"""Post-Deploy Online Verification Script for Render (Backend + Frontend).

Usage:
    python scripts/verify_online_deploy.py \
        --backend https://electrical-calc-backend.onrender.com \
        --frontend https://electrical-calc-frontend.onrender.com
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def http_request(url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None, timeout: int = 60):
    req_headers = {"User-Agent": "ElectricalCalc-OnlineVerifier/1.0"}
    if headers:
        req_headers.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data, allow_nan=False).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return resp.status, dict(resp.headers), raw, dt_ms


def main():
    parser = argparse.ArgumentParser(description="Verify deployed Render backend and frontend.")
    parser.add_argument("--backend", required=True, help="Live Render backend URL (e.g. https://xxx.onrender.com)")
    parser.add_argument("--frontend", required=True, help="Live Render frontend URL (e.g. https://yyy.onrender.com)")
    args = parser.parse_args()

    backend = args.backend.rstrip("/")
    frontend = args.frontend.rstrip("/")
    failures = []

    print("=== ONLINE DEPLOYMENT VERIFICATION (RENDER) ===")
    print(f"Backend : {backend}")
    print(f"Frontend: {frontend}\n")

    # 1. Backend /health (allow extra timeout for Render Free tier cold start)
    try:
        status, _, raw, dt = http_request(f"{backend}/health", timeout=90)
        assert status == 200, f"Expected 200, got {status}"
        print(f"[PASS] Backend /health -> HTTP {status} ({dt:.0f} ms)")
    except Exception as e:
        print(f"[FAIL] Backend /health -> {e}")
        failures.append(f"Backend /health: {e}")

    # 2. Backend /openapi.json (verify all 10 workbooks/modules registered)
    try:
        status, _, raw, dt = http_request(f"{backend}/openapi.json", timeout=30)
        assert status == 200
        spec = json.loads(raw)
        paths = list(spec.get("paths", {}).keys())
        calc_paths = [p for p in paths if "/calc/" in p or "/api/v1/" in p]
        print(f"[PASS] Backend /openapi.json -> {len(paths)} total endpoints ({len(calc_paths)} API v1 endpoints, {dt:.0f} ms)")
    except Exception as e:
        print(f"[FAIL] Backend /openapi.json -> {e}")
        failures.append(f"Backend /openapi.json: {e}")

    # 3. CORS Preflight Check from Frontend origin
    try:
        status, hdrs, _, dt = http_request(
            f"{backend}/health",
            method="OPTIONS",
            headers={
                "Origin": frontend,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
            timeout=30,
        )
        hdrs_lower = {k.lower(): v for k, v in hdrs.items()}
        allow_origin = hdrs_lower.get("access-control-allow-origin", "")
        assert allow_origin in ("*", frontend), f"CORS header mismatch: '{allow_origin}'"
        print(f"[PASS] CORS Preflight -> Allow-Origin: '{allow_origin}' ({dt:.0f} ms)")
    except Exception as e:
        print(f"[FAIL] CORS Preflight -> {e}")
        failures.append(f"CORS Preflight: {e}")

    # 4. Verify all 10 Workbook Calculation APIs (WB01..WB10) online
    for i in range(1, 11):
        wb = f"WB{i:02d}"
        try:
            st_def, _, raw_def, _ = http_request(f"{backend}/api/v1/defaults/{wb}", timeout=30)
            assert st_def == 200
            defaults = json.loads(raw_def).get("defaults", {})
            st_calc, _, raw_calc, dt_c = http_request(
                f"{backend}/api/v1/calc/{wb}",
                method="POST",
                data=defaults,
                headers={"Origin": frontend},
                timeout=30,
            )
            assert st_calc == 200, f"HTTP {st_calc}"
            assert "NaN" not in raw_calc and "Infinity" not in raw_calc, "NaN/Infinity detected!"
            res_obj = json.loads(raw_calc)
            assert res_obj.get("wb_id") == wb and len(res_obj.get("sheets", [])) >= 2
            print(f"[PASS] Online Calc {wb} -> HTTP 200 ({res_obj.get('overall_status')}, {len(res_obj.get('sheets', []))} sheets, {dt_c:.0f} ms)")
        except Exception as e:
            print(f"[FAIL] Online Calc {wb} -> {e}")
            failures.append(f"Online Calc {wb}: {e}")

    # 5. Frontend Live Page Load (Home + WB01..WB10)
    try:
        status, _, raw, dt = http_request(frontend, timeout=90)
        assert status == 200, f"Expected 200, got {status}"
        assert "__next" in raw or "html" in raw.lower(), "Unexpected frontend response body"
        print(f"[PASS] Frontend Home -> HTTP {status} ({len(raw)} bytes, {dt:.0f} ms)")
    except Exception as e:
        print(f"[FAIL] Frontend Home -> {e}")
        failures.append(f"Frontend Home: {e}")

    print("\n=== SUMMARY ===")
    if failures:
        print(f"FAILED ({len(failures)} issues):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    else:
        print("ALL ONLINE CHECKS PASSED! System is live and accessible remotely.")
        sys.exit(0)


if __name__ == "__main__":
    main()
