"""
Liste de sources par défaut à insérer en base au premier démarrage.

Toutes ces sources utilisent leur flux RSS/Atom officiel — aucun scraping
HTML n'est nécessaire pour ces sources, conformément à la contrainte du projet
qui privilégie les API/flux officiels.

Cette liste est un point de départ ; d'autres sources peuvent être ajoutées
via l'API (POST /sources) ou directement en base.
"""

DEFAULT_SOURCES = [
    {"name": "CERT-FR - Avis", "url": "https://www.cert.ssi.gouv.fr/avis/feed", "source_type": "rss"},
    {"name": "CERT-FR - Alertes", "url": "https://www.cert.ssi.gouv.fr/alerte/feed", "source_type": "rss"},
    {"name": "The Hacker News", "url": "https://feeds.feedburner.com/TheHackersNews", "source_type": "rss"},
    {"name": "BleepingComputer", "url": "https://www.bleepingcomputer.com/feed/", "source_type": "rss"},
    {"name": "Krebs on Security", "url": "https://krebsonsecurity.com/feed/", "source_type": "rss"},
    {"name": "Dark Reading", "url": "https://www.darkreading.com/rss.xml", "source_type": "rss"},
    {"name": "SecurityWeek", "url": "https://www.securityweek.com/feed/", "source_type": "rss"},
    {"name": "US-CERT / CISA Advisories", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml", "source_type": "rss"},
    {"name": "NIST NVD Recent CVEs", "url": "https://nvd.nist.gov/feeds/xml/cve/misc/nvd-rss.xml", "source_type": "rss"},
    {"name": "Naked Security (Sophos)", "url": "https://nakedsecurity.sophos.com/feed/", "source_type": "rss"},
    {"name": "Schneier on Security", "url": "https://www.schneier.com/feed/atom/", "source_type": "rss"},
    {"name": "ANSSI - Actualités", "url": "https://www.ssi.gouv.fr/feed/", "source_type": "rss"},
]
