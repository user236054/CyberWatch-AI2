Flow t'es censé lire à partir de la L119

# CyberWatch AI — Plateforme de veille cybersécurité autonome

## État actuel de ce dépôt

Ce dépôt contient un **socle fonctionnel réel** (pas un squelette vide) :

✅ Implémenté et testé :
- Architecture de dossiers complète
- Docker Compose (PostgreSQL, Redis, API, Scheduler)
- Modèles de données (Articles, Sources, Catégories, Mots-clés, Rapports, Scripts vidéo, Notifications, Utilisateurs)
- Collecteur RSS asynchrone (12 sources par défaut : CERT-FR, ANSSI, CISA, NVD, The Hacker News, BleepingComputer, Krebs, etc.)
- Détection de doublons à deux niveaux (hash de contenu + similarité de titre)
- Scoring de criticité (CVSS + mots-clés d'exploitation active + éditeurs majeurs)
- Extraction automatique des identifiants CVE
- Module d'analyse IA (résumé, traduction FR, catégorisation) via l'API Anthropic
- API REST : `/articles`, `/articles/today`, `/articles/critical`, `/sources`, `/dashboard`, `/refresh`, `/summarize`, `/categories`
- Scheduler autonome (collecte périodique + analyse IA périodique)
- 11 tests unitaires (scoring + déduplication), tous passants

🚧 À construire dans les prochaines itérations (non inclus ici pour rester livrable et testé) :
- Frontend React/Tailwind (dashboard visuel, graphiques, recherche avancée)
- Génération du bulletin quotidien (Markdown/PDF/HTML) et du script vidéo
- Notifications (Telegram, Discord, Slack, Email, Webhooks)
- Authentification JWT complète (modèle `User` présent, endpoints à créer)
- Migrations Alembic (actuellement `create_all` au démarrage, à remplacer en production)
- Playwright pour les quelques sources sans flux RSS officiel

---

## Installation rapide

### Prérequis
- Docker et Docker Compose
- Une clé API Anthropic (pour l'analyse IA) : https://console.anthropic.com/

### Étapes

```bash
# 1. Copier la configuration
cp .env.example .env

# 2. Éditer .env : au minimum, renseigner
#    - POSTGRES_PASSWORD
#    - JWT_SECRET_KEY
#    - ANTHROPIC_API_KEY

# 3. Lancer la stack
docker compose up -d --build

# 4. Vérifier que l'API répond
curl http://localhost:8000/health
```

L'API interactive (Swagger) est disponible sur : http://localhost:8000/docs

Au premier démarrage, 12 sources RSS et 18 catégories sont insérées automatiquement.

---

## Architecture

```
cyberwatch-ai/
├── backend/
│   ├── app/
│   │   ├── main.py          # Point d'entrée FastAPI
│   │   ├── config.py        # Configuration (.env)
│   │   ├── database.py      # Connexion PostgreSQL async
│   │   ├── models.py        # Modèles SQLAlchemy
│   │   ├── enums.py         # Enums partagés (Severity)
│   │   ├── schemas.py       # Schémas Pydantic (API)
│   │   ├── scoring.py       # Calcul de criticité + extraction CVE
│   │   └── routers/         # Endpoints API (articles, sources, dashboard)
│   ├── collector/
│   │   ├── rss_collector.py # Collecte RSS asynchrone
│   │   ├── dedup.py         # Détection de doublons
│   │   └── sources_seed.py  # Sources par défaut
│   ├── ai/
│   │   └── analyzer.py      # Analyse IA (résumé, traduction, catégorisation)
│   ├── scheduler/
│   │   └── scheduler.py     # Planification (collecte + analyse périodiques)
│   ├── tests/                # Tests unitaires
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Ajouter une nouvelle source

Via l'API :

```bash
curl -X POST http://localhost:8000/sources \
  -H "Content-Type: application/json" \
  -d '{"name": "Mon flux", "url": "https://exemple.com/feed", "source_type": "rss", "check_interval_minutes": 15}'
```

## Lancer les tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

## Prochaines étapes recommandées

1. Générer les migrations Alembic (`alembic init`, puis `alembic revision --autogenerate`)
2. Construire le frontend React (dashboard, recherche avancée, graphiques)
3. Ajouter les modules `reports/daily_report.py` (Markdown/PDF/HTML) et `reports/video_script.py`
4. Implémenter les canaux de notification (`notifications/telegram.py`, `notifications/discord.py`, etc.)
5. Ajouter l'authentification JWT sur les routes sensibles (`POST /sources`, `POST /refresh`)



En gros Mr, j'ai voulu essayer un concept  qui me semblait banal au debut mais quand j'ai vue que le prototype fonctionnait plutôt bien,j'y ai mis un peu plus de serieux, voila

CyberWatch AI (C'est pas un  nom officiel) est une plateforme de veille en cybersécurité conçue pour centraliser, analyser et résumer automatiquement l'actualité mondiale du secteur. Son objectif est de fournir, chaque semaine, un résumé clair et pertinent des événements les plus importants : nouvelles vulnérabilités (CVE), attaques, campagnes de ransomware, fuites de données, alertes des CERT, correctifs de sécurité, analyses d'experts et autres menaces émergentes.

Le projet est pensé pour être entièrement autonome. Il est capable de :

collecter automatiquement les informations depuis de nombreuses sources officielles (CERT-FR, CISA, NVD, ANSSI, The Hacker News, BleepingComputer, KrebsOnSecurity, etc.) ;
détecter et éliminer les articles en double provenant de différentes sources ;
évaluer automatiquement la criticité des événements de sécurité ;
extraire les CVE et les informations importantes ;
analyser chaque article grâce à une intelligence artificielle ;
générer des résumés en anglais et en français ;
identifier les systèmes et entreprises potentiellement affectés ;
proposer des recommandations de protection ;
produire automatiquement un bulletin hebdomadaire de veille ;
générer un script vidéo prêt à être utilisé pour YouTube, TikTok ou d'autres plateformes ;
à terme, diffuser automatiquement ces contenus via un site web, une newsletter et les réseaux sociaux.

L'objectif est de créer une véritable plateforme de veille capable de fonctionner avec une intervention humaine minimale, tout en fournissant une information synthétique, fiable et exploitable aussi bien pour les professionnels de la cybersécurité que pour les entreprises et les passionnés du domaine.

Le projet est actuellement en phase de développement fonctionnel. Les principaux composants de l'architecture (collecte RSS, base de données, orchestration, détection des doublons et premières analyses par IA) sont déjà opérationnels et les différents tests réalisés jusqu'à présent sont très encourageants. Les prochaines étapes concernent principalement l'amélioration des analyses par IA, la génération automatique des rapports hebdomadaires, le développement de l'interface utilisateur et l'ajout de nouvelles fonctionnalités.


Pour l'eesayer execute dans ton terminale la commande suivante : 
cd cyberwatch-ai
docker compose up

mais avant de faire docker compose up, tu dois d'abord installer docker (si t'etais sous Linux j'allais te donner directement la commande à exécuter mais bon...On peut pas tous faire les bon choix dans la vie) par consequent cherche toi même
Une fois finis tout se blabla, tu pouras visualiser sur http://localhost:8000/docs
Tu vas voir une requette Get List Articles, tu cliques , ensuite tu cliques sur Try it out puis juste en bas Executer

tu vas voir des reponses en JSON du genre : 

 {
    "id": "673d0285-6a94-41b9-9b4a-1b066154f384",
    "title": "'Yellow Teams' Are Defining the Future of AI Security",
    "author": "Nate Nelson",
    "published_at": "2026-07-13T18:18:30Z",
    "url": "https://www.darkreading.com/cybersecurity-operations/yellow-teams-defining-future-ai-security",
    "summary": null,
    "summary_fr": null,
    "image_url": "https://eu-images.contentstack.com/v3/assets/blt6d90778a997de1cd/blt218e5c012cf54dd1/6a467554b7e2490651e8adc8/Glasswing_butterfly-Jiri_Vlach-Getty.jpg?width=720&quality=80&disable=upscale",
    "severity": "faible",
    "criticality_score": 20,
    "cvss_score": null,
    "cve_ids": null,
    "affected_systems": null,
    "affected_companies": null,
    "protection_advice": null,
    "is_duplicate": false,
    "source_id": "d2f8f331-f40b-4b51-899f-03919b4a2eea",
    "category_id": null,
    "created_at": "2026-07-13T18:35:30.048936Z"
  },

  C'est le resultat des l'ia qui est partir collecter les nouveaux posts des sites cités ci-dessus.
  C'est là que tu interviens, t'es censé trouvé un front adapté à ça, jsp comment...
  Le projet est fait en grande partir avec Python, j'ai fait avec trois ia (Dig AI, Chatgpt & Claude), deux proposaient ce qu'il fallait ecrit et la derniere analysait la proposition des deux. Mais c'est pas pour autant que j'ai j'allais les laisser tout géré, j'ai validé chaque étape & je peux expliquer chaque ligne de code du projet
