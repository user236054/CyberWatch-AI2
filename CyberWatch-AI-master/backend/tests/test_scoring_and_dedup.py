"""
Tests unitaires — scoring de criticité et détection de doublons.
Lancer avec : pytest backend/tests -v
"""
from datetime import datetime, timezone

from app.scoring import compute_criticality_score, extract_cve_ids
from app.models import Severity
from collector.dedup import content_hash, find_duplicate, normalize_title, title_similarity


def test_extract_cve_ids():
    text = "Cette faille est référencée sous CVE-2024-12345 et cve-2023-0001."
    assert extract_cve_ids(text) == ["CVE-2023-0001", "CVE-2024-12345"]


def test_extract_cve_ids_empty():
    assert extract_cve_ids("") == []
    assert extract_cve_ids("Aucun identifiant ici") == []


def test_criticality_score_critical_case():
    title = "Zero-day RCE actively exploited in Microsoft Exchange"
    content = "This vulnerability is actively exploited in the wild with no patch available."
    score, severity = compute_criticality_score(title, content, cvss_score=9.8)
    assert severity == Severity.CRITICAL
    assert score >= 75


def test_criticality_score_low_case():
    title = "Minor configuration tip for home routers"
    content = "A general best-practice article, no vulnerability involved."
    score, severity = compute_criticality_score(title, content, cvss_score=None)
    assert severity in (Severity.LOW, Severity.MEDIUM)


def test_normalize_title_strips_stopwords():
    normalized = normalize_title("The New Ransomware Attack on the Cloud")
    assert "the" not in normalized.split()
    assert "ransomware" in normalized


def test_title_similarity_identical():
    assert title_similarity("Critical flaw in Apache", "Critical flaw in Apache") == 1.0


def test_title_similarity_different():
    sim = title_similarity("Critical flaw in Apache", "Best pizza recipes")
    assert sim < 0.2


def test_find_duplicate_by_hash():
    now = datetime.now(timezone.utc)
    existing = [{"id": "abc123", "title": "Some article", "content_hash": "hash1", "published_at": now}]
    dup_id = find_duplicate("Different title", "hash1", now, existing)
    assert dup_id == "abc123"


def test_find_duplicate_by_similarity():
    now = datetime.now(timezone.utc)
    existing = [
        {"id": "xyz789", "title": "New Ransomware Hits Major Bank", "content_hash": "hashA", "published_at": now}
    ]
    dup_id = find_duplicate("New Ransomware Hits Major Bank Today", "hashB", now, existing)
    assert dup_id == "xyz789"


def test_find_duplicate_none_when_unrelated():
    now = datetime.now(timezone.utc)
    existing = [{"id": "id1", "title": "Phishing campaign targets banks", "content_hash": "h1", "published_at": now}]
    dup_id = find_duplicate("New iOS update released", "h2", now, existing)
    assert dup_id is None


def test_content_hash_consistency():
    h1 = content_hash("  Some   Content Here  ")
    h2 = content_hash("some content here")
    assert h1 == h2
