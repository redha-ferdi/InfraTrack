# InfraTrack — IT Incident Management

<!-- pinkred:identity:start -->
**pinkred InfraTrack — Redha Ferdi**

*IT Operations · Gestion des incidents, SLA et pilotage des services*
<!-- pinkred:identity:end -->

Application web originale de suivi des incidents IT, développée pour un portfolio technique orienté exploitation, infrastructure, qualité de service et automatisation.

## Fonctionnalités

- Tableau de bord : incidents actifs, priorité P1, SLA dépassés, temps moyen de résolution.
- Création et modification d'incidents, service, responsable, priorité et statut.
- Recherche, filtres, répartition des incidents et export CSV.
- API JSON, stockage SQLite, interface responsive en HTML/CSS/JavaScript.
- Jeu de données de démonstration fictif et tests automatisés.

## Lancer localement

Python 3.10+ (bibliothèque standard, aucun package à installer).

```bash
python app.py
```

Ouvrir http://127.0.0.1:8000. La base SQLite est créée automatiquement dans `infratrack.db`. Pour démarrer sans données fictives, choisir une nouvelle base :

```bash
python app.py --db empty.db --empty
```

Pour exécuter les tests :

```bash
python -m unittest discover -s tests -v
```

## SLA de démonstration

P1 : 4 h ; P2 : 8 h ; P3 : 24 h ; P4 : 72 h. Le délai de résolution est calculé en heures calendaires depuis la création ; il n'est pas suspendu lors d'une attente. Modifier la priorité recalcule la cible. Une réouverture réutilise la date initiale. MTTR est la moyenne des durées de résolution des tickets actuellement résolus. Ce modèle est pédagogique ; il n'est pas une règle ITIL universelle ni un SLA contractuel.

## Architecture

- `app.py` : validation, API REST locale, calculs SLA et stockage SQLite.
- `static/` : interface utilisateur.
- `tests/` : validation logique et API HTTP.
- `docs/architecture.md` : choix et limites.

**Attention : démonstration locale uniquement.** Le serveur écoute sur 127.0.0.1 et ne dispose pas d'authentification, de contrôle d'accès multi-utilisateur, de gestion de pièces jointes, de journal d'audit complet ni de TLS. Ne pas exposer sur Internet ou utiliser pour des données réelles sans durcissement, authentification, autorisation, audit et déploiement adaptés.

Il s'agit d'une application de démonstration originale, pas d'un outil MAIDIS ni d'une preuve de déploiement en production. Toutes les données d'exemple sont fictives.


## Vérification de l'interface

12 tests Python de logique et d'API ont été exécutés avec succès pendant la création du dépôt ; le contrôle de syntaxe JavaScript a également réussi. Le binaire Chromium n'était pas disponible dans cet environnement, donc le test navigateur n'a pas pu être exécuté localement. Un scénario Playwright optionnel est inclus et configuré dans GitHub Actions :

```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

<!-- pinkred:signature:start -->
Projet personnel de démonstration technique, développé dans le cadre de ma veille technologique et de ma démarche d'amélioration continue. Les scénarios sont documentés et validés dans un environnement de laboratoire contrôlé.

La validation porte exclusivement sur les scénarios explicitement testés ; les limites, prérequis et éléments non testés restent indiqués dans la documentation.

**Redha Ferdi — Infrastructure & Operations / IT Architecture / Cybersecurity**

**Redha Ferdi | pinkred**
<!-- pinkred:signature:end -->
