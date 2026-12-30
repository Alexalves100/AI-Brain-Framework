# Zero Trust & mTLS Network Security Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Projetar e validar arquiteturas de rede **Zero Trust** (*Never Trust, Always Verify*), implementando autenticação mútua serviço-a-serviço (**mTLS**), identidades criptográficas de workload (**SPIFFE/SPIRE**), microsegmentação e egress filtering para eliminar confiança implícita baseada apenas em IP ou perímetro de VPC.

## Inputs
- Topologia de microsserviços, ingress/egress e comunicação interna
- Configuração de Service Mesh (Istio/Linkerd), Envoy, Nginx ou Kubernetes NetworkPolicies

## Outputs
- Política de comunicação serviço-a-serviço (allowlist explícita de identidade e porta)
- Configuração de mTLS estrito (`STRICT`) com rotação automática de certificados curtos
- Regras de microsegmentação e controle de egress

## Pilares Zero Trust

| Pilar | Regra Técnica | Implementação Padrão |
| :--- | :--- | :--- |
| **Identidade Forte** | Toda requisição carrega identidade criptográfica verificável | SPIFFE ID (`spiffe://domain/ns/prod/sa/api`) + mTLS |
| **Menor Privilégio em Rede** | Default-deny para tráfego L3/L4 e L7 | Kubernetes `NetworkPolicy` + Istio `AuthorizationPolicy` |
| **Certificados Efêmeros** | Certificados curtos com rotação automática | TTL <= 24h via cert-manager / SPIRE |
| **Egress Controlado** | Serviços não acessam a internet livremente | Egress Gateway + allowlist de FQDNs externos |
| **Verificação Contínua** | Cada salto valida identidade e escopo | Validar JWT do usuário + certificado mTLS do caller |

## Invariantes
- **Zero Tráfego Interno em Texto Claro:** Comunicação entre serviços em produção DEVE usar mTLS (`STRICT`).
- **Default-Deny Lateral:** Nenhum pod/serviço pode falar com o banco de dados ou serviços internos sem política explícita.
- **Sem Confiança por IP:** Nunca autorizar requisições administrativas apenas por estarem em `10.0.0.0/8` ou na mesma VPC.

## Interfaces
- `65-container-k8s-cloud-hardening-skill.md` — Hardening de cluster e pods
- `64-cryptography-key-management-skill.md` — TLS 1.3 e gestão de certificados

## Quando Usar
- Em arquiteturas de microsserviços, Kubernetes, APIs internas e ambientes multi-tenant

## Quando NÃO Usar
- Em scripts CLI locais sem comunicação em rede

## Anti-Patterns
- ❌ Configurar mTLS em modo `PERMISSIVE` indefinidamente em produção
- ❌ Permitir egress irrestrito (`0.0.0.0/0`) a partir de pods que acessam dados sensíveis
- ❌ Usar certificados autoassinados com validade de 10 anos sem rotação

## Exemplos

### Exemplo 1: Kubernetes NetworkPolicy Default-Deny + Allowlist Explícita
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-allow-only-gateway
  namespace: production
spec:
  podSelector:
    matchLabels:
      app: orchestrator-api
  policyTypes: ["Ingress", "Egress"]
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: api-gateway
      ports:
        - protocol: TCP
          port: 8443
```

## Checklist Completo de Implementação e Auditoria

### Identidade de Workload & mTLS
- [ ] Emitir identidades criptográficas únicas por workload (SPIFFE ID `spiffe://<trust-domain>/ns/<ns>/sa/<sa>`) via SPIRE ou Service Mesh (Istio/Linkerd), eliminando chaves estáticas compartilhadas.
- [ ] Aplicar `PeerAuthentication` em modo `STRICT` em 100% dos namespaces de produção, bloqueando qualquer tráfego interno em texto claro.
- [ ] Configurar rotação automática de certificados de workload com TTL <= 24h (idealmente 1h–12h) e monitoramento de expiração antes de atingir 50% do tempo de vida.
- [ ] Restringir TLS para versão `1.3` (ou `1.2+` com cipher suites AEAD modernos) e desabilitar renegociação e compressão TLS.

### Microsegmentação & Autorização L3/L4/L7
- [ ] Aplicar `NetworkPolicy` *default-deny* para `Ingress` e `Egress` em todos os namespaces de produção antes de criar regras de liberação.
- [ ] Definir regras explícitas de `AuthorizationPolicy` (L7) vinculando identidade do caller (`principals`), método HTTP e caminho exato (ex.: apenas `POST /v1/events` a partir de `sa/ingestor`).
- [ ] Exigir verificação dupla em chamadas internas originadas por usuários: certificado mTLS do serviço chamador + validação de JWT/escopo do usuário final.
- [ ] Remover qualquer regra de firewall ou código de aplicação que confie em faixas de IP interno (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) como prova de autenticação.

### Controle de Egress & Observabilidade
- [ ] Bloquear egress irrestrito (`0.0.0.0/0`) a partir de pods de aplicação; rotear chamadas externas por Egress Gateway com allowlist explícita de FQDNs e portas.
- [ ] Bloquear explicitamente acesso ao endpoint de metadados da cloud (`169.254.169.254/32`) para pods que não necessitam de credenciais de instância.
- [ ] Habilitar logs de fluxo de rede (Cilium Hubble / VPC Flow Logs / Envoy access logs) com alertas para conexões negadas (*policy drops*) e falhas de handshake mTLS.

## Antes vs Depois (Inseguro vs Sênior)

### Inseguro (Confiança por Perímetro + mTLS Permissivo + Egress Aberto)
```yaml
# VULNERÁVEL: aceita texto claro em produção e permite qualquer pod acessar o serviço
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default
  namespace: production
spec:
  mtls:
    mode: PERMISSIVE # Permite downgrade para HTTP plano sem autenticação
---
# VULNERÁVEL: sem NetworkPolicy default-deny, qualquer pod comprometido acessa o banco e a internet
```

### Sênior (mTLS STRICT + Autorização L7 por Identidade SPIFFE + Default-Deny)
```yaml
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default-strict-mtls
  namespace: production
spec:
  mtls:
    mode: STRICT
---
apiVersion: security.istio.io/v1beta1
kind: AuthorizationPolicy
metadata:
  name: billing-api-allow-only-checkout
  namespace: production
spec:
  selector:
    matchLabels:
      app: billing-api
  action: ALLOW
  rules:
    - from:
        - source:
            principals: ["cluster.local/ns/production/sa/checkout-service"]
      to:
        - operation:
            methods: ["POST"]
            paths: ["/v1/charges"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: production
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
```

## Casos Reais e Cenários de Produção

### Cenário 1: Movimentação Lateral Após Comprometimento de Pod de Marketing
- **Sintoma:** Uma vulnerabilidade em um CMS rodando no mesmo cluster Kubernetes permitiu execução de comandos no pod. A partir dele, o atacante varreu a rede interna e acessou diretamente o endpoint administrativo sem autenticação do serviço de faturamento.
- **Causa Raiz:** O cluster operava com modelo de perímetro plano (sem `NetworkPolicy` default-deny) e o serviço de faturamento confiava em requisições vindas da sub-rede privada do cluster.
- **Resolução Exata:** Aplicado `NetworkPolicy` default-deny em todos os namespaces, habilitado mTLS `STRICT` via Service Mesh e criada `AuthorizationPolicy` permitindo acesso ao serviço de faturamento apenas pela identidade SPIFFE do `api-gateway` e do `checkout-service`.

### Cenário 2: Indisponibilidade Total por Falha Silenciosa na Rotação de Certificado CA
- **Sintoma:** Todos os serviços em produção começaram a retornar `503 UC` simultaneamente após 1 ano de operação, derrubando a comunicação leste-oeste.
- **Causa Raiz:** O certificado intermediário da CA do mesh expirou sem alerta prévio e sem automação de rotação (trust bundle não foi atualizado com antecedência).
- **Resolução Exata:** Integrado `cert-manager` com Vault/KMS para rotação automática de CAs intermediárias, configurados alertas Prometheus para expiração de CA (< 30 dias) e certificados de workload (< 6h) e adicionado teste periódico de rotação em staging.

## Edge Cases e Armadilhas Críticas

1. **Quebra de DNS ao Aplicar Default-Deny Egress:** Uma `NetworkPolicy` de egress default-deny bloqueia também consultas UDP/TCP na porta 53 para o CoreDNS, parando toda resolução de nomes do namespace. *Mitigação:* incluir regra explícita de egress para o namespace `kube-system` (label `k8s-app: kube-dns`) nas portas `53/UDP` e `53/TCP`.
2. **Probes do Kubelet Bloqueadas por mTLS `STRICT`:** O `kubelet` executa `livenessProbe` e `readinessProbe` fora do mesh (sem certificado mTLS), causando restarts em loop se o sidecar não reescrever probes. *Mitigação:* manter `holdApplicationUntilProxyStarts` e `rewriteAppHTTPProbers: true` no Istio ou expor healthchecks em porta dedicada sem dados sensíveis.
3. **Bypass do Sidecar (Direct IP / `NET_RAW`):** Se um pod comprometido tiver privilégios elevados ou conseguir alterar `iptables`, pode contornar o proxy sidecar e falar direto na rede. *Mitigação:* combinar Service Mesh (L7) com `NetworkPolicy` via CNI (Cilium/Calico em L3/L4) e remover capacidades Linux (`drop: ["ALL"]`) dos containers.
4. **Certificados Efêmeros Sem Revogação Imediata:** mTLS com certificados curtos reduz a janela de risco, mas se um workload for comprometido durante um TTL de 24h, o certificado continua válido até expirar. *Mitigação:* reduzir TTL para 1h–4h em serviços críticos e revogar o acesso imediatamente removendo a identidade na `AuthorizationPolicy` (efeito instantâneo no plano de dados).
5. **CNI Sem Suporte a `NetworkPolicy`:** Criar objetos `NetworkPolicy` em clusters usando CNI básico (ex.: Flannel padrão) resulta em políticas silenciosamente ignoradas. *Mitigação:* validar que o CNI (Cilium, Calico, VPC CNI com policy agent) suporta e aplica efetivamente `NetworkPolicy` através de testes automatizados de conectividade negativa.

## Métricas de Sucesso
- 100% do tráfego leste-oeste criptografado com mTLS `STRICT`
- 100% dos namespaces de produção com `NetworkPolicy` default-deny ativa
- Rotação automática de certificados de workload com TTL <= 24h

## Referências
- [NIST SP 800-207 — Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
- [SPIFFE / SPIRE Specification](https://spiffe.io/)
