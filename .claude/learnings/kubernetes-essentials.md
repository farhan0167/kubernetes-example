# Kubernetes Essentials

## What is Kubernetes?

A container orchestration platform. You tell it what you want, it figures out how to run it.

## Core Resources

### Pod

The smallest deployable unit. One or more containers that share storage and network.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: my-app
spec:
  containers:
    - name: app
      image: my-app:latest
      ports:
        - containerPort: 8000
```

You rarely create Pods directly - Deployments manage them for you.

---

### Deployment

Manages Pods - handles scaling, rolling updates, and rollbacks.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-app
spec:
  replicas: 3                    # Run 3 copies
  selector:
    matchLabels:
      app: my-app
  template:                      # Pod template
    metadata:
      labels:
        app: my-app
    spec:
      containers:
        - name: app
          image: my-app:latest
          ports:
            - containerPort: 8000
```

Key commands:
```bash
kubectl get deployments
kubectl scale deployment my-app --replicas=5
kubectl rollout status deployment/my-app
kubectl rollout undo deployment/my-app      # Rollback
```

---

### Service

Provides stable networking to access Pods. Pods are ephemeral (they come and go), but Services provide a consistent endpoint.

**Types:**

| Type | Use Case |
|------|----------|
| `ClusterIP` | Internal access only (default) |
| `NodePort` | Expose on each node's IP at a static port |
| `LoadBalancer` | Cloud provider load balancer (EKS, GKE, etc.) |

```yaml
apiVersion: v1
kind: Service
metadata:
  name: my-app
spec:
  selector:
    app: my-app                  # Routes to Pods with this label
  ports:
    - port: 80                   # Service port
      targetPort: 8000           # Container port
  type: ClusterIP
```

Key commands:
```bash
kubectl get services
kubectl describe service my-app
```

---

### ConfigMap

External configuration for your app. Keeps config separate from images.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: my-app-config
data:
  ENVIRONMENT: "production"
  LOG_LEVEL: "info"
```

Use in Deployment:
```yaml
spec:
  containers:
    - name: app
      envFrom:
        - configMapRef:
            name: my-app-config
```

---

### Secret

Like ConfigMap, but for sensitive data. Base64 encoded (not encrypted by default).

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-app-secrets
type: Opaque
data:
  DATABASE_PASSWORD: cGFzc3dvcmQxMjM=    # base64 encoded
```

Create from command line:
```bash
kubectl create secret generic my-app-secrets \
  --from-literal=DATABASE_PASSWORD=password123
```

Use in Deployment:
```yaml
spec:
  containers:
    - name: app
      envFrom:
        - secretRef:
            name: my-app-secrets
```

---

### PersistentVolumeClaim (PVC)

Request storage for stateful apps (like databases).

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-data
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
```

Use in Deployment:
```yaml
spec:
  containers:
    - name: postgres
      volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumes:
    - name: data
      persistentVolumeClaim:
        claimName: postgres-data
```

---

### Ingress

Routes external HTTP/HTTPS traffic to Services. Like a reverse proxy.

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-ingress
spec:
  rules:
    - host: myapp.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: my-app
                port:
                  number: 80
```

Requires an Ingress Controller (nginx-ingress, traefik, etc.) to be installed in the cluster.

---

### HorizontalPodAutoscaler (HPA)

Automatically scales Pods based on CPU/memory usage.

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: my-app-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: my-app
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
```

---

## Essential kubectl Commands

```bash
# Cluster info
kubectl cluster-info
kubectl get nodes

# Viewing resources
kubectl get pods
kubectl get pods -o wide                    # More details
kubectl get all                             # All resources
kubectl get all -n kube-system              # In a namespace

# Describe (detailed info)
kubectl describe pod my-app-xyz

# Logs
kubectl logs my-app-xyz
kubectl logs -f my-app-xyz                  # Follow
kubectl logs my-app-xyz -c container-name   # Specific container

# Exec into pod
kubectl exec -it my-app-xyz -- /bin/sh

# Apply manifests
kubectl apply -f deployment.yaml
kubectl apply -f ./k8s/                     # Apply all in directory

# Delete
kubectl delete -f deployment.yaml
kubectl delete pod my-app-xyz

# Debugging
kubectl get events
kubectl top pods                            # Resource usage (needs metrics-server)
```

---

## Helm

Package manager for Kubernetes. Instead of managing many YAML files, you use a "chart" with templates and values.

```bash
# Install a chart
helm install my-release ./my-chart

# With custom values
helm install my-release ./my-chart -f values-prod.yaml

# Upgrade
helm upgrade my-release ./my-chart

# Rollback
helm rollback my-release 1

# Uninstall
helm uninstall my-release

# List releases
helm list
```

Chart structure:
```
my-chart/
|-- Chart.yaml          # Chart metadata
|-- values.yaml         # Default values
+-- templates/          # Kubernetes manifests with Go templating
    |-- deployment.yaml
    |-- service.yaml
    +-- _helpers.tpl    # Template helpers
```

---

## The Mental Model

```
                    Ingress (external traffic)
                         |
                         v
                      Service (stable endpoint)
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
        Pod 1          Pod 2          Pod 3
     (container)    (container)    (container)
          |
          +-- ConfigMap (config)
          +-- Secret (credentials)
          +-- PVC (storage)
```

Deployment manages Pod lifecycle. Service provides networking. Ingress handles external access.

---

## Local Development vs Production

| Aspect | Local (Docker Desktop) | Production (EKS/GKE) |
|--------|----------------------|---------------------|
| LoadBalancer | Uses localhost | Real cloud LB |
| Ingress | Needs manual setup | Cloud-managed options |
| Storage | Local provisioner | EBS, GCE PD, etc. |
| Scaling | Limited by machine | Auto-scales nodes |
| Secrets | Plain manifests ok | Use external secrets manager |
