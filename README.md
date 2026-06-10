# Weather App – DevOps Final Project (Part 2)

A Python CLI application that displays **current** and **forecasted** weather for any city,
packaged in Docker, deployed with Helm on Kubernetes, and fully automated with GitHub Actions CI and ArgoCD CD.

---

## Table of Contents

- [Project Structure](#project-structure)
- [Part 1 – Python App](#part-1--python-app)
- [Part 2 – Docker](#part-2--docker)
- [Part 3 – GitHub Actions CI](#part-3--github-actions-ci)
- [Part 4 – Helm Chart](#part-4--helm-chart)
- [Part 5 – ArgoCD CD Pipeline](#part-5--argocd-cd-pipeline)
- [Quick Start](#quick-start)

---

## Project Structure

```
weather-app/
├── app/
│   ├── weather.py          # Main Python application
│   ├── test_weather.py     # Pytest unit tests
│   └── requirements.txt    # Python dependencies
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions CI pipeline
├── helm/
│   └── weather-app/        # Helm chart
│       ├── Chart.yaml
│       ├── values.yaml
│       └── templates/
│           ├── _helpers.tpl
│           └── job.yaml
├── k8s/
│   ├── argocd-application.yaml   # ArgoCD Application manifest
│   └── weather-app-job.yaml      # Plain k8s Job manifest (alternative)
├── Dockerfile
└── README.md
```

---

## Part 1 – Python App

### Features

- **Input**: City name + future date (`YYYY-MM-DD`)
- **Output**: Current weather + forecast for the given date
- Uses [OpenWeatherMap API](https://openweathermap.org/api) (free tier)

### Setup

```bash
cd app
pip install -r requirements.txt
export OPENWEATHER_API_KEY=<your_api_key>
```

### Run

```bash
python weather.py "Tel Aviv" 2024-12-25
```

### Run Tests

```bash
pytest app/test_weather.py -v
```

---

## Part 2 – Docker

### Build

```bash
docker build -t weather-app:latest .
```

### Run

```bash
docker run --rm \
  -e OPENWEATHER_API_KEY=<your_key> \
  weather-app:latest "Tel Aviv" 2024-12-25
```

---

## Part 3 – GitHub Actions CI

The workflow in `.github/workflows/ci.yml` automatically:

1. **Runs pytest** on every push and pull request
2. **Builds and pushes** the Docker image to Docker Hub (on `main` branch only)

### Required GitHub Secrets

| Secret | Description |
|---|---|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub access token (not password) |

Add them at: `Settings → Secrets and variables → Actions`

### Image Tags

| Tag | When applied |
|---|---|
| `latest` | Every push to `main` |
| `sha-<short_sha>` | Every push (for traceability) |
| `v1.2.3` | When a Git tag `v1.2.3` is pushed |

---

## Part 4 – Helm Chart

### Prerequisites

```bash
# Create namespace
kubectl create namespace weather-app

# Create the API key secret
kubectl create secret generic weather-api-secret \
  --from-literal=OPENWEATHER_API_KEY=<your_key> \
  -n weather-app
```

### Install

```bash
helm install weather-app ./helm/weather-app \
  --namespace weather-app \
  --set image.repository=<your-dockerhub-username>/weather-app \
  --set weather.city="Tel Aviv" \
  --set weather.date="2024-12-25"
```

### Upgrade

```bash
helm upgrade weather-app ./helm/weather-app \
  --namespace weather-app \
  --set weather.date="2025-01-15"
```

### Uninstall

```bash
helm uninstall weather-app --namespace weather-app
```

---

## Part 5 – ArgoCD CD Pipeline

### Install ArgoCD

```bash
kubectl create namespace argocd
kubectl apply -n argocd \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

### Access ArgoCD UI

```bash
# Port-forward the ArgoCD server
kubectl port-forward svc/argocd-server -n argocd 8080:443

# Get the initial admin password
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath="{.data.password}" | base64 -d
```

Open https://localhost:8080 and log in with `admin` / `<password>`.

### Deploy the Application

1. Edit `k8s/argocd-application.yaml`:
   - Replace `<YOUR_GITHUB_USERNAME>` with your GitHub username
   - Replace `<YOUR_DOCKERHUB_USERNAME>` with your Docker Hub username

2. Apply the manifest:

```bash
kubectl apply -f k8s/argocd-application.yaml -n argocd
```

3. ArgoCD will automatically sync and deploy the app to the `weather-app` namespace.

### How It Works

```
GitHub Repo (Helm chart)
        │
        │  ArgoCD polls every 3 min (or webhook)
        ▼
   ArgoCD Server
        │
        │  kubectl apply (Helm-rendered manifests)
        ▼
  Kubernetes Cluster (weather-app namespace)
        │
        ▼
  Job → Pod → weather.py → prints weather output
```

---

## Quick Start (Everything at Once)

```bash
# 1. Clone the repo
git clone https://github.com/<YOUR_USERNAME>/devops-final-project.git
cd devops-final-project

# 2. Test locally
export OPENWEATHER_API_KEY=<your_key>
cd app && pip install -r requirements.txt
python weather.py "London" 2024-12-31

# 3. Build Docker image
cd ..
docker build -t weather-app:latest .
docker run --rm -e OPENWEATHER_API_KEY=$OPENWEATHER_API_KEY \
  weather-app:latest "London" 2024-12-31

# 4. Deploy to k8s with Helm
kubectl create namespace weather-app
kubectl create secret generic weather-api-secret \
  --from-literal=OPENWEATHER_API_KEY=$OPENWEATHER_API_KEY \
  -n weather-app
helm install weather-app ./helm/weather-app -n weather-app \
  --set image.repository=<your-dockerhub-username>/weather-app \
  --set weather.city="London" \
  --set weather.date="2024-12-31"

# 5. Check pod logs
kubectl logs -l app.kubernetes.io/name=weather-app -n weather-app
```
