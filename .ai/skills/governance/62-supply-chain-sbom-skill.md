# Supply Chain & SBOM Security Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Checklist Completo de Implementação e Auditoria

### Camada de Dependências e Lockfiles
- [ ] **Lockfile Determinístico Versionado:** `uv.lock`, `poetry.lock`, `package-lock.json` ou `requirements.lock` commitado e validado no CI com instalação estrita (`--frozen`, `--require-hashes`, `npm ci`).
- [ ] **SCA Bloqueante no CI:** `pip-audit`, `osv-scanner` ou `trivy fs` executando em todo PR e falhando o build para CVEs `CRITICAL`/`HIGH` com fix disponível.
- [ ] **Proteção contra Dependency Confusion:** Pacotes internos usam namespace escopado (`@org/*`) e registries privados configurados com prioridade/isolamento explícito (sem fallback silencioso para PyPI/npm público).
- [ ] **Auditoria de Licenças:** Verificação automatizada de licenças (SPDX) bloqueando copyleft restritivo (`AGPL`, `GPL`) em código proprietário sem aprovação jurídica.

### Camada de CI/CD e Build Pipeline
- [ ] **Pinning de Actions por Commit SHA:** 100% das GitHub Actions de terceiros referenciadas por SHA de 40 caracteres com comentário de versão (`# v4.2.2`).
- [ ] **Permissões Mínimas no Workflow:** Bloco `permissions: {}` no topo do workflow, concedendo escopos específicos apenas no job que precisa (ex.: `id-token: write` somente no job de assinatura).
- [ ] **Zero Scripts Remotos Não Verificados:** Proibido `curl ... | bash`; ferramentas de CI são baixadas com verificação de checksum SHA-256 ou via imagem de container pinada por digest.
- [ ] **Build Hermético e Efêmero:** Builds de release executam em runners efêmeros isolados, sem reutilizar cache de workspace de PRs externos.

### Camada de Artefatos, SBOM e Proveniência
- [ ] **Geração Automática de SBOM:** Cada release gera SBOM em formato CycloneDX ou SPDX JSON contendo dependências diretas e transitivas.
- [ ] **Assinatura e Proveniência (SLSA):** Artefatos, wheels e imagens OCI assinados via Sigstore/Cosign (OIDC keyless) com atestado de proveniência SLSA Level 2+.
- [ ] **Gestão de Exceções (VEX):** Vulnerabilidades sem patch ou não exploráveis no contexto possuem documento VEX/exceção com justificativa técnica e data de expiração.

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Vulnerável a Tag Hijacking, Dependências Mutáveis e Permissões Excessivas)
```yaml
name: Release
on: [push]
# Sem bloco permissions -> herda write-all em vários repositórios
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@main
      - uses: some-org/setup-tool@v2 # Tag mutável pode ser sobrescrita
      - run: |
          curl -sSL https://get.example.com/install.sh | bash
          pip install -r requirements.txt # Sem hashes, sem lockfile
```

### ✅ Depois (Sênior — Least Privilege, SHA Pinning, Hashes e SBOM + Proveniência)
```yaml
name: Release
on:
  push:
    tags: ["v*"]
permissions: {} # Deny-by-default global

jobs:
  build-and-attest:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
      attestations: write
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
        with:
          persist-credentials: false
      - name: Instalar dependências determinísticas com hashes
        run: pip install --require-hashes --no-deps -r requirements.lock
      - name: Auditoria SCA (OSV / pip-audit)
        run: pip-audit --strict --desc
      - name: Gerar SBOM CycloneDX
        run: cyclonedx-py environment --of JSON -o sbom-cyclonedx.json
      - name: Gerar atestado de proveniência SLSA
        uses: actions/attest-build-provenance@c074443f1aee8d4aeeae555aebba3282517141b2 # v2.2.3
        with:
          subject-path: "dist/*"
```

## Casos Reais e Cenários de Produção

### Cenário 1: Comprometimento de GitHub Action via Tag Mutável (Estilo `tj-actions`)
- **Sintoma:** Alertas de egress inesperado no runner de CI e vazamento de secrets de ambiente nos logs de build após uma atualização silenciosa de uma action de terceiros.
- **Causa Raiz:** O workflow referenciava `uses: vendor/action@v3`. O atacante comprometeu o repositório upstream e moveu a tag `v3` para um commit malicioso que lia `/proc/self/environ` e imprimia secrets em base64 nos logs.
- **Resolução:**
  1. Rotacionados imediatamente todos os secrets expostos no repositório e na organização.
  2. Migradas todas as actions para commit SHA completo com Renovate/Dependabot configurado para abrir PRs revisáveis.
  3. Habilitado bloqueio de egress no CI (`step-security/harden-runner`) e `persist-credentials: false` no `actions/checkout`.

### Cenário 2: Dependency Confusion em Pacote Interno Python
- **Sintoma:** Durante um build de staging, um script pós-instalação (`setup.py`) de um pacote interno começou a enviar variáveis de ambiente para um domínio externo.
- **Causa Raiz:** O `pip` estava configurado com `--extra-index-url` apontando para o registry privado, mas o nome `company-auth-utils` não estava reservado no PyPI público. Um atacante publicou `company-auth-utils==99.0.0` no PyPI público, e o `pip` escolheu a versão maior.
- **Resolução:**
  1. Substituído `--extra-index-url` por proxy/registry privado único (`--index-url`) com política de bloqueio de namespaces internos (`company-*`).
  2. Adotado `uv.lock` com verificação de hashes SHA-256 obrigatória (`--require-hashes`).
  3. Reservados os nomes de pacotes internos nos registries públicos quando aplicável.

## Edge Cases e Armadilhas Críticas
1. **Dependências Transitivas Ocultas:** Atualizar apenas dependências diretas deixa CVEs em subdependências. O SCA e o SBOM devem inspecionar o grafo completo resolvido no lockfile/ambiente final.
2. **Instalação via `setup.py` / `postinstall` Malicioso:** Mesmo antes de importar o pacote, `pip install` (sdist) e `npm install` executam código arbitrário. Prefira wheels pré-compiladas (`--only-binary=:all:`) e `npm ci --ignore-scripts` quando possível.
3. **Cache Poisoning no GitHub Actions:** Workflows `pull_request_target` que compartilham cache com `main` permitem que um PR externo envenene artefatos ou dependências cacheadas. Nunca use `pull_request_target` com checkout de código não confiável.
4. **SBOM Gerado na Etapa Errada:** Gerar SBOM a partir do `pyproject.toml` em vez do ambiente/imagem final omite bibliotecas de sistema (`openssl`, `glibc`) e versões exatas instaladas. Gere o SBOM a partir do artefato/imagem construída.
5. **Falsos Positivos e Fadiga de Alertas:** Ignorar todos os alertas de SCA porque "essa função não é chamada" cria pontos cegos. Use VEX (Vulnerability Exploitability eXchange) ou análise de alcançabilidade (*reachability*) com expiração curta.
6. **Pinning de Actions Transitivas:** Uma action pinada por SHA pode invocar internamente outra action por tag ou baixar um binário via `curl` sem checksum. Audite o `action.yml` das actions críticas e prefira actions oficiais ou vendored.

## Métricas de Sucesso
- 100% das releases acompanhadas de SBOM válido (CycloneDX/SPDX)
- 0 vulnerabilidades `CRITICAL` abertas acima do SLA (24–72h)
- 100% dos lockfiles sincronizados e determinísticos

## Referências
- [SLSA — Supply-chain Levels for Software Artifacts](https://slsa.dev/)
- [OWASP CycloneDX SBOM Standard](https://cyclonedx.org/)
- [OpenSSF Scorecard](https://securityscorecards.dev/)
