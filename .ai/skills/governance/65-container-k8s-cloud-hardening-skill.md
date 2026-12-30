# Container, Kubernetes & Cloud Hardening Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Checklist Completo de Implementação e Auditoria

### Camada de Imagem e Dockerfile
- [ ] **Imagem Base Mínima e Pinada por Digest:** Usar `distroless`, `chainguard` ou `-slim` pinada por `@sha256:...` (nunca `:latest`).
- [ ] **Multi-Stage Build Limpo:** Compiladores (`gcc`, `build-essential`), `curl`, `git` e gerenciadores de pacote ficam apenas no stage `builder`, nunca na imagem final.
- [ ] **Usuário Non-Root Explícito:** `USER 10001:10001` definido no Dockerfile com permissões mínimas apenas nos diretórios necessários.
- [ ] **Zero Segredos em Layers:** Nenhum `ENV`, `ARG` ou `COPY .env` contendo credenciais; `.dockerignore` bloqueia `.git`, `.env*`, chaves `.pem` e artefatos locais.
- [ ] **Scan e Assinatura de Imagem:** Scan `trivy`/`grype` bloqueando CVEs `CRITICAL`/`HIGH` no CI + assinatura com Cosign verificada por Admission Controller (Kyverno/OPA Gatekeeper).

### Camada de Kubernetes (Pod, Rede e RBAC)
- [ ] **Pod Security Standards (Restricted):** Namespace com label `pod-security.kubernetes.io/enforce: restricted`; pods com `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]` e `seccompProfile: RuntimeDefault`.
- [ ] **ServiceAccount Sem Token Desnecessário:** `automountServiceAccountToken: false` em pods que não precisam chamar a API do Kubernetes.
- [ ] **NetworkPolicies Default-Deny:** Todo namespace possui política padrão bloqueando todo ingress e egress, liberando apenas DNS (UDP/TCP 53) e fluxos estritamente necessários por label/porta.
- [ ] **Quotas e Limites de Recursos:** `requests` e `limits` de CPU, memória e `ephemeral-storage` definidos em todos os containers, evitando noisy neighbor e OOM no nó.
- [ ] **RBAC Mínimo:** Nenhuma Role/ClusterRole concedendo `cluster-admin`, `*` em verbs/resources ou acesso irrestrito a `secrets` em todo o cluster.

### Camada Cloud IAM e Infraestrutura
- [ ] **Workload Identity Sem Chaves Estáticas:** Uso de IRSA (AWS), Workload Identity Federation (GCP) ou Managed Identity (Azure) em vez de access keys em secrets.
- [ ] **IAM Least Privilege:** Políticas escopadas a ações e ARNs/recursos específicos, sem `"Action": "*"` ou `"Resource": "*"`.
- [ ] **IMDSv2 e Isolamento de Metadata:** Metadata de instância exigindo IMDSv2 (`hop-limit=1`) e bloqueada via `NetworkPolicy` para workloads sem necessidade.

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Container Root, Privileged, Sem Limites e Sem NetworkPolicy)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-service
spec:
  template:
    spec:
      containers:
        - name: api
          image: myorg/api:latest # Tag mutável
          securityContext:
            privileged: true # Acesso total ao host
            runAsUser: 0     # Root
          env:
            - name: DB_PASSWORD
              value: "supersecret123" # Segredo hardcoded no manifesto
```

### ✅ Depois (Sênior — PSS Restricted, Digest Pinado, CSI Secrets e NetworkPolicy)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-service
spec:
  template:
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          image: myorg/api@sha256:9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          resources:
            requests: { cpu: "100m", memory: "128Mi", ephemeral-storage: "64Mi" }
            limits: { cpu: "500m", memory: "512Mi", ephemeral-storage: "256Mi" }
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir:
            sizeLimit: 64Mi
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
```

## Casos Reais e Cenários de Produção

### Cenário 1: Escape de Container e Comprometimento do Nó via `/var/run/docker.sock`
- **Sintoma:** Um serviço interno de build/preview sofreu uma vulnerabilidade de RCE (Remote Code Execution) e, em menos de 2 minutos, o atacante obteve acesso root ao nó inteiro e leu secrets de todos os outros containers.
- **Causa Raiz:** O container rodava com `/var/run/docker.sock` montado para "facilitar builds dinâmicos". Ter acesso ao socket do daemon Docker equivale a ter `root` no host, permitindo subir um container privilegiado montando `/` do host.
- **Resolução:**
  1. Removida completamente a montagem do socket Docker em todos os workloads.
  2. Migrados builds em cluster para ferramentas rootless/daemonless (**Kaniko** ou **BuildKit rootless**) em namespace isolado com `Pod Security Standards: Restricted`.
  3. Adicionada política no Kyverno bloqueando qualquer `hostPath` ou `privileged: true` no admission control.

### Cenário 2: Movimento Lateral no Cluster por Ausência de `NetworkPolicy`
- **Sintoma:** Após comprometimento de um pod de frontend de baixo privilégio, o atacante escaneou a rede interna do cluster e acessou diretamente um serviço interno de Redis e um painel de métricas sem autenticação.
- **Causa Raiz:** O cluster Kubernetes usava rede flat padrão (todo pod fala com todo pod) sem `NetworkPolicy` default-deny, e o serviço de Redis confiava apenas no isolamento de rede interna.
- **Resolução:**
  1. Aplicada `NetworkPolicy` default-deny (ingress e egress) em todos os namespaces de produção com CNI compatível (Cilium/Calico).
  2. Criadas regras explícitas de allowlist por `podSelector` e porta apenas para os pares de serviços autorizados.
  3. Habilitada autenticação (ACL/TLS) no Redis e mTLS via Service Mesh entre microserviços críticos.

## Edge Cases e Armadilhas Críticas
1. **`NetworkPolicy` Sem CNI Compatível (Falsa Sensação de Segurança):** Criar manifestos `NetworkPolicy` em um cluster cujo plugin CNI (ex.: Flannel padrão) não implementa NetworkPolicies faz o Kubernetes aceitar o YAML silenciosamente sem bloquear nenhum tráfego. Sempre valide o bloqueio com teste ativo de conectividade.
2. **Segredos Vazados em Layers Anteriores do Dockerfile:** Executar `COPY secret.key .` e depois `RUN rm secret.key` em outra camada não remove o arquivo da imagem OCI — ele continua acessível na layer anterior. Use `--mount=type=secret` (BuildKit) para segredos de build.
3. **`readOnlyRootFilesystem: true` Quebrando Aplicações em Runtime:** Frameworks que escrevem cache, arquivos temporários ou sockets em `/tmp`, `/var/cache` ou `~/.cache` falham silenciosamente ou entram em `CrashLoopBackOff`. Monte `emptyDir` com `sizeLimit` explícito apenas nos caminhos necessários.
4. **Esquecer `ephemeral-storage` nos `limits`:** Mesmo com limites de CPU e memória, um pod comprometido ou com bug de log pode encher o disco do nó inteiro (`NodeDiskPressure`) e provocar eviction de outros workloads saudáveis.
5. **Token de ServiceAccount Montado por Padrão:** Por padrão, o Kubernetes monta `/var/run/secrets/kubernetes.io/serviceaccount/token` em todo pod. Se o app não fala com o kube-apiserver, defina `automountServiceAccountToken: false` no Pod/ServiceAccount.
6. **Portas Privilegiadas (`< 1024`) com Non-Root:** Ao migrar Nginx/Node/Python para `USER 10001`, fazer bind na porta `80` ou `443` falha com `EACCES`. Configure a aplicação para escutar em porta alta (`8080`/`8443`) e faça o mapeamento no `Service`/`Ingress`.

## Métricas de Sucesso
- 100% dos pods em conformidade com Kubernetes Pod Security Standards (`Restricted`)
- 0 containers rodando como `root` ou `privileged`
- 0 políticas IAM com wildcard administrativo em produção

## Referências
- [CIS Docker & Kubernetes Benchmarks](https://www.cisecurity.org/)
- [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
