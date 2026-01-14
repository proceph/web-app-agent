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

# Lancer Chainlit
chainlit run app.py
```

L'application sera disponible sur http://localhost:8000

## Déploiement sur Cloud Run

### 1. Build l'image Docker

```cmd
cd C:\Users\bvanaken\project\web_app
docker build -t product-agent-chat .
```

### 2. Tag pour Artifact Registry

```cmd
docker tag product-agent-chat europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-agent-chat:latest
```

### 3. Push l'image

```cmd
docker push europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-agent-chat:latest
```

### 4. Déployer sur Cloud Run

```cmd
gcloud run deploy product-agent-chat --image europe-west1-docker.pkg.dev/ref-pdts-dt9-data-dev-3978e701/dev-gcp-artifact-registry-repository/product-agent-chat:latest --project ref-pdts-dt9-data-dev-3978e701 --region europe-west1 --service-account sa-agent-engine@ref-pdts-dt9-data-dev-3978e701.iam.gserviceaccount.com --allow-unauthenticated --set-env-vars "GOOGLE_CLOUD_PROJECT=ref-pdts-dt9-data-dev-3978e701,GOOGLE_CLOUD_LOCATION=europe-west1,AGENT_DISPLAY_NAME=dt9-data-agent-attribute,RESOURCES_BUCKET=gs://gcs-ai-engine-ref-pdts-dt9-data-dev-3978e701" --memory 1Gi --timeout 300
```

## Variables d'environnement

| Variable | Description |
|----------|-------------|
| `GOOGLE_CLOUD_PROJECT` | ID du projet GCP |
| `GOOGLE_CLOUD_LOCATION` | Région GCP (europe-west1) |
| `AGENT_DISPLAY_NAME` | Nom de l'agent déployé |
| `RESOURCES_BUCKET` | Bucket GCS pour les ressources |
| `AGENT_RESOURCE_NAME` | (Optionnel) Resource name direct de l'agent |
