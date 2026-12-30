# Supply Chain & SBOM Security Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Proteger toda a cadeia de suprimentos de software (Software Supply Chain) desde a escolha de dependências até o build e distribuição de artefatos, implementando **SBOM (Software Bill of Materials)**, **SCA (Software Composition Analysis)**, pinning por hash, verificação de proveniência (**SLSA**) e prevenção contra ataques de *typosquatting* e *dependency confusion*.

## Inputs
- Manifestos e lockfiles (`pyproject.toml`, `requirements.txt`, `package-lock.json`, `poetry.lock`, `uv.lock`, `Cargo.lock`, `go.sum`)
- Pipelines CI/CD (`.github/workflows/*.yml`, `Dockerfile`)
- Políticas de licenças e thresholds de CVEs aceitáveis

## Outputs
- SBOM em formato padrão (**CycloneDX** ou **SPDX** JSON)
- Relatório SCA de vulnerabilidades (CVE/GHSA/OSV) com plano de atualização
- Política de pinning de dependências e GitHub Actions por commit SHA
- Atestado de proveniência de build (SLSA)

## Controles Essenciais de Supply Chain

| Camada | Ameaça | Controle Obrigatório |
| :--- | :--- | :--- |
| **Dependências** | CVEs conhecidas, pacotes abandonados | SCA contínuo (`pip-audit`, `osv-scanner`, `trivy`, `npm audit`) bloqueando Critical/High |
| **Lockfiles** | Troca silenciosa de versão (supply chain hijacking) | Lockfile obrigatório no Git + instalação determinística (`--require-hashes`, `npm ci`) |
| **Registries** | Dependency Confusion / Typosquatting | Namespaces privados escopados (`@org/*`), verificação de publisher e downloads |
| **CI/CD Actions** | Comprometimento de tag mutável (`@v4`) | Pinning de GitHub Actions por **commit SHA completo** (40 chars) |
| **Build & Release** | Adulteração pós-build | Assinatura de artefatos/imagens com **Sigstore/Cosign** e proveniência **SLSA Level 2+** |
| **SBOM** | Falta de visibilidade em incidentes zero-day | Geração automática de SBOM (CycloneDX/SPDX) anexada a cada release |
| **Licenças** | Risco jurídico (GPL/AGPL em código proprietário) | Verificação automatizada de licenças na esteira de CI |

## Invariantes
- **Zero Dependência Sem Pinning:** Nenhum ambiente de produção ou CI deve instalar pacotes com ranges abertos (`>=`, `*`, `latest`).
- **Actions Pinadas por SHA:** Workflows de CI nunca devem referenciar actions de terceiros apenas por branch (`@main`) ou tag mutável sem revisão.
- **SBOM por Release:** Toda release oficial deve gerar e arquivar seu SBOM correspondente.
- **Bloqueio de CVE Crítica:** Builds com vulnerabilidades `CRITICAL` com correção disponível devem falhar automaticamente no CI.
- **Princípio da Menor Dependência:** Preferir biblioteca padrão quando a funcionalidade for simples; auditar toda nova dependência antes de aprovar.

## Interfaces
- `09-security-skill.md` — Política global de segurança
- `20-release-skill.md` & `57-cicd-skill.md` — Esteira de build e release
- `65-container-k8s-cloud-hardening-skill.md` — Assinatura e scan de imagens de container

## Quando Usar
- Ao adicionar ou atualizar qualquer biblioteca de terceiros
- Ao configurar ou revisar pipelines CI/CD e releases
- Em auditorias de compliance (SOC 2, ISO 27001, Executive Order 14028)

## Quando NÃO Usar
- Para análise estática de lógica de negócio escrita internamente (use `24-security-auditor.md` e `66-web-injection-ssrf-csrf-skill.md`)

## Anti-Patterns
- ❌ Usar `pip install pacote` sem versão fixa ou `requirements.txt` sem lock/hashes
- ❌ Usar `curl https://exemplo.com/install.sh | bash` em Dockerfiles ou CI
- ❌ Referenciar GitHub Actions como `uses: vendor/action@main`
- ❌ Ignorar alertas de Dependabot/SCA por meses sem triagem (VEX / exceção documentada)

## Exemplos

### Exemplo 1: Pinning Seguro de GitHub Actions e Geração de SBOM no CI
```yaml
jobs:
  supply-chain-audit:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      security-events: write
    steps:
      # Pinado por commit SHA imutável (não por tag mutável)
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2

      - name: Scan de vulnerabilidades (OSV / pip-audit)
        run: |
          pip install --require-hashes -r requirements-ci.txt
          pip-audit --strict --desc

      - name: Gerar SBOM CycloneDX
        run: |
          cyclonedx-py environment --of JSON -o sbom-cyclonedx.json
```

### Exemplo 2: Verificação de Integridade com Hashes em Python
```text
# requirements.lock (gerado via uv pip compile --generate-hashes)
requests==2.32.3 \
    --hash=sha256:70761cfe03c773ceb22aa2f671b4757976145175cdfca038c02654d061d6dcc6
```

## Métricas de Sucesso
- 100% das releases acompanhadas de SBOM válido (CycloneDX/SPDX)
- 0 vulnerabilidades `CRITICAL` abertas acima do SLA (24–72h)
- 100% dos lockfiles sincronizados e determinísticos

## Referências
- [SLSA — Supply-chain Levels for Software Artifacts](https://slsa.dev/)
- [OWASP CycloneDX SBOM Standard](https://cyclonedx.org/)
- [OpenSSF Scorecard](https://securityscorecards.dev/)
