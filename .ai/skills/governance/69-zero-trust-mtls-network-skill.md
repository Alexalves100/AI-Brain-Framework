# Zero Trust & mTLS Network Security Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Métricas de Sucesso
- 100% do tráfego leste-oeste criptografado com mTLS `STRICT`
- 100% dos namespaces de produção com `NetworkPolicy` default-deny ativa
- Rotação automática de certificados de workload com TTL <= 24h

## Referências
- [NIST SP 800-207 — Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
- [SPIFFE / SPIRE Specification](https://spiffe.io/)
