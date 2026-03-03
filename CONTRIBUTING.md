# Guide de contribution à Swarmergy

Merci de votre intérêt pour contribuer au projet Swarmergy ! Nous sommes ravis d'accueillir de nouveaux contributeurs dans notre essaim.

## 🐝 Comment contribuer

### 1. Types de contributions

- **Code** : Smart Hub, API Ruche, SwarmBrain, smart contracts, UI
- **Tests** : Tests unitaires, tests d'intégration
- **Documentation** : Tutoriels, guides API, READMEs
- **Design** : Interface utilisateur, expérience utilisateur
- **Idées** : Issues avec suggestions d'amélioration

### 2. Workflow de contribution

1. Consultez les **issues existantes** sur GitHub
2. **Créez une issue** pour discuter de votre idée
3. **Fork** le dépôt et créez une branche
4. **Codez** avec des tests
5. Vérifiez que **tous les tests passent** (`npm test` + `pytest`)
6. Soumettez une **Pull Request**

## 🏗️ Structure du projet

```
swarmergy/
├── src/
│   ├── alveole/smart_hub/      # Smart Hub (Python)
│   ├── ruche/coordinator/src/  # API REST (Node.js/Express)
│   ├── essaim/swarm_brain/     # IA optimisation (Python)
│   ├── blockchain/contracts/   # Smart contracts (Solidity)
│   ├── ui/web/                 # Dashboard web (HTML/CSS/JS)
│   └── common/                 # Utilitaires partagés
├── tests/
│   ├── alveole/                # Tests Python Smart Hub
│   ├── essaim/                 # Tests Python SwarmBrain
│   └── ruche/                  # Tests Jest API
├── docker/                     # Dockerfiles + configurations
└── docs/                       # Documentation technique
```

## 🚀 Démarrer

### Prérequis

- Node.js v20+
- Python 3.11+
- Docker & Docker Compose
- Git

### Installation

```bash
# 1. Fork puis clone
git clone https://github.com/VOTRE-USERNAME/swarmergy.git
cd swarmergy

# 2. Variables d'environnement
cp .env.example .env
# Éditez .env : définissez JWT_SECRET

# 3. Dépendances Node.js
npm install

# 4. Dépendances Python
pip install -r requirements.txt
```

### Lancer localement

```bash
# Stack Docker complète (recommandé)
docker compose up -d

# OU individuellement :

# API Ruche (Node.js)
npm run dev

# Smart Hub Python (simulation)
python -m src.alveole.smart_hub.hub
```

## 🧪 Tests

```bash
# Tests Python (37 tests)
python -m pytest tests/alveole/ tests/essaim/ -v

# Tests Node.js
JWT_SECRET="test_secret_at_least_32_chars_long" npm test

# Tous les tests
python -m pytest tests/ --no-cov && npm test
```

Chaque Pull Request **doit** inclure des tests pour le code ajouté.

## 📋 Conventions

### Nommage des branches

```
feature/smart-hub-simulation     # Nouvelle fonctionnalité
fix/battery-monitoring-overflow  # Correction de bug
docs/api-documentation           # Documentation
test/optimizer-edge-cases        # Tests
```

### Messages de commit ([Conventional Commits](https://www.conventionalcommits.org/))

```
feat: add MQTT reconnection with exponential backoff
fix: correct battery level calculation on overflow
docs: update API documentation for /energy/exchange
test: add unit tests for EnergyForecaster winter scenario
refactor: simplify SwarmOptimizer surplus matching algorithm
chore: upgrade express to v4.18.3
```

### Style de code

**Python (PEP 8)**
```bash
flake8 src/ --max-line-length=100
black src/  # formatage automatique
```

**JavaScript (ESLint)**
```bash
npm run lint
npm run lint:fix
```

**Solidity**
```bash
npx solhint 'src/blockchain/contracts/**/*.sol'
```

## 🔒 Sécurité

- **Ne jamais committer** de secrets, clés API, mots de passe dans le code
- Utilisez toujours les variables d'environnement (voir `.env.example`)
- Signaler les vulnérabilités de sécurité en privé (pas via les issues publiques)

## 📄 Code de conduite

En contribuant, vous acceptez notre [Code de Conduite](CODE_OF_CONDUCT.md).

---

Des questions ? Ouvrez une issue ou contactez l'équipe Swarmergy.
