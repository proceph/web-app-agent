# Product Agent Chat - Chainlit UI

Interface web Chainlit pour interagir avec l'agent de produits déployé sur Vertex AI Agent Engine.

## Prérequis

- Docker
- gcloud CLI configuré
- Accès au projet GCP `ref-pdts-dt9-data-dev-3978e701`

## Développement local

```bash
# Créer un environnement virtuel
python -m venv .venv

# Activer l'environnement virtuel (Windows)
.venv\Scripts\activate

# Activer l'environnement virtuel (Linux/Mac)
source .venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt

# Générer le secret JWT pour l'authentification
chainlit create-secret

# Copier le secret généré dans votre fichier .env
# Ajouter la ligne: CHAINLIT_AUTH_SECRET=<secret-généré>

# Lancer Chainlit
chainlit run app.py
```

L'application sera disponible sur http://localhost:8000

### Authentification

L'application utilise une authentification par mot de passe. Configurez les identifiants dans le fichier `.env`:

```bash
CHAINLIT_USERNAME=admin
CHAINLIT_PASSWORD=votre-mot-de-passe-securise
CHAINLIT_AUTH_SECRET=<secret-jwt-généré>
```

Pour générer le secret JWT:
```bash
chainlit create-secret
```

## Déploiement sur Cloud Run

### Configuration Test vs Production

**Mode Test (développement local avec Docker):**
- Le fichier `.env` est copié dans l'image Docker
- Les variables sont chargées automatiquement depuis `.env`
- Configuration actuelle dans `.dockerignore`

**Mode Production (Cloud Run):**
- Les variables doivent être passées via `--set-env-vars` lors du déploiement
- Pour la production, décommenter `.env` dans `.dockerignore` pour plus de sécurité

### 1. Build l'image Docker

```cmd
cd C:\Users\bvanaken\project\web_app
docker build -t product-check-agent-tmp .
```

### 1.1 Tester localement avec Docker

```cmd
docker run -p 8080:8080 product-check-agent-tmp
```

L'application chargera automatiquement les variables du fichier `.env` copié dans l'image.
Application disponible sur http://localhost:8080

### 2. Tag pour Artifact Registry

```cmd
docker tag product-check-agent-tmp europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-check-agent-tmp:latest
```

### 3. Push l'image

```cmd
docker push europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-check-agent-tmp:latest
```

### 4. Déployer sur Cloud Run

```cmd
gcloud run deploy product-agent-chat --image europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-check-agent-tmp:latest --project ref-pdts-dt9-data-dev-3978e701 --region europe-west1 --service-account sa-agent-engine@ref-pdts-dt9-data-dev-3978e701.iam.gserviceaccount.com --allow-unauthenticated --set-env-vars "GOOGLE_CLOUD_PROJECT=ref-pdts-dt9-data-dev-3978e701,GOOGLE_CLOUD_LOCATION=europe-west1,AGENT_DISPLAY_NAME=dt9-data-agent-attribute,RESOURCES_BUCKET=gs://gcs-ai-engine-ref-pdts-dt9-data-dev-3978e701,CHAINLIT_USERNAME=admin,CHAINLIT_PASSWORD=votre-mot-de-passe,CHAINLIT_AUTH_SECRET=votre-secret-jwt" --memory 1Gi --timeout 300
```

**Note:** Remplacez `votre-mot-de-passe` et `votre-secret-jwt` par vos valeurs réelles.

## Variables d'environnement

| Variable | Description |
|----------|-------------|
| `GOOGLE_CLOUD_PROJECT` | ID du projet GCP |
| `GOOGLE_CLOUD_LOCATION` | Région GCP (europe-west1) |
| `AGENT_DISPLAY_NAME` | Nom de l'agent déployé |
| `RESOURCES_BUCKET` | Bucket GCS pour les ressources |
| `AGENT_RESOURCE_NAME` | (Optionnel) Resource name direct de l'agent |
| `CHAINLIT_USERNAME` | Nom d'utilisateur pour l'authentification |
| `CHAINLIT_PASSWORD` | Mot de passe pour l'authentification |
| `CHAINLIT_AUTH_SECRET` | Secret JWT pour les sessions (généré avec `chainlit create-secret`) |
