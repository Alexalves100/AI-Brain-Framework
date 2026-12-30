# Cryptography & Key Management Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Garantir o uso correto de primitivas criptográficas modernas para dados em trânsito, dados em repouso, hashing de senhas, integridade de mensagens e gestão do ciclo de vida de chaves (geração, armazenamento em KMS/HSM, rotação e revogação), eliminando algoritmos obsoletos e erros clássicos de implementação.

## Inputs
- Requisitos de confidencialidade, integridade e retenção de dados (LGPD/PCI/SOC 2)
- Código-fonte que manipula senhas, tokens, assinaturas, criptografia simétrica/assimétrica ou TLS
- Arquitetura de KMS/Vault e políticas de rotação

## Outputs
- Especificação criptográfica aprovada (algoritmos, tamanhos de chave, modos de operação)
- Implementação segura usando bibliotecas auditadas (`cryptography`, `argon2-cffi`, `secrets`)
- Plano de rotação de chaves (Envelope Encryption / Key Versioning) sem downtime

## Padrões Criptográficos Recomendados (Baseline Atual)

| Caso de Uso | Recomendado (Usar) | Proibido (Nunca Usar) |
| :--- | :--- | :--- |
| **Criptografia Simétrica (AEAD)** | `AES-256-GCM`, `ChaCha20-Poly1305` | `DES`, `3DES`, `RC4`, `AES-ECB`, `AES-CBC` sem HMAC |
| **Hashing de Senhas** | `Argon2id` (preferencial), `scrypt`, `bcrypt` | `MD5`, `SHA-1`, `SHA-256` puro sem salt/KDF |
| **Hash de Integridade / HMAC** | `SHA-256`, `SHA-384`, `SHA-512`, `BLAKE2b`, `HMAC-SHA256` | `MD5`, `SHA-1` |
| **Assinatura Digital / JWT** | `Ed25519 (EdDSA)`, `ECDSA (P-256/P-384)`, `RSA-PSS (>= 3072 bits)` | `RSA-1024`, `HS256` com segredo fraco, `alg: none` |
| **Aleatoriedade (CSPRNG)** | `secrets` (Python), `crypto.randomBytes` (Node), `os.urandom` | `random.random()`, `Math.random()`, `time()` |
| **Transporte (TLS)** | `TLS 1.3` (mínimo `TLS 1.2` com forward secrecy) | `SSLv3`, `TLS 1.0`, `TLS 1.1`, `verify=False` |
| **Gestão de Chaves** | Envelope Encryption com KMS/HSM + rotação periódica | Chaves hardcoded no código ou `.env` versionado |

## Invariantes
- **Nunca Inventar Criptografia Própria:** Usar exclusivamente bibliotecas padrão e auditadas.
- **Nonce Único:** Em `AES-GCM` / `ChaCha20-Poly1305`, **nunca** reutilizar o mesmo `(chave, nonce)`.
- **Comparação em Tempo Constante:** Toda comparação de tokens, assinaturas ou HMACs deve usar `hmac.compare_digest` para evitar *timing attacks*.
- **Verificação TLS Obrigatória:** `verify=False` / `InsecureSkipVerify=true` é estritamente proibido em produção.
- **Versionamento de Chaves:** Todo dado criptografado deve armazenar o `key_id` (versão da chave) para permitir rotação transparente.

## Interfaces
- `37-secrets-management-skill.md` — Armazenamento e rotação de segredos
- `10-privacy-skill.md` — Proteção e anonimização de PII (LGPD)
- `framework/engines/security.py` — Detecção de hashes fracos, TLS desabilitado e PRNG inseguro

## Quando Usar
- Ao armazenar senhas, tokens, PII ou chaves de API
- Ao implementar assinatura de webhooks, JWTs, criptografia de arquivos ou comunicação serviço-a-serviço

## Quando NÃO Usar
- Para checksums não-criptográficos de performance (ex.: deduplicação em cache local sem requisito de segurança — ainda assim, documentar explicitamente)

## Anti-Patterns
- ❌ Usar `hashlib.md5()` ou `hashlib.sha1()` para senhas ou integridade de segurança
- ❌ Usar `random.choice()` para gerar tokens de sessão, códigos de reset ou API keys
- ❌ Desabilitar validação de certificado (`requests.get(url, verify=False)`)
- ❌ Usar `==` para comparar assinaturas HMAC ou API keys

## Exemplos

### Exemplo 1: Criptografia Autenticada (AES-256-GCM) com Nonce CSPRNG
```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_field(key_32bytes: bytes, plaintext: bytes, aad: bytes = b"") -> bytes:
    nonce = os.urandom(12)  # 96-bit nonce único por operação
    aesgcm = AESGCM(key_32bytes)
    ciphertext = aesgcm.encrypt(nonce, plaintext, aad)
    return nonce + ciphertext

def decrypt_field(key_32bytes: bytes, blob: bytes, aad: bytes = b"") -> bytes:
    nonce, ciphertext = blob[:12], blob[12:]
    return AESGCM(key_32bytes).decrypt(nonce, ciphertext, aad)
```

### Exemplo 2: Verificação de Webhook HMAC em Tempo Constante
```python
import hashlib
import hmac

def verify_webhook_signature(secret: bytes, payload: bytes, signature_header: str) -> bool:
    expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)
```

## Métricas de Sucesso
- 0 usos de algoritmos proibidos (`MD5`, `SHA-1`, `DES`, `ECB`, `random` para tokens) no repositório
- 100% das chaves de criptografia gerenciadas por KMS com rotação documentada
- 100% das conexões externas usando TLS >= 1.2 com validação de certificado ativa

## Referências
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
- [NIST SP 800-57 — Recommendation for Key Management](https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final)
