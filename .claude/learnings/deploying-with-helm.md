# Deploying to Kubernetes with Helm

## Overview

This documents deploying the same FastAPI + PostgreSQL app using Helm charts instead of raw YAML manifests.

## Chart Structure

```
helm/url-shortener/
|-- Chart.yaml           # Chart metadata (name, version)
|-- values.yaml          # Configurable values (single source of truth)
+-- templates/           # Kubernetes manifests with Go templating
    |-- secret.yaml
    |-- configmap.yaml
    |-- postgres-pvc.yaml
    |-- postgres-deployment.yaml
    |-- postgres-service.yaml
    |-- app-deployment.yaml
    +-- app-service.yaml
```

---

## Key Files

### Chart.yaml

```yaml
apiVersion: v2
name: url-shortener
description: A FastAPI URL shortener with PostgreSQL
type: application
version: 0.1.0
appVersion: "1.0.0"
```

Like `package.json` - chart metadata. Raw YAML has no equivalent.

### values.yaml

```yaml
app:
  replicaCount: 2
  image:
    repository: url-shortener
    tag: latest
  resources:
    requests:
      memory: "128Mi"
      cpu: "100m"
    limits:
      memory: "256Mi"
      cpu: "500m"

postgres:
  image:
    repository: postgres
    tag: 16-alpine
  storage: 1Gi

secrets:
  postgresUser: postgres
  postgresPassword: postgres
  databaseName: urlshortener

config:
  environment: dev

service:
  type: LoadBalancer
  port: 80
```

Single source of truth for all configurable values. In raw YAML, these were hardcoded across 7 files.

**Note on secrets:** For learning/local dev, secrets in values.yaml is fine. For production, use:
- `--set secrets.postgresPassword=xxx` at install time
- External secrets manager (AWS Secrets Manager, Vault)
- Sealed Secrets

---

## Raw YAML vs Helm Templates

### Secret

**Raw YAML:**
```yaml
metadata:
  name: url-shortener-secret
stringData:
  DATABASE_URL: postgresql://postgres:postgres@postgres:5432/urlshortener
```

**Helm Template:**
```yaml
metadata:
  name: {{ .Release.Name }}-secret
stringData:
  DATABASE_URL: postgresql://{{ .Values.secrets.postgresUser }}:{{ .Values.secrets.postgresPassword }}@{{ .Release.Name }}-postgres:5432/{{ .Values.secrets.databaseName }}
```

### Deployment

**Raw YAML:**
```yaml
replicas: 2
image: url-shortener:latest
```

**Helm Template:**
```yaml
replicas: {{ .Values.app.replicaCount }}
image: {{ .Values.app.image.repository }}:{{ .Values.app.image.tag }}
```

### Key Differences

| Aspect | Raw YAML | Helm Template |
|--------|----------|---------------|
| Resource names | Hardcoded | `{{ .Release.Name }}-xxx` |
| Configuration | Edit files directly | Change values.yaml or use `--set` |
| Image tags | Edit deployment file | `--set app.image.tag=v2` |
| Replicas | Edit deployment file | `--set app.replicaCount=5` |
| Cross-references | Must match manually | Automatic via Release.Name |

---

## Template Syntax

### Variables

- `{{ .Release.Name }}` - Name given at `helm install <name>`
- `{{ .Values.xxx }}` - Values from values.yaml
- `{{ .Chart.Name }}` - Chart name from Chart.yaml

### Functions

```yaml
# Quote strings to avoid YAML parsing issues
ENVIRONMENT: {{ .Values.config.environment | quote }}

# Default values
replicas: {{ .Values.replicaCount | default 1 }}
```

---

## Deployment Commands

### Install

```bash
helm install url-shortener ./helm/url-shortener
```

### Preview without installing

```bash
helm template url-shortener ./helm/url-shortener
```

Shows rendered YAML with all values substituted - great for debugging.

### Override values

```bash
# Via --set flag
helm install url-shortener ./helm/url-shortener --set app.replicaCount=3

# Via values file
helm install url-shortener ./helm/url-shortener -f values-prod.yaml
```

### Upgrade

```bash
helm upgrade url-shortener ./helm/url-shortener --set app.image.tag=v2
```

### List releases

```bash
helm list
```

### Release history

```bash
helm history url-shortener
```

### Rollback

```bash
helm rollback url-shortener 1    # Roll back to revision 1
```

### Uninstall

```bash
helm uninstall url-shortener
```

Removes ALL resources created by the release. Compare to raw YAML where you'd run `kubectl delete -f k8s/` or delete each resource manually.

---

## Why Helm Over Raw YAML

| Problem with Raw YAML | Helm Solution |
|-----------------------|---------------|
| Hardcoded values scattered across files | Single values.yaml |
| Different files for dev/staging/prod | One chart + multiple values files |
| No deployment history | Built-in revision tracking |
| Manual rollback | `helm rollback` |
| Forget to delete resources | `helm uninstall` cleans everything |
| Can't reuse for multiple instances | Same chart, different release names |

---

## Multiple Environments

Don't duplicate the chart for each environment. Use **one chart with multiple values files**:

```
helm/url-shortener/
|-- Chart.yaml
|-- values.yaml           # Default values
|-- values-dev.yaml       # Dev overrides
|-- values-staging.yaml   # Staging overrides
+-- values-prod.yaml      # Prod overrides
```

**values-dev.yaml:**
```yaml
app:
  replicaCount: 1
config:
  environment: dev
```

**values-prod.yaml:**
```yaml
app:
  replicaCount: 5
  image:
    tag: v1.2.3    # Pinned version, not "latest"
config:
  environment: prod
service:
  type: ClusterIP  # Behind an Ingress in prod
```

```bash
helm install url-shortener-dev ./helm/url-shortener -f values-dev.yaml
helm install url-shortener-prod ./helm/url-shortener -f values-prod.yaml
```

Same templates, different configurations. If you duplicate the entire chart, you'd have to update 7 template files in 3 places whenever something changes.

---

## Targeting Different Clusters

Helm (and kubectl) use your **kubeconfig** to determine which cluster to talk to.

Kubeconfig is at `~/.kube/config` and contains:
- **Clusters** - API server endpoints
- **Contexts** - Cluster + user + namespace combinations
- **Current context** - Which one is active

```bash
# See all contexts
kubectl config get-contexts

# See current context
kubectl config current-context

# Switch to a different cluster/context
kubectl config use-context <context-name>
```

Example with multiple clusters:
```
CURRENT   NAME                 CLUSTER
*         docker-desktop       docker-desktop
          dev-eks              arn:aws:eks:...dev
          prod-eks             arn:aws:eks:...prod
```

Deploy to different clusters:
```bash
# Deploy to dev cluster
kubectl config use-context dev-eks
helm install url-shortener ./helm/url-shortener -f values-dev.yaml

# Deploy to prod cluster
kubectl config use-context prod-eks
helm install url-shortener ./helm/url-shortener -f values-prod.yaml
```

Or specify context inline without switching:
```bash
helm install url-shortener ./helm/url-shortener --kube-context prod-eks -f values-prod.yaml
```

**The flow:**
1. **kubeconfig context** → which cluster
2. **values file** → which configuration

---

## Result

```
NAME: url-shortener
NAMESPACE: default
STATUS: deployed
REVISION: 1
```

Same running app as raw YAML deployment, but now with:
- Version tracking
- Easy rollbacks
- Configurable values
- Clean uninstall
