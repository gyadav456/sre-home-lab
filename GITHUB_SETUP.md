# GitHub Setup Guide

## 🎯 Quick Setup

### Step 1: Initialize Git Repository

```bash
cd /Users/gaurav/Desktop/sre-lab/sre-home-lab

# Initialize git
git init

# Add all files
git add .

# First commit
git commit -m "Initial commit: SRE Lab with full observability stack"
```

### Step 2: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `sre-lab` or `observability-platform`
3. Description: `Production-grade SRE Lab with OpenTelemetry, Jaeger, Prometheus, and Grafana`
4. **Keep it Public** (for portfolio) or Private
5. **DO NOT** initialize with README (we already have one)
6. Click **Create repository**

### Step 3: Push to GitHub

```bash
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/sre-lab.git

# Push to GitHub
git branch -M main
git push -u origin main
```

---

## 🔐 Important: Secrets Management

### Files Already Excluded by .gitignore

✅ `.env` - Environment variables with secrets
✅ `*.db` - Local databases
✅ `*.log` - Log files
✅ `venv/` - Virtual environment
✅ Docker volumes (postgres_data, prometheus_data, grafana_data)

### Before Pushing, Verify No Secrets

```bash
# Check what will be committed
git status

# Review files to be added
git diff --cached

# Make sure .env is NOT listed
git ls-files | grep .env
# Should return nothing
```

### Use .env.example for Documentation

The `.env.example` file is committed to show users what variables they need.
Users copy it and fill in their own secrets:

```bash
cp .env.example .env
# Edit .env with your secrets
```

---

## 📝 Recommended Repository Structure

```
sre-lab/
├── .github/
│   └── workflows/
│       └── docker-build.yml          # CI/CD (optional)
├── grafana/
│   └── provisioning/
│       ├── datasources/
│       └── dashboards/
├── status_app/
│   ├── static/
│   ├── *.py
│   ├── Dockerfile
│   └── requirements.txt
├── .dockerignore
├── .env.example                      # ✅ Committed
├── .gitignore                        # ✅ Committed
├── CAPABILITIES.md
├── docker-compose.yml
├── docker-compose.prod.yml
├── MONITOR_YOUR_SERVICES.md
├── OBSERVABILITY.md
├── OPTIMIZATION_SUMMARY.md
├── PRODUCTION.md
├── PROJECT_SUMMARY.md
├── prometheus.yml
├── README.md
└── TECH_STACK.md
```

---

## 🚀 GitHub Features to Enable

### 1. Add Topics (Tags)

On GitHub repository page, click "⚙️ Settings" → "Topics":
- `sre`
- `observability`
- `opentelemetry`
- `jaeger`
- `prometheus`
- `grafana`
- `fastapi`
- `docker`
- `monitoring`
- `incident-management`

### 2. Add Description

```
Production-grade SRE Lab with full observability stack: OpenTelemetry, Jaeger (tracing), Prometheus (metrics), Grafana (dashboards), FastAPI, PostgreSQL. Includes incident management, distributed tracing, and real-time monitoring.
```

### 3. Add Website (Optional)

If you deploy to cloud, add the live URL.

### 4. Enable GitHub Pages (Optional)

Use for documentation hosting:
1. Settings → Pages
2. Source: Deploy from branch `main`
3. Folder: `/docs` or root
4. Your docs will be at: `https://YOUR_USERNAME.github.io/sre-lab/`

---

## 🔄 CI/CD with GitHub Actions (Optional)

Create `.github/workflows/docker-build.yml`:

```yaml
name: Docker Build

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Status App
      run: |
        cd status_app
        docker build -t status-app:latest .
    
    - name: Run tests
      run: |
        # Add your tests here
        echo "Tests passed"
```

---

## 📊 GitHub Repository Badges

Add to top of README.md:

```markdown
# SRE Lab - Observability Platform

![Docker](https://img.shields.io/badge/Docker-Ready-blue)
![Python](https://img.shields.io/badge/Python-3.13-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.128.0-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-316192)
![License](https://img.shields.io/badge/License-MIT-yellow)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)
```

---

## 🔧 Maintenance Workflow

### Daily Development

```bash
# Make changes
git add .
git commit -m "Add feature: custom metrics for API endpoints"
git push
```

### Feature Branches

```bash
# Create feature branch
git checkout -b feature/add-alertmanager

# Make changes, commit
git add .
git commit -m "Add AlertManager integration"

# Push feature branch
git push -u origin feature/add-alertmanager

# Create Pull Request on GitHub
# Merge when ready
```

### Tagging Releases

```bash
# Tag a release
git tag -a v1.0.0 -m "Release v1.0.0: Production-ready observability stack"
git push origin v1.0.0

# GitHub will create a release automatically
```

---

## 🌟 Portfolio Presentation

### README.md Highlights

Make sure your README.md includes:
- ✅ Clear project description
- ✅ Architecture diagram
- ✅ Quick start instructions
- ✅ Screenshots/GIFs of dashboards
- ✅ Technology stack
- ✅ Features list
- ✅ Learning resources

### Add Screenshots

```bash
# Take screenshots of:
# 1. Status App dashboard
# 2. Jaeger trace view
# 3. Prometheus metrics
# 4. Grafana dashboard

# Add to repo
mkdir -p docs/images
# Copy screenshots to docs/images/

# Reference in README.md
![Status Dashboard](docs/images/status-dashboard.png)
![Jaeger Traces](docs/images/jaeger-traces.png)
```

---

## 🔒 Security Best Practices

### GitHub Security Features

1. **Enable Dependabot**
   - Settings → Security → Dependabot
   - Auto-updates for dependencies

2. **Code Scanning**
   - Settings → Security → Code scanning
   - Detects vulnerabilities

3. **Secret Scanning**
   - Automatically enabled for public repos
   - Alerts if secrets are committed

### Pre-commit Hooks (Optional)

Create `.git/hooks/pre-commit`:

```bash
#!/bin/bash
# Check for secrets before commit
if git diff --cached | grep -E '(SECRET_KEY|PASSWORD|API_KEY).*=.*[^example]'; then
    echo "⚠️  WARNING: Possible secret detected!"
    echo "Please review your changes."
    exit 1
fi
```

---

## 📈 GitHub Stats

Once published, your repo will show:
- ⭐ Stars (people who like it)
- 👁️ Watchers (people following updates)
- 🍴 Forks (people building on it)
- 📊 Traffic (views and clones)

**Promote your repo:**
- Share on LinkedIn
- Post on Reddit (r/devops, r/sre)
- Tweet with hashtags (#SRE #DevOps #OpenTelemetry)
- Add to your resume

---

## ✅ Pre-Push Checklist

Before pushing to GitHub:

- [ ] `.gitignore` is configured
- [ ] `.env` is NOT committed (check with `git status`)
- [ ] Secrets removed from code
- [ ] README.md is complete
- [ ] Documentation is up-to-date
- [ ] Code is tested locally
- [ ] Docker builds successfully
- [ ] All services start correctly
- [ ] License file added (MIT recommended)

---

## 🎯 Next Steps After GitHub

1. **Deploy to Cloud**
   - AWS ECS/EKS
   - Google Cloud Run/GKE
   - Azure Container Instances/AKS

2. **Add CI/CD**
   - GitHub Actions
   - Jenkins
   - GitLab CI

3. **Enable Monitoring**
   - Uptime monitoring
   - Performance tracking
   - Error alerting

4. **Share & Promote**
   - LinkedIn post
   - Portfolio website
   - Resume update
   - Blog post

---

## 📚 Resources

- [GitHub Docs](https://docs.github.com/)
- [Git Best Practices](https://git-scm.com/book/en/v2)
- [Semantic Versioning](https://semver.org/)
- [Conventional Commits](https://www.conventionalcommits.org/)

---

**Your SRE Lab is now ready for GitHub! 🚀**

Run these commands to get started:
```bash
cd /Users/gaurav/Desktop/sre-lab/sre-home-lab
git init
git add .
git commit -m "Initial commit: Production-grade SRE Lab"
```
