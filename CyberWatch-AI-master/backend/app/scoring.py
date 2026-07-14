"""
Calcul du score de criticité d'une actualité de cybersécurité.

Le score final (0-100) combine plusieurs signaux :
- score CVSS s'il est connu (poids fort)
- présence de mots-clés indiquant une exploitation active
- mention d'un grand nombre de victimes / entreprises connues
- type de vulnérabilité (zero-day, RCE, etc. pèsent plus lourd)
- disponibilité (ou non) d'un correctif

Le score est ensuite converti en un niveau de gravité (Severity).
"""
import re

from app.enums import Severity

ACTIVE_EXPLOITATION_KEYWORDS = [
    "exploited in the wild", "active exploitation", "actively exploited",
    "exploitation active", "activement exploitée", "used in attacks",
]

HIGH_IMPACT_KEYWORDS = [
    "zero-day", "zero day", "0-day", "remote code execution", "rce",
    "critical vulnerability", "faille critique", "ransomware", "data breach",
    "fuite de données massives", "supply chain attack",
]

NO_PATCH_KEYWORDS = [
    "no patch available", "no fix", "unpatched", "pas de correctif",
    "sans correctif",
]

KNOWN_MAJOR_VENDORS = [
    "microsoft", "google", "apple", "amazon", "aws", "cisco", "fortinet",
    "vmware", "oracle", "sap", "ibm", "meta", "adobe",
]


def _text_contains_any(text: str, keywords: list[str]) -> bool:
    text_lower = text.lower()
    return any(k in text_lower for k in keywords)


def compute_criticality_score(
    title: str,
    content: str,
    cvss_score: float | None = None,
) -> tuple[float, Severity]:
    """
    Retourne (score_0_100, Severity).
    """
    text = f"{title} {content or ''}"
    score = 0.0

    # 1. Base sur le CVSS si disponible (poids max 60 points)
    if cvss_score is not None:
        score += min(cvss_score, 10.0) * 6.0  # CVSS 10 -> 60 pts
    else:
        score += 20.0  # score de base neutre si CVSS inconnu

    # 2. Exploitation active détectée (+20)
    if _text_contains_any(text, ACTIVE_EXPLOITATION_KEYWORDS):
        score += 20.0

    # 3. Impact élevé (zero-day, RCE, ransomware...) (+15)
    if _text_contains_any(text, HIGH_IMPACT_KEYWORDS):
        score += 15.0

    # 4. Absence de correctif (+10)
    if _text_contains_any(text, NO_PATCH_KEYWORDS):
        score += 10.0

    # 5. Éditeur majeur concerné (+5) — impact plus large
    if _text_contains_any(text, KNOWN_MAJOR_VENDORS):
        score += 5.0

    score = min(score, 100.0)

    if score >= 75:
        severity = Severity.CRITICAL
    elif score >= 50:
        severity = Severity.HIGH
    elif score >= 25:
        severity = Severity.MEDIUM
    else:
        severity = Severity.LOW

    return round(score, 1), severity


def extract_cve_ids(text: str) -> list[str]:
    """Extrait tous les identifiants CVE présents dans un texte."""
    if not text:
        return []
    pattern = r"CVE-\d{4}-\d{4,7}"
    matches = re.findall(pattern, text, flags=re.IGNORECASE)
    return sorted({m.upper() for m in matches})
