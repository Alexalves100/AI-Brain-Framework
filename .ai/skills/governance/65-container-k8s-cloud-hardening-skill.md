# Container, Kubernetes & Cloud Hardening Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Aplicar hardening em **Dockerfiles**, imagens de container, manifestos **Kubernetes** e políticas **Cloud IAM**, reduzindo a superfície de ataque em runtime por meio de imagens mínimas (*distroless*), execução *non-root*, filesystem *read-only*, *Pod Security Standards (Restricted)*, *NetworkPolicies* e princípio do menor privilégio.

## Inputs
- `Dockerfile`, `docker-compose.yml`
- Manifestos Kubernetes (`Deployment`, `Pod`, `NetworkPolicy`, `RBAC`, `Ingress`)
- Políticas de IAM / Terraform / IaC

## Outputs
- Checklist de hardening de container e cluster (CIS Benchmark / PSS Restricted)
- Manifestos endurecidos prontos para produção
- Relatório de achados de configuração insegura (root, privileged, capabilities excessivas, IAM wildcard)

## Controles Obrigatórios de Hardening

| Camada | Controle | Configuração Segura |
| :--- | :--- | :--- |
| **Dockerfile** | Imagem base mínima e pinada | `FROM python:3.12-slim@sha256:...` ou `distroless`, multi-stage build |
| **Container User** | Nunca rodar como root | `USER 10001:10001` no Dockerfile + `runAsNonRoot: true` no K8s |
| **Capabilities** | Remover todas as Linux capabilities | `capabilities: { drop: ["ALL"] }`, `allowPrivilegeEscalation: false` |
| **Filesystem** | Raiz somente leitura | `readOnlyRootFilesystem: true` + `emptyDir` apenas para `/tmp` |
| **Seccomp / AppArmor** | Restringir syscalls do kernel | `seccompProfile: { type: RuntimeDefault }` |
| **Rede (K8s)** | Zero Trust lateral | `NetworkPolicy` default-deny ingress/egress + allowlist por label/porta |
| **Recursos** | Evitar noisy neighbor / DoS | `requests` e `limits` explícitos de CPU e memória |
| **Cloud IAM** | Least Privilege & Workload Identity | Sem chaves estáticas; usar IRSA / Workload Identity; proibir `"Action": "*"` e `"Resource": "*"` |

## Invariantes
- **Zero Containers Privilegiados:** `privileged: true`, `hostNetwork: true`, `hostPID: true` e montagem de `/var/run/docker.sock` são proibidos em workloads de aplicação.
- **Zero Root em Runtime:** Todo container de produção deve executar sob UID não-root (`>= 10000`).
- **Zero Segredos na Imagem:** Nunca usar `ENV` ou `ARG` para senhas/tokens em `Dockerfile`; injetar em runtime via Secret Manager / CSI Driver.
- **Scan Obrigatório de Imagem:** Toda imagem deve passar por scan de vulnerabilidades (`trivy` / `grype`) antes do push para produção.

## Interfaces
- `55-docker-skill.md` & `56-kubernetes-skill.md` — Operação de containers e K8s
- `58-iac-skill.md` — Infraestrutura como código
- `62-supply-chain-sbom-skill.md` — Assinatura de imagens (Cosign) e SBOM

## Quando Usar
- Ao criar ou alterar `Dockerfile`, `docker-compose.yml`, charts Helm, manifestos K8s ou módulos Terraform
- Antes de publicar qualquer serviço em staging ou produção

## Quando NÃO Usar
- Para hardening de código-fonte de aplicação (use `61-owasp-api-security-skill.md` e `66-web-injection-ssrf-csrf-skill.md`)

## Anti-Patterns
- ❌ `FROM python:latest` rodando como `root`
- ❌ `privileged: true` ou `cap_add: [SYS_ADMIN]` para "resolver" erro de permissão
- ❌ Montar `/var/run/docker.sock` dentro de container web
- ❌ Políticas IAM com `Effect: Allow`, `Action: *`, `Resource: *`

## Exemplos

### Exemplo 1: Dockerfile Multi-Stage Seguro (Non-Root)
```dockerfile
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.lock .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.lock

FROM python:3.12-slim
RUN groupadd -g 10001 appgroup && useradd -u 10001 -g appgroup -s /sbin/nologin appuser
WORKDIR /app
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
COPY --chown=10001:10001 . /app
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "framework.mcp"]
```

### Exemplo 2: SecurityContext Kubernetes (Pod Security Standards: Restricted)
```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  runAsGroup: 10001
  fsGroup: 10001
  seccompProfile:
    type: RuntimeDefault
containers:
  - name: app
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "100m", memory: "128Mi" }
      limits: { cpu: "500m", memory: "512Mi" }
```

## Métricas de Sucesso
- 100% dos pods em conformidade com Kubernetes Pod Security Standards (`Restricted`)
- 0 containers rodando como `root` ou `privileged`
- 0 políticas IAM com wildcard administrativo em produção

## Referências
- [CIS Docker & Kubernetes Benchmarks](https://www.cisecurity.org/)
- [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
