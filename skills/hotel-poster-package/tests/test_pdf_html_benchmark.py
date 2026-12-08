#!/usr/bin/env python3
from __future__ import annotations
import json, os, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = pathlib.Path(__file__).with_name("pdf-html-benchmark-cases.json")
REGISTRY = ROOT / "references/layout-capability-registry-v2.json"
PDF_ROOT = pathlib.Path(os.environ.get("POSTER_BENCHMARK_PDF_ROOT", str(pathlib.Path.home() / "Desktop/线框图包"))).expanduser()
HTML_ROOT = pathlib.Path(os.environ.get("POSTER_BENCHMARK_HTML_ROOT", str(pathlib.Path.home() / "Desktop/套餐"))).expanduser()

def main() -> int:
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))["candidate_sets"]
    failures = []
    missing_inputs = []
    for case in cases:
        pdf, html = PDF_ROOT / case["pdf"], HTML_ROOT / case["html"]
        if not pdf.is_file() or not html.is_file():
            failures.append(f"{case['id']}: source pair missing")
            missing_inputs.append({"id": case["id"], "pdf": str(pdf), "pdf_exists": pdf.is_file(), "html": str(html), "html_exists": html.is_file()})
            continue
        text = html.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r"package-([A-N])(?:-|\.)", text, flags=re.I)
        actual = match.group(1).upper() if match else ""
        if actual != case["layout"]:
            failures.append(f"{case['id']}: HTML gold changed from {case['layout']} to {actual or 'unknown'}")
        candidates = {str(value).upper() for value in registry[case["relation"]]}
        if case["layout"] not in candidates:
            failures.append(f"{case['id']}: gold {case['layout']} absent from candidates {sorted(candidates)}")
    print(json.dumps({"status":"passed" if not failures else "failed","cases":len(cases),"failures":failures,"missing_inputs":missing_inputs,"input_roots":{"pdf":str(PDF_ROOT),"html":str(HTML_ROOT)},"input_configuration":"POSTER_BENCHMARK_PDF_ROOT / POSTER_BENCHMARK_HTML_ROOT; missing files fail, never skip"}, ensure_ascii=False, indent=2))
    return 0 if not failures else 2

def load_tests(loader, tests, pattern):
    """Run this script's original cases, including its failure exit status."""
    import unittest

    def run_existing_cases():
        result = main()
        if result not in (None, 0):
            raise AssertionError(f"test_pdf_html_benchmark.py: regression exit status {result}")

    tests.addTest(unittest.FunctionTestCase(run_existing_cases, description=__name__))
    return tests


if __name__ == "__main__": raise SystemExit(main())
