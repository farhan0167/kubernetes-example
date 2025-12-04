# Helm and Multi-Service Deployments

## Deploying a Single App with Raw YAML

For a project like the URL shortener, you'd need these manifests:

```
k8s/
|-- app-deployment.yaml       # FastAPI pods
|-- app-service.yaml          # Expose the app
|-- postgres-deployment.yaml  # Database pod
|-- postgres-service.yaml     # Database access
|-- postgres-pvc.yaml         # Persistent storage for DB
|-- configmap.yaml            # App configuration
|-- secret.yaml               # Database credentials
+-- ingress.yaml              # (Optional) External HTTP access
```

Apply everything with:
```bash
kubectl apply -f k8s/
```

**The traffic flow:**
```
Ingress (external HTTP)
    |
    v
App Service --> App Deployment (FastAPI pods)
                      |
                      | DATABASE_URL from Secret/ConfigMap
                      v
              Postgres Service --> Postgres Deployment
                                        |
                                        v
                                  Postgres PVC (data)
```

---

## Adding Another Microservice

Each new service needs its own set of manifests:

```
k8s/
|-- url-shortener/
|   |-- deployment.yaml
|   |-- service.yaml
|   +-- configmap.yaml
|-- user-service/
|   |-- deployment.yaml
|   |-- service.yaml
|   +-- configmap.yaml
+-- shared/
    |-- postgres-deployment.yaml
    +-- ingress.yaml
```

### Service-to-Service Communication

Within a cluster, services find each other by name (Kubernetes DNS):

```
http://url-shortener:80      # Resolves to url-shortener Service ClusterIP
http://user-service:80
http://postgres:5432
```

No hardcoded IPs needed.

### Single Ingress for Multiple Services

Route external traffic to different services by path:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ingress
spec:
  rules:
    - host: api.example.com
      http:
        paths:
          - path: /shorten
            pathType: Prefix
            backend:
              service:
                name: url-shortener
                port:
                  number: 80
          - path: /users
            pathType: Prefix
            backend:
              service:
                name: user-service
                port:
                  number: 80
```

---

## The Problem with Raw YAML

As you add more services and environments, raw YAML becomes painful:

1. **Hardcoded values** - Need to edit files for each image tag, replica count change
2. **Duplication** - Separate files for dev/staging/prod with minor differences
3. **No history** - `kubectl apply` doesn't track what was deployed before
4. **Manual cleanup** - Delete each resource individually if something goes wrong

---

## How Helm Solves This

### 1. Templating - No Hardcoded Values

**Raw YAML:**
```yaml
image: url-shortener:1.0.0    # Edit file each release
replicas: 3                    # Different per environment
```

**Helm template:**
```yaml
image: {{ .Values.image.repository }}:{{ .Values.image.tag }}
replicas: {{ .Values.replicaCount }}
```

Change values without editing templates:
```bash
helm upgrade url-shortener ./chart --set image.tag=1.1.0
```

### 2. Environment-Specific Configs

Single chart, multiple values files:

**values-dev.yaml:**
```yaml
replicaCount: 1
env:
  LOG_LEVEL: debug
```

**values-prod.yaml:**
```yaml
replicaCount: 5
env:
  LOG_LEVEL: info
```

```bash
helm install url-shortener ./chart -f values-dev.yaml
helm install url-shortener ./chart -f values-prod.yaml
```

### 3. Release History & Rollbacks

Helm tracks deployments:

```bash
helm list                          # See all releases
helm history url-shortener         # See all revisions
helm rollback url-shortener 2      # Go back to revision 2
```

Raw `kubectl apply` has no memory of previous states.

### 4. Dependencies

Include other charts (like PostgreSQL) as dependencies:

```yaml
# Chart.yaml
dependencies:
  - name: postgresql
    version: "12.1.0"
    repository: "https://charts.bitnami.com/bitnami"
```

One command installs everything with proper wiring:
```bash
helm install url-shortener ./chart
```

### 5. Clean Uninstall

```bash
helm uninstall url-shortener    # Removes all resources created by the release
```

vs. manually deleting each deployment, service, configmap, secret...

### 6. Reusability

Same chart, different installs:
```bash
helm install url-shortener-us ./chart -f values-us.yaml
helm install url-shortener-eu ./chart -f values-eu.yaml
```

---

## Summary

| Aspect | Raw YAML | Helm |
|--------|----------|------|
| Changing values | Edit files | `--set` or values files |
| Multiple environments | Duplicate files | Single chart + values files |
| Version tracking | None | Built-in release history |
| Rollback | Manual | `helm rollback` |
| Dependencies | Install separately | Bundled in chart |
| Uninstall | Delete each resource | `helm uninstall` |
| Multi-service | More folders | Chart per service or umbrella chart |

**When to use raw YAML:** Single app, learning, simple setups

**When to use Helm:** Multiple environments, microservices, production, team collaboration
