# Conception technique

```mermaid
flowchart LR
  UI[Interface web] --> API[API JSON locale]
  API --> VALID[Validation et calcul SLA]
  VALID --> DB[(SQLite)]
  UI --> CSV[Export CSV local]
```

## API

| Méthode | Route | Résultat |
|---|---|---|
| GET | /api/incidents | Inventaire et SLA calculés |
| POST | /api/incidents | Création ; HTTP 201 |
| PUT | /api/incidents/{id} | Modification ; HTTP 200 |

Les objets d'écriture ont six champs : title, service, priority, assignee, status et description. Les autres champs sont calculés côté serveur. Les paramètres SQL sont liés et le texte utilisateur est affiché par textContent dans le DOM.

## Évolutions vers une version multi-utilisateur

- SSO / MFA et rôles (demandeur, analyste, responsable, administrateur).
- Historique append-only des transitions et événements, horodatage et traçabilité.
- Calcul des SLA selon calendriers contractuels, temps de réponse distinct et règles de suspension.
- Notifications, escalades, lien avec inventaire des actifs et base de connaissances.
- Écriture concurrente avec contrôle de version, migrations de schéma, sauvegardes testées.
- Déploiement TLS derrière une passerelle, chiffrement et rétention des données, supervision et revue sécurité.

Le prototype ne couvre pas ces fonctionnalités. L'édition simultanée d'un même ticket utilise le dernier enregistrement et ne gère pas les conflits.
