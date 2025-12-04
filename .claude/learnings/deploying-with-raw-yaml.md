# Deploying to Kubernetes with Raw YAML

## Overview

This documents deploying a FastAPI + PostgreSQL app to Kubernetes using raw YAML manifests.

## Resources Created

```
k8s/
├── secrets.yaml             # Database credentials
├── configmap.yaml           # App configuration
├── postgres-pvc.yaml        # Database storage
├── postgres-deployment.yaml # Database pods
├── postgres-service.yaml    # Database networking
├── app-deployment.yaml      # App pods
└── app-service.yaml         # App networking (external)
```

---

## Step-by-Step

### 1. Secret (credentials)

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: url-shortener-secret
type: Opaque
stringData:
  POSTGRES_USER: postgres
  POSTGRES_PASSWORD: postgres
  DATABASE_URL: postgresql://postgres:postgres@postgres:5432/urlshortener
```

- `stringData` accepts plain text (Kubernetes encodes it)
- `DATABASE_URL` uses `postgres:5432` - the Service name becomes DNS

### 2. ConfigMap (non-sensitive config)

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: url-shortener-config
data:
  ENVIRONMENT: "dev"
```

- Separate from secrets so it can be shared/committed freely

### 3. PersistentVolumeClaim (database storage)

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

- Without this, database data is lost when pod restarts
- `ReadWriteOnce` - volume mounted by single node

### 4. PostgreSQL Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          ports:
            - containerPort: 5432
          resources:
            requests:
              memory: "128Mi"
              cpu: "100m"
            limits:
              memory: "256Mi"
              cpu: "500m"
          env:
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: url-shortener-secret
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: url-shortener-secret
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              value: urlshortener
          volumeMounts:
            - name: postgres-data
              mountPath: /var/lib/postgresql/data
      volumes:
        - name: postgres-data
          persistentVolumeClaim:
            claimName: postgres-pvc
```

### 5. PostgreSQL Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
spec:
  selector:
    app: postgres
  ports:
    - port: 5432
      targetPort: 5432
  type: ClusterIP
```

- `ClusterIP` - internal only, app connects via `postgres:5432`

### 6. App Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: url-shortener
spec:
  replicas: 2
  selector:
    matchLabels:
      app: url-shortener
  template:
    metadata:
      labels:
        app: url-shortener
    spec:
      containers:
        - name: url-shortener
          image: url-shortener:latest
          ports:
            - containerPort: 8000
          resources:
            requests:
              memory: "128Mi"
              cpu: "100m"
            limits:
              memory: "256Mi"
              cpu: "500m"
          envFrom:
            - configMapRef:
                name: url-shortener-config
            - secretRef:
                name: url-shortener-secret
```

- `replicas: 2` - stateless app can scale horizontally
- `envFrom` - loads all keys from ConfigMap/Secret as env vars

### 7. App Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: url-shortener
spec:
  selector:
    app: url-shortener
  ports:
    - port: 80
      targetPort: 8000
  type: LoadBalancer
```

- `LoadBalancer` - exposes externally (localhost on Docker Desktop)
- `port: 80, targetPort: 8000` - Service listens on 80, forwards to container's 8000

---

## Deployment Commands

```bash
# Build the Docker image first
docker build -t url-shortener:latest .

# Apply all manifests
kubectl apply -f k8s/

# Check status
kubectl get all

# Test the app
curl http://localhost/health
```

---

## Key Concepts Clarified

### File Naming

Kubernetes doesn't care about filenames. It only reads `metadata.name` inside the YAML. Name files however you want for organization.

### metadata.name vs labels

| | `metadata.name` | `labels` |
|-|-----------------|----------|
| Purpose | Unique identifier | Grouping/selection |
| Must be unique | Yes (per resource type) | No (many resources can share) |
| Used by | `kubectl`, direct references | Selectors (Services, Deployments) |

### selector.matchLabels and template.metadata.labels

The Deployment doesn't automatically know which pods it created. It uses labels to find them:

```
Deployment: "I manage pods with label app=postgres"
     |
     +--- selector.matchLabels: app: postgres
     |
     +--- Looks in cluster for pods matching that label
              |
              v
         Pod (app: postgres)  ✓ managed
         Pod (app: redis)     ✗ ignored
```

### Deployment spec vs Pod spec (nested structure)

```yaml
spec:                          # <-- Deployment's spec
  replicas: 1
  selector: ...
  template:                    # <-- Pod template
    metadata:
      labels: ...
    spec:                      # <-- Pod's spec
      containers: ...
```

| Spec | Belongs to | Defines |
|------|-----------|---------|
| Outer `spec` | Deployment | Replicas, selector, pod template |
| Inner `spec` (under template) | Pod | Containers, volumes, networking |

A Deployment manages Pods, and Pods contain Containers:
```
Deployment
    └── manages → Pod
                    └── contains → Container(s)
```

### Can Deployments spin up different kinds of pods?

No. One Deployment = one Pod template = one kind of pod.

Different apps = different Deployments.

A single Pod CAN have multiple containers (sidecars), but they share network/storage and scale together.

### Can you set Pod names in a Deployment?

No. Deployments auto-generate pod names because:
- Replicas need unique names (`app-xyz-abc12`, `app-xyz-def34`)
- Rolling updates create new pods with new names
- Crashed pods get replaced with new names

That's why labels exist - stable identifiers when names are dynamic.

### Service selector

The selector finds **Pods** by their labels (not by name):

```yaml
# Service
selector:
  app: url-shortener    # Routes to pods with this label

# Must match Deployment's pod template labels
template:
  metadata:
    labels:
      app: url-shortener
```

### Kubernetes Service vs Docker Compose ports

| | Docker Compose | K8s Service (ClusterIP) |
|-|----------------|------------------------|
| Access from host | Yes (`localhost:5432`) | No |
| Access from other containers | Yes | Yes |
| Load balancing | No | Yes (across replicas) |

To expose K8s service externally: `LoadBalancer`, `NodePort`, or `kubectl port-forward`.

### Resource requests and limits

```yaml
resources:
  requests:
    memory: "128Mi"
    cpu: "100m"      # 0.1 cores
  limits:
    memory: "256Mi"
    cpu: "500m"      # 0.5 cores
```

- `requests` - Minimum guaranteed resources
- `limits` - Maximum allowed (throttled/killed if exceeded)

Without these, pods can hog resources from others ("noisy neighbor").

---

## Result

```
NAME                                READY   STATUS    RESTARTS
pod/postgres-6f4d986cff-t4c9w       1/1     Running   0
pod/url-shortener-987757b58-wb7r5   1/1     Running   1
pod/url-shortener-987757b58-x5t6g   1/1     Running   1

NAME                    TYPE           EXTERNAL-IP   PORT(S)
service/postgres        ClusterIP      <none>        5432/TCP
service/url-shortener   LoadBalancer   172.19.0.5    80:31490/TCP
```

App accessible at `http://localhost` - all endpoints working.
