# 🐝 Swarmergy

![Swarmergy Banner](swamergy.png)

> **Le réseau alvéolaire belge pour une énergie partagée**

[![CI](https://github.com/servais1983/swarmergy/actions/workflows/ci.yml/badge.svg)](https://github.com/servais1983/swarmergy/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Node.js 20+](https://img.shields.io/badge/node-20+-green.svg)](https://nodejs.org/)

## 📋 À propos du projet

**Swarmergy** (Swarm + Energy) est un réseau énergétique décentralisé et collaboratif en Belgique. Inspiré par l'intelligence collective des ruches d'abeilles, le système permet aux citoyens de produire, partager et consommer localement de l'énergie renouvelable.

## 🏗️ Architecture

L'architecture repose sur trois niveaux inspirés de la ruche :

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Alvéole      │────▶│     Ruche       │────▶│    Essaim       │
│  (Smart Hub)    │     │  (API + MQTT)   │     │  (SwarmBrain)   │
│   Python/IoT    │     │   Node.js/Mongo │     │  Python/AI      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                │                         │
                        ┌───────▼──────┐        ┌────────▼──────┐
                        │  SwarmLedger │        │  SwarmStore   │
                        │ (Blockchain) │        │  (Batteries)  │
                        │   Solidity   │        │  Optimisation │
                        └──────────────┘        └───────────────┘
```

### Composants implémentés

| Composant | Technologie | Description |
|-----------|-------------|-------------|
| **Smart Hub** | Python | Monitoring production/consommation, gestion batterie, MQTT |
| **API Ruche** | Node.js/Express | REST API sécurisée, gestion alvéoles et transactions |
| **SwarmBrain** | Python | Optimiseur de flux, prévisions solaires/consommation |
| **NRGcoin** | Solidity | Token ERC-20 pour les échanges d'énergie |
| **EnergyExchange** | Solidity | Marché peer-to-peer d'énergie |
| **Dashboard Web** | HTML/CSS/JS | Interface temps réel des alvéoles |

## 🚀 Démarrage rapide

### Prérequis

- Docker & Docker Compose
- Node.js 20+ (développement)
- Python 3.11+ (développement)

### Lancement avec Docker

```bash
# 1. Cloner le dépôt
git clone https://github.com/servais1983/swarmergy.git
cd swarmergy

# 2. Configurer l'environnement
cp .env.example .env
# Éditez .env et définissez JWT_SECRET

# 3. Lancer la stack complète
docker compose up -d

# 4. Accéder au dashboard
open http://localhost:8080
# API: http://localhost:3000/api/v1
```

### Développement local

```bash
# Backend Node.js (API Ruche)
npm install
npm run dev

# Smart Hub Python (simulation)
pip install -r requirements.txt
python -m src.alveole.smart_hub.hub

# Tests
npm test                          # Tests Jest (Node.js)
python -m pytest tests/ --no-cov  # Tests pytest (Python)
```

## 📡 API REST

Base URL : `http://localhost:3000/api/v1`

### Authentification

```bash
# Inscription
POST /auth/register
{ "email": "alice@swarmergy.be", "name": "Alice", "password": "secret123" }

# Connexion → retourne un JWT
POST /auth/login
{ "email": "alice@swarmergy.be", "password": "secret123" }
```

### Alvéoles

```bash
# Liste des alvéoles
GET /alveoles

# Créer une alvéole
POST /alveoles
{ "alveole_id": "maison-alice", "ruche_id": "ruche-louvain-001" }

# Détail d'une alvéole
GET /alveoles/maison-alice

# Mise à jour relevé énergétique (depuis Smart Hub)
PUT /alveoles/maison-alice/reading
{ "production_kw": 2.5, "consumption_kw": 1.2, ... }
```

### Échanges d'énergie

```bash
# Initier un échange
POST /energy/exchange
{ "from_alveole": "maison-alice", "to_alveole": "maison-bob", "energy_kwh": 0.5, "ruche_id": "ruche-louvain-001" }

# Statistiques d'une ruche
GET /energy/stats/ruche-louvain-001

# Historique des transactions
GET /energy/transactions
```

## 🪙 NRGcoin (Blockchain)

Le token NRGcoin (NRG) est implémenté en Solidity (ERC-20) :
- **1 NRG = 0.1 kWh** d'énergie renouvelable locale
- Production récompensée automatiquement par minting
- Échanges peer-to-peer via le contrat `EnergyExchange`
- Transparent et auditable sur la blockchain

```
src/blockchain/contracts/
├── NRGcoin.sol        # Token ERC-20 avec minting contrôlé
└── EnergyExchange.sol # Marché d'échange peer-to-peer
```

## 🧪 Tests

```bash
# Python (37 tests)
python -m pytest tests/ --no-cov -v

# Node.js
JWT_SECRET="..." npm test

# Couverture complète
python -m pytest tests/ --cov=src
```

## 🐋 Infrastructure Docker

```
docker compose up -d     # Lance la stack complète
docker compose ps        # Statut des services
docker compose logs -f   # Logs en temps réel
docker compose down      # Arrêt et nettoyage
```

Services disponibles :
- **MongoDB** : `localhost:27017`
- **MQTT Broker** : `localhost:1883` (WebSocket: `9001`)
- **API Ruche** : `http://localhost:3000`
- **Dashboard Web** : `http://localhost:8080`

## 📁 Structure du projet

```
swarmergy/
├── src/
│   ├── alveole/smart_hub/      # Smart Hub Python
│   │   ├── hub.py              # Boucle principale
│   │   ├── monitor.py          # Surveillance énergétique
│   │   └── mqtt_client.py      # Communication MQTT
│   ├── ruche/coordinator/src/  # API REST Node.js
│   │   ├── app.js              # Serveur Express
│   │   ├── routes/             # Routes (auth, alveoles, energy)
│   │   ├── models/             # Modèles MongoDB
│   │   └── middleware/         # Auth JWT
│   ├── essaim/swarm_brain/     # IA Python
│   │   ├── optimizer.py        # Optimiseur de flux
│   │   └── forecast.py         # Prévisions
│   ├── blockchain/contracts/   # Smart contracts Solidity
│   │   ├── NRGcoin.sol
│   │   └── EnergyExchange.sol
│   ├── ui/web/                 # Dashboard web
│   │   ├── index.html
│   │   ├── dashboard.html
│   │   ├── style.css
│   │   └── app.js
│   └── common/                 # Partagé
├── tests/                      # Tests (pytest + jest)
├── docker/                     # Dockerfiles + configs
├── docs/                       # Documentation
├── .env.example                # Variables d'environnement (modèle)
├── docker-compose.yml
├── package.json
└── requirements.txt
```

## 🗓️ Feuille de route

| Phase | Période | Objectif |
|-------|---------|----------|
| **Phase 1** ✅ | 2024 | Prototype : architecture, Smart Hub, API, blockchain |
| **Phase 2** | 2025-2026 | Déploiement Namur, Gand, Arlon (1750+ foyers) |
| **Phase 3** | 2027 | Réseau national "Swarmergy Grid" (50 000 alvéoles) |

## 💚 Impact attendu

- 🌱 **Environnemental** : -10 000 tonnes CO₂/an d'ici 2030
- 👨‍👩‍👧‍👦 **Social** : -30% sur les factures d'énergie des ménages modestes
- 💼 **Économique** : 500 emplois verts créés

## 🤝 Contribuer

Consultez le [Guide de contribution](CONTRIBUTING.md) pour commencer.

```bash
# Workflow standard
git checkout -b feature/votre-fonctionnalite
# ... vos modifications + tests ...
git commit -m "feat: description de votre contribution"
git push origin feature/votre-fonctionnalite
# Créer une Pull Request
```

## 📄 Licence

MIT — voir [LICENSE](LICENSE)

---

⚡ **Swarmergy** - *Le réseau alvéolaire belge pour une énergie partagée* ⚡

![Mascotte Swarmie](https://raw.githubusercontent.com/servais1983/swarmergy/main/assets/mascot.png)
