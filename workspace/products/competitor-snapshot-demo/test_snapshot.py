"""Acceptance tests for demo #7 per brief-demo-opp7.md."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import build_snapshot as bs


def test_competitor_count_and_sources():
    assert 5 <= len(bs.COMPETITORS) <= 10
    for name, target, pricing, free, url, kind in bs.COMPETITORS:
        assert url.startswith("http"), name
        assert "$" in pricing or "No published price" in pricing, name
        assert kind.strip(), name


def test_changes_sourced_or_explicit_none():
    assert len(bs.CHANGES) >= 3
    for text, url, date in bs.CHANGES:
        assert url.startswith("http")
        assert date


def test_so_what_falsifiable_and_tied():
    assert len(bs.SO_WHAT) >= 3
    for text, tie in bs.SO_WHAT:
        assert len(text) > 80
        assert tie.strip()


def test_build_outputs_exist_and_pdf_valid():
    r = subprocess.run([sys.executable, str(HERE / "build_snapshot.py")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    md = HERE / "sample-snapshot-competitor-monitoring.md"
    pdf = HERE / "sample-snapshot-competitor-monitoring.pdf"
    assert md.exists() and md.stat().st_size > 2000
    assert pdf.exists() and pdf.stat().st_size > 5000
    assert pdf.read_bytes()[:5] == b"%PDF-"
    text = md.read_text(encoding="utf-8")
    assert bs.CHECKED in text
    for name, *_ in bs.COMPETITORS:
        assert name.split(" (")[0] in text


def test_jack_wei_fields_present():
    for name, *_ in bs.COMPETITORS:
        unit, legacy, dp, du, dl = bs.FIELDS[name]
        assert unit.strip() and legacy.strip() and dp and du and dl
    text = bs.render_md()
    assert "Metered unit" in text and "Existing-customer" in text
    assert bs.NOT_STATED in text
