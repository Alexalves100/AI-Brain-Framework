# Post-Quantum Cryptography (PQC) & Crypto-Agility Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Preparar sistemas, APIs, bancos de dados e comunicações TLS para a era pós-quântica seguindo os padrões oficiais **NIST PQC** (**FIPS 203 ML-KEM**, **FIPS 204 ML-DSA**, **FIPS 205 SLH-DSA**), implementando **Crypto-Agility** (troca de algoritmos sem reescrever a aplicação) e **TLS Híbrido** contra ataques *Harvest Now, Decrypt Later (HNDL)*.

## Inputs
- Inventário criptográfico (CBOM — *Cryptographic Bill of Materials*): algoritmos, tamanhos de chave, TLS, JWT, PKI e retenção de dados
- Requisitos de confidencialidade de longo prazo (dados que precisam permanecer sigilosos por 10–30+ anos: saúde, governo, financeiro, segredos industriais)

## Outputs
- Inventário criptográfico (CBOM) priorizado por risco HNDL
- Arquitetura de *Crypto-Agility* com versionamento de algoritmo/chave (`alg_id`, `key_id`)
- Roadmap de migração para troca de chaves híbrida (`X25519MLKEM768`) e assinaturas pós-quânticas

## Padrões NIST PQC Oficiais

| Padrão NIST | Algoritmo | Substitui / Complementa | Uso Principal |
| :--- | :--- | :--- | :--- |
| **FIPS 203** | **ML-KEM** (Kyber — 768 / 1024) | RSA-KEM / ECDH | Troca de chaves (TLS 1.3 híbrido `X25519MLKEM768`, encapsulamento de chaves) |
| **FIPS 204** | **ML-DSA** (Dilithium — 65 / 87) | RSA / ECDSA / Ed25519 | Assinatura digital de propósito geral (certificados, artefatos, JWTs futuros) |
| **FIPS 205** | **SLH-DSA** (SPHINCS+) | Assinaturas stateless baseadas em hash | Assinaturas de altíssima longevidade (CA raiz, firmware, software signing) |
| **Simétrico** | **AES-256-GCM** / **SHA-384/512** | AES-128 / SHA-256 (em cenários ultra-sensíveis) | Criptografia simétrica de 256 bits já é resistente ao algoritmo de Grover |

## Invariantes
- **Crypto-Agility Obrigatória:** Nenhum algoritmo criptográfico pode ficar acoplado/hardcoded sem identificador de versão (`version` + `alg` + `key_id`) no envelope de dados.
- **Prioridade HNDL (Dados de Longa Vida):** Dados com retenção >= 10 anos devem migrar primeiro para **TLS 1.3 Híbrido** (`X25519MLKEM768`) e criptografia em repouso **AES-256**.
- **Modo Híbrido na Transição:** Combinar algoritmo clássico (X25519/ECDSA) + PQC (ML-KEM/ML-DSA) durante a transição para manter segurança mesmo se um deles tiver falha futura.
- **Nunca Implementar PQC do Zero:** Usar exclusivamente implementações auditadas (OpenSSL 3.5+, BoringSSL, AWS-LC, Cloudflare/liboqs).

## Interfaces
- `64-cryptography-key-management-skill.md` & `69-zero-trust-mtls-network-skill.md` & `90-digital-signature-pki-icp-skill.md`

## Quando Usar
- Ao planejar arquiteturas de longa duração, gateways TLS, KMS/HSM, sistemas financeiros, saúde, governo e infraestrutura crítica

## Quando NÃO Usar
- Não substituir assinaturas reguladas (ICP-Brasil/eIDAS) por PQC puro antes de os padrões legais/AC-Raiz homologarem o perfil

## Anti-Patterns
- ❌ Achar que "computadores quânticos ainda estão longe" para dados que precisam de sigilo por 20 anos (risco real de *Harvest Now, Decrypt Later*)
- ❌ Armazenar dados criptografados sem metadado de algoritmo/versão da chave (torna a migração impossível sem downtime)
- ❌ Usar implementações experimentais não auditadas de PQC em produção

## Checklist Completo de Implementação e Auditoria
- [ ] Inventário criptográfico (CBOM) mapeando todos os usos de RSA, ECC, DH, AES, TLS, JWT e PKI.
- [ ] Classificação de dados por tempo de confidencialidade exigido (identificar alvos de HNDL).
- [ ] Habilitação de troca de chaves híbrida (`X25519MLKEM768`) em load balancers, CDNs, Nginx/Envoy e gateways TLS 1.3.
- [ ] Padronização de criptografia simétrica em repouso para **AES-256-GCM** (256-bit) e hashes **SHA-256/384/512**.
- [ ] Envelope de dados versionado contendo `{alg, key_id, nonce, ciphertext}` para permitir re-criptografia gradual.
- [ ] Verificação de suporte PQC nos provedores de Cloud KMS / HSM / CDN utilizados.
- [ ] Testes de compatibilidade de tamanho de pacote/handshake (chaves e assinaturas PQC são maiores que ECC — checar MTU, headers e buffers de proxy).
- [ ] Remoção prévia de algoritmos já quebrados (RSA-1024, SHA-1, TLS 1.0/1.1) antes de iniciar migração PQC.
- [ ] Plano de rotação de chaves e re-assinatura de artefatos sem indisponibilidade.
- [ ] Monitoramento de atualizações NIST / IETF / ICP-Brasil para adoção oficial de ML-DSA em certificados.

## Antes vs Depois (Rígido vs Crypto-Agile)

### ❌ Antes (Acoplado — impossível migrar algoritmo sem quebrar dados antigos)
```python
def store_secret(raw_bytes: bytes, key: bytes) -> bytes:
    return encrypt_aes_128_cbc(key, raw_bytes)  # Sem versão, sem alg_id, sem key_id
```

### ✅ Depois (Crypto-Agile — envelope versionado pronto para rotação e PQC)
```python
import json, base64

def build_agile_envelope(alg: str, key_id: str, nonce: bytes, ciphertext: bytes) -> str:
    return json.dumps({
        "v": 1,
        "alg": alg,          # ex.: "AES-256-GCM" ou futuro "HYBRID-X25519-MLKEM768-AES256GCM"
        "kid": key_id,       # versão da chave no KMS
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ct": base64.b64encode(ciphertext).decode("ascii"),
    })
```

## Casos Reais e Cenários de Produção
- **Caso 1 — Falha de handshake TLS com Middleboxes antigos:** Ao ativar `X25519MLKEM768` no proxy de borda, firewalls legados descartaram o `ClientHello` maior que 1 pacote TCP (~1.5KB). **Solução:** testar em staging com tráfego espelhado e atualizar middleboxes/proxies antes do rollout global.
- **Caso 2 — Estouro de limite de header HTTP com tokens assinados PQC:** Assinaturas ML-DSA-65 têm ~3.3KB (muito maiores que Ed25519 de 64 bytes), estourando limites padrão de `8KB` de cookie/header. **Solução:** usar sessões opacas no cookie e manter assinaturas PQC no backend/KMS ou aumentar limites de header onde necessário.

## Edge Cases e Armadilhas Críticas
- **Tamanho de chaves/assinaturas PQC:** ML-KEM-768 (~1.1KB) e ML-DSA-65 (~3.3KB) impactam bancos de dados com colunas `VARCHAR(255)` ou `VARCHAR(512)` — usar `TEXT`/`BYTEA`.
- **Caches de sessão TLS:** Garantir que proxies reversos (Nginx/Envoy/Cloudflare) suportem negociação híbrida sem downgrade silencioso.
- **AES-128 vs AES-256:** Embora AES-128 ainda seja prático, AES-256 oferece margem de segurança confortável contra Grover (128 bits efetivos pós-quânticos).
- **Assinaturas de longo prazo (arquivos legais):** Combinar com carimbo de tempo RFC 3161 (PAdES-B-LTA) para permitir re-selagem criptográfica futura.
- **Dependências legadas:** Bibliotecas antigas de OpenSSL (< 3.2) não suportam ML-KEM nativamente; planejar upgrade de runtime.

## Métricas de Sucesso
- 100% dos serviços críticos mapeados em CBOM atualizado
- 100% dos envelopes de dados criptografados com `alg` e `kid` versionados (*crypto-agile*)

## Referências
- [NIST Post-Quantum Cryptography Standardization (FIPS 203, 204, 205)](https://csrc.nist.gov/projects/post-quantum-cryptography)
- [CISA — Quantum-Readiness Migration Roadmap](https://www.cisa.gov/quantum)
