# Cryptography & Key Management Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Checklist Completo de Implementação e Auditoria

### Camada de Primitivas e Senhas
- [ ] **Algoritmos Modernos Exclusivos:** Apenas `AES-256-GCM` ou `ChaCha20-Poly1305` para criptografia simétrica; zero ocorrências de `DES`, `3DES`, `RC4`, `AES-ECB`, `MD5` ou `SHA-1` para fins de segurança.
- [ ] **Hashing de Senhas Resistente a GPU:** Uso de `Argon2id` (parâmetros OWASP: `m >= 19 MiB`, `t >= 2`, `p = 1`) ou `scrypt`/`bcrypt` com salt único gerado por CSPRNG.
- [ ] **CSPRNG em Toda Geração de Segredos:** Tokens de sessão, API keys, nonces, salts e códigos OTP gerados exclusivamente com `secrets` / `os.urandom` / `crypto.randomBytes`.
- [ ] **Comparação em Tempo Constante:** Toda verificação de HMAC, assinatura, token ou API key usa `hmac.compare_digest` (nunca `==`).

### Camada de Transporte (TLS) e Assinaturas
- [ ] **TLS 1.3 / 1.2 Hardened:** TLS 1.3 preferencial (mínimo TLS 1.2 com cifras AEAD + forward secrecy); validação de certificado e hostname sempre ativa (`verify=True`).
- [ ] **JWT e Assinaturas Assimétricas:** Uso de `Ed25519 (EdDSA)` ou `ES256`/`RS256` com allowlist explícita de algoritmo no verificador; chaves privadas nunca compartilhadas entre serviços consumidores.
- [ ] **AAD em Criptografia Autenticada:** `AES-GCM` inclui Associated Authenticated Data (ex.: `tenant_id:record_id:field_name`) para impedir troca de ciphertext entre registros (*ciphertext swapping*).

### Camada de Gestão de Chaves (KMS / Rotação)
- [ ] **Envelope Encryption:** Dados criptografados com DEK (Data Encryption Key) única, e a DEK criptografada por KEK (Key Encryption Key) gerenciada em KMS/HSM (AWS KMS, GCP KMS, Vault Transit).
- [ ] **Versionamento Explícito de Chaves:** Todo blob criptografado armazena `key_id` / versão da chave para permitir rotação sem downtime e re-criptografia gradual.
- [ ] **Separação de Chaves por Ambiente e Propósito:** Chaves distintas para dev/staging/prod e separação estrita entre chaves de assinatura e chaves de criptografia.
- [ ] **Rotação e Revogação Testadas:** Procedimento automatizado e testado de rotação de KEK/DEK e revogação emergencial em caso de comprometimento.

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Vulnerável a AES-ECB, Nonce Fixo, Timing Attack e Chave Hardcoded)
```python
import hashlib
from Crypto.Cipher import AES

SECRET_KEY = b"minha-chave-fixa-16b"  # Hardcoded e apenas 128 bits

def encrypt_pii(cpf: str) -> bytes:
    # AES-ECB vaza padrões idênticos e não oferece integridade
    padded = cpf.encode().ljust(32, b" ")
    return AES.new(SECRET_KEY, AES.MODE_ECB).encrypt(padded)

def verify_token(provided: str, expected: str) -> bool:
    # Vulnerável a timing attack e usa SHA-1 fraco
    return hashlib.sha1(provided.encode()).hexdigest() == expected
```

### ✅ Depois (Sênior — AES-256-GCM com Versionamento, AAD e Tempo Constante)
```python
import base64
import hashlib
import hmac
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_pii(key_ring: dict[str, bytes], active_key_id: str, plaintext: str, aad: bytes) -> str:
    nonce = os.urandom(12)  # 96-bit CSPRNG único por operação
    ct = AESGCM(key_ring[active_key_id]).encrypt(nonce, plaintext.encode("utf-8"), aad)
    payload = base64.urlsafe_b64encode(nonce + ct).decode("ascii")
    return f"{active_key_id}:{payload}"

def decrypt_pii(key_ring: dict[str, bytes], token: str, aad: bytes) -> str:
    key_id, b64_payload = token.split(":", 1)
    raw = base64.urlsafe_b64decode(b64_payload.encode("ascii"))
    nonce, ct = raw[:12], raw[12:]
    return AESGCM(key_ring[key_id]).decrypt(nonce, ct, aad).decode("utf-8")

def verify_api_key_hash(provided_key: str, stored_sha256_hex: str) -> bool:
    computed = hashlib.sha256(provided_key.encode("utf-8")).hexdigest()
    return hmac.compare_digest(computed, stored_sha256_hex)
```

## Casos Reais e Cenários de Produção

### Cenário 1: Falha Catastrófica de Confidencialidade por Reuso de Nonce em AES-GCM
- **Sintoma:** Auditoria externa identificou que um serviço de criptografia de arquivos reutilizava o mesmo nonce determinístico (`b"\x00" * 12`) em todas as operações com a mesma DEK.
- **Causa Raiz:** Um desenvolvedor fixou o nonce para tentar fazer "criptografia determinística" visando buscar registros criptografados no banco. No modo GCM, reutilizar `(key, nonce)` expõe o XOR dos plaintexts e permite recuperar a chave de autenticação GHASH, quebrando confidencialidade e integridade.
- **Resolução:**
  1. Substituído imediatamente por `os.urandom(12)` por operação e rotacionada a chave comprometida via KMS.
  2. Para busca exata em campos sensíveis (ex.: CPF/e-mail), implementado **Blind Index** separado usando `HMAC-SHA256(blind_index_key, normalized_value)` em coluna indexada, mantendo o dado original em `AES-256-GCM` com nonce aleatório.

### Cenário 2: Downtime na Rotação de Chave JWT sem Suporte a Múltiplas Chaves (`kid`)
- **Sintoma:** Ao rotacionar a chave de assinatura de JWT após suspeita de vazamento, 100% dos usuários ativos receberam `401 Unauthorized` simultaneamente, gerando tempestade de logins (thundering herd) que derrubou o serviço de autenticação.
- **Causa Raiz:** O validador de JWT aceitava apenas uma única chave pública carregada de variável de ambiente, sem suporte a JWKS ou header `kid` (Key ID).
- **Resolução:**
  1. Implementado endpoint JWKS (`/.well-known/jwks.json`) publicando múltiplas chaves ativas identificadas por `kid`.
  2. Estabelecida janela de rotação em 3 fases: publicar nova chave pública → assinar novos tokens com nova chave → remover chave antiga após expiração máxima dos tokens (`exp`).

## Edge Cases e Armadilhas Críticas
1. **Limite de Volume de Nonces Aleatórios em AES-GCM:** Com nonces aleatórios de 96 bits, o paradoxo do aniversário limita o uso seguro da mesma chave a cerca de $2^{32}$ (~4 bilhões) de criptografias. Para volumes massivos, use `AES-GCM-SIV`, `XChaCha20-Poly1305` (nonce de 192 bits) ou rotacione DEKs por lote/tenant.
2. **Ciphertext Swapping Sem AAD:** Sem vincular o contexto no AAD (`tenant_id`, `user_id`, `column_name`), um atacante com acesso de escrita ao banco pode copiar o campo criptografado de um usuário para o registro de outro e fazer a aplicação descriptografá-lo legitimamente.
3. **Vazamento de Tamanho (Length Leakage) e Compressão (CRIME/BREACH):** Criptografia AEAD protege o conteúdo, mas não o comprimento do plaintext. Nunca comprima dados secretos junto com dados controlados pelo atacante antes de criptografar.
4. **Truncamento Silencioso no `bcrypt` (72 bytes):** `bcrypt` ignora silenciosamente qualquer byte após o 72º caractere da senha. Prefira `Argon2id`; se precisar manter `bcrypt`, valide o limite ou aplique pré-hash documentado com cuidado (evitando null-byte truncation).
5. **Chaves em Memória e Logs de Crash:** Exceções não tratadas ou `repr()` de objetos de configuração podem despejar chaves em logs/Sentry. Use wrappers opacos (`SecretStr` / `SecretBytes`) que mascaram o valor em `__repr__` e `__str__`.
6. **Chave Simétrica Reutilizada entre Criptografia e Assinatura:** Usar o mesmo segredo para AES e HMAC pode abrir ataques cross-protocol. Derive subchaves distintas com **HKDF** (`HKDF-SHA256`) usando `info` explícito por finalidade.

## Métricas de Sucesso
- 0 usos de algoritmos proibidos (`MD5`, `SHA-1`, `DES`, `ECB`, `random` para tokens) no repositório
- 100% das chaves de criptografia gerenciadas por KMS com rotação documentada
- 100% das conexões externas usando TLS >= 1.2 com validação de certificado ativa

## Referências
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
- [NIST SP 800-57 — Recommendation for Key Management](https://csrc.nist.gov/publications/detail/sp/800-57-part-1/rev-5/final)
