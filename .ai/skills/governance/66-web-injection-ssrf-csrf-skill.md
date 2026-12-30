# Web Injection, SSRF, CSRF & Deserialization Defense Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Prevenir vulnerabilidades críticas de aplicação web e backend — **SSRF**, **CSRF**, **Desserialização Insegura**, **Path Traversal**, **Command Injection**, **XXE** e **Template Injection (SSTI)** — aplicando validação estrita na entrada, APIs parametrizadas, canonicalização de caminhos e isolamento de rede.

## Inputs
- Código-fonte de handlers HTTP, parsers XML/YAML/JSON, operações de filesystem, chamadas `subprocess` e clientes HTTP (`requests`, `urllib`, `httpx`)
- Configuração de cookies, sessões, headers HTTP (CSP, HSTS, X-Content-Type-Options)

## Outputs
- Diagnóstico de vulnerabilidades críticas de injeção e boundary
- Código corrigido com testes unitários de regressão para cada vetor
- Checklist de headers de segurança HTTP

## Matriz de Vetores e Defesas

| Vulnerabilidade | Padrão Perigoso | Defesa Obrigatória |
| :--- | :--- | :--- |
| **Command Injection** | `os.system(cmd)`, `subprocess.run(cmd, shell=True)` | Passar lista de argumentos (`shell=False`) + allowlist de valores |
| **Desserialização Insegura** | `pickle.loads()`, `yaml.load()` sem `SafeLoader`, `marshal.loads()` | Usar `json.loads()` ou `yaml.safe_load()`; nunca desserializar `pickle` não confiável |
| **Path Traversal** | `open(os.path.join(BASE, user_file))` sem checagem | `Path(BASE, user_file).resolve().is_relative_to(BASE.resolve())` |
| **SSRF** | `requests.get(user_url)` | Validar esquema (`https`), resolver DNS e bloquear IPs privados/loopback/link-local (`169.254.169.254`) |
| **CSRF** | Mutações via cookie sem token anti-CSRF | `SameSite=Lax/Strict` + token anti-CSRF sincronizado + validar `Origin`/`Referer` |
| **XXE** | `xml.etree.ElementTree` / `lxml` com entidades externas | Usar `defusedxml` e desabilitar DTD/entidades externas |
| **SSTI** | `jinja2.Template(user_input).render()` | Nunca renderizar input do usuário como template; usar templates estáticos com autoescape |

## Invariantes
- **Zero `shell=True` com Input Externo:** Execução de processos externos deve sempre usar `shell=False` e lista explícita de argumentos.
- **Zero `pickle` / `yaml.load` Inseguro:** Desserialização de dados vindos da rede ou disco não confiável deve usar apenas formatos seguros (`json`, `yaml.safe_load`).
- **Canonicalização Obrigatória de Paths:** Toda leitura/escrita de arquivo derivada de parâmetro externo deve validar contenção via `.resolve().is_relative_to(base_dir)`.
- **Headers de Segurança:** Toda resposta web deve incluir `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff` e `Referrer-Policy`.

## Interfaces
- `09-security-skill.md` & `61-owasp-api-security-skill.md`
- `framework/engines/security.py` — `SecurityEngine` (detecção estática desses padrões)

## Quando Usar
- Ao manipular uploads, downloads, webhooks, integrações HTTP, execução de comandos ou parsing de arquivos (XML/YAML/templates)
- Durante code reviews de segurança e auditorias SAST

## Quando NÃO Usar
- Para controle de acesso de negócio/roles (use `51-authorization-skill.md` e `61-owasp-api-security-skill.md`)

## Anti-Patterns
- ❌ `yaml.load(data)` ou `yaml.load(data, Loader=yaml.Loader)`
- ❌ `subprocess.Popen(f"convert {filename}", shell=True)`
- ❌ Checar apenas `".." not in filename` (facilmente contornado por encoding/symlinks)
- ❌ Confiar apenas em regex de URL para prevenir SSRF sem validar o IP resolvido

## Exemplos

### Exemplo 1: Prevenção de Path Traversal com Canonicalização
```python
from pathlib import Path

BASE_DIR = Path("/var/app/uploads").resolve()

def safe_read_upload(relative_name: str) -> bytes:
    target = (BASE_DIR / relative_name).resolve()
    if not target.is_relative_to(BASE_DIR):
        raise ValueError("Path traversal attempt blocked")
    return target.read_bytes()
```

### Exemplo 2: Validação Anti-SSRF (Esquema + Bloqueio de IPs Privados)
```python
import ipaddress
import socket
from urllib.parse import urlparse

def validate_outbound_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Only HTTPS URLs with a valid hostname are allowed")

    for info in socket.getaddrinfo(parsed.hostname, None):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError(f"Blocked SSRF target IP: {ip}")
    return url
```

## Checklist Completo de Implementação e Auditoria

### Camada de Entrada & Parsing
- [ ] Garantir que 100% das chamadas `subprocess` utilizam lista de argumentos e `shell=False`, com validação estrita de flags (bloqueio de argumentos começando com `-` quando não esperados).
- [ ] Substituir qualquer uso de `yaml.load()`, `pickle.loads()`, `marshal.loads()` ou `shelve` em dados externos por `json.loads()` ou `yaml.safe_load()` com validação de schema (Pydantic/JSON Schema).
- [ ] Configurar parsers XML com `defusedxml` (ou `resolve_entities=False`, `no_network=True`, `load_dtd=False` no `lxml`) para neutralizar XXE e Billion Laughs.
- [ ] Garantir que motores de template (Jinja2, Mako, Handlebars) nunca recebam strings do usuário como fonte do template e tenham `autoescape=True` ativado globalmente.

### Camada de Filesystem & Uploads
- [ ] Canonicalizar todo path derivado de input externo com `Path.resolve()` e validar contenção com `.is_relative_to(BASE_DIR)` antes de abrir, ler ou gravar.
- [ ] Rejeitar ou desreferenciar symlinks em diretórios de upload e armazenar arquivos com nomes gerados (UUID) fora do webroot.
- [ ] Validar tipo real do arquivo via *magic bytes* (não apenas extensão ou `Content-Type`) e impor limite rígido de tamanho e descompressão (proteção contra Zip Slip e Zip Bomb).

### Camada de Rede & SSRF
- [ ] Restringir requisições de saída (webhooks, importadores de URL, preview de links) apenas a esquemas `https://` e portas explícitas (`443`).
- [ ] Resolver DNS, validar todos os IPs retornados contra faixas privadas, loopback, link-local (`169.254.169.254`), CGNAT (`100.64.0.0/10`) e IPv6 equivalentes (`::1`, `fc00::/7`, `fe80::/10`, `::ffff:0:0/96`), e conectar diretamente ao IP validado com `allow_redirects=False` (ou revalidando cada salto).
- [ ] Bloquear acesso a metadados de cloud na rede/host (ex.: forçar IMDSv2 na AWS com `HttpPutResponseHopLimit=1` e `NetworkPolicy` de egress no Kubernetes).

### Camada Web, Sessão & CSRF
- [ ] Configurar cookies de sessão com `HttpOnly`, `Secure`, `SameSite=Lax` (ou `Strict`) e prefixo `__Host-`.
- [ ] Exigir token anti-CSRF sincronizado (ou double-submit assinado com HMAC) em toda rota mutável (`POST`, `PUT`, `PATCH`, `DELETE`) autenticada por cookie, além de validar `Origin`/`Referer`.
- [ ] Aplicar headers de segurança obrigatórios em todas as respostas: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff` e `Referrer-Policy`.

## Antes vs Depois (Inseguro vs Sênior)

### Inseguro (Vulnerável a SSRF + Redirect Bypass + Command Injection)
```python
import subprocess
import requests

def fetch_and_convert(user_url: str, output_name: str):
    # VULNERÁVEL: SSRF direto para 169.254.169.254 ou rede interna, segue redirects
    resp = requests.get(user_url, timeout=10)
    # VULNERÁVEL: Path Traversal em output_name + Command Injection via shell=True
    path = f"/tmp/uploads/{output_name}"
    with open(path, "wb") as f:
        f.write(resp.content)
    subprocess.run(f"convert {path} {path}.png", shell=True, check=True)
```

### Sênior (Defesa em Profundidade contra SSRF, Path Traversal e Injection)
```python
import ipaddress
import socket
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlparse
import httpx

BASE_DIR = Path("/var/app/uploads").resolve()

def _resolve_safe_ip(hostname: str) -> str:
    infos = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if any([ip.is_private, ip.is_loopback, ip.is_link_local, ip.is_reserved, ip.is_multicast]):
            raise ValueError(f"IP bloqueado por política anti-SSRF: {ip}")
    return infos[0][4][0]

def fetch_and_convert_safe(user_url: str) -> Path:
    parsed = urlparse(user_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.port not in (None, 443):
        raise ValueError("Apenas URLs HTTPS na porta 443 são permitidas")

    _resolve_safe_ip(parsed.hostname)
    with httpx.Client(follow_redirects=False, timeout=5.0) as client:
        resp = client.get(user_url)
        resp.raise_for_status()

    safe_id = uuid.uuid4().hex
    src = (BASE_DIR / f"{safe_id}.img").resolve()
    dst = (BASE_DIR / f"{safe_id}.png").resolve()
    if not (src.is_relative_to(BASE_DIR) and dst.is_relative_to(BASE_DIR)):
        raise ValueError("Violação de contenção de diretório")

    src.write_bytes(resp.content)
    # shell=False + separador "--" impede argument injection
    subprocess.run(["/usr/bin/convert", "--", str(src), str(dst)], shell=False, check=True, timeout=15)
    return dst
```

## Casos Reais e Cenários de Produção

### Cenário 1: Exfiltração de Credenciais IAM via SSRF em Webhook de PDF
- **Sintoma:** Um serviço de geração de relatórios em PDF aceitava URLs de logotipos enviados por clientes. Um atacante enviou uma URL pública que retornava `HTTP 302` apontando para `http://169.254.169.254/latest/meta-data/iam/security-credentials/`.
- **Causa Raiz:** O validador checava a URL inicial antes da requisição, mas o cliente HTTP seguia redirecionamentos automaticamente (`allow_redirects=True`) sem revalidar o destino final, e a instância EC2 ainda aceitava IMDSv1.
- **Resolução Exata:** Desabilitado `follow_redirects` no cliente HTTP (com validação de IP a cada salto quando redirects são necessários), ativado IMDSv2 obrigatório (`HttpTokens=required`) na infraestrutura AWS e aplicado egress proxy dedicado com allowlist.

### Cenário 2: Execução Remota de Código (RCE) via Desserialização em Fila de Jobs
- **Sintoma:** Workers assíncronos em Python consumiam payloads de uma fila Redis compartilhada usando `pickle.loads()`. Após um vazamento de credencial de leitura/escrita no Redis de staging conectado à mesma rede, um payload malicioso executou comandos arbitrários no worker.
- **Causa Raiz:** Uso de `pickle` como formato de serialização de mensagens de fila, confundindo dados estruturados com objetos executáveis.
- **Resolução Exata:** Migração imediata do serializer para `JSON` estrito com validação Pydantic na entrada do worker, rotação de credenciais Redis com ACLs por prefixo de chave e adição de regra SAST bloqueando `pickle` e `yaml.load` no CI.

## Edge Cases e Armadilhas Críticas

1. **DNS Rebinding (TOCTOU em SSRF):** Validar o IP via `socket.getaddrinfo()` e depois chamar `requests.get(url)` faz duas resoluções DNS; um servidor DNS malicioso pode retornar um IP público na 1ª consulta e `169.254.169.254` na 2ª. *Mitigação:* fixar a conexão no IP validado (custom transport/DNS pinning) ou rotear tráfego de saída por um egress proxy isolado.
2. **Representações Alternativas de IP e IPv4-mapped IPv6:** URLs como `http://2130706433`, `http://0x7f000001` ou `http://[::ffff:169.254.169.254]` burlam regexes simples. *Mitigação:* sempre usar `ipaddress.ip_address()` após resolução real e checar `ip.ipv4_mapped` quando for IPv6.
3. **Argument Injection mesmo com `shell=False`:** Passar `["git", "clone", user_input]` permite que `user_input="--upload-pack=sh -c ..."` execute comandos. *Mitigação:* usar o separador `--` antes de argumentos posicionais e validar allowlist de caracteres.
4. **Zip Slip e Symlinks em Arquivos Compactados:** Extrair `.zip` ou `.tar.gz` com `tarfile.extractall()` pode gravar arquivos fora do destino via `../../` ou links simbólicos internos. *Mitigação:* inspecionar cada membro antes da extração (ou usar `filter="data"` no Python 3.12+) e bloquear links simbólicos/hardlinks.
5. **Prefix Bypass em Path Traversal com `startswith`:** Checar `str(target).startswith("/var/app/uploads")` falha para `/var/app/uploads_secret/file`. *Mitigação:* usar exclusivamente `Path.resolve().is_relative_to(BASE_DIR)`.
6. **CSRF em APIs JSON com `Content-Type: text/plain`:** Navegadores permitem `POST` cross-origin sem preflight CORS se o `Content-Type` for `text/plain` e o backend fizer parse de JSON ignorando o header. *Mitigação:* rejeitar estritamente requisições sem `Content-Type: application/json` exato e exigir header customizado ou token anti-CSRF.

## Métricas de Sucesso
- 0 ocorrências de `shell=True`, `pickle.loads`, `yaml.load` inseguro ou `eval`/`exec` em código de produção
- 100% das operações de arquivo com input externo protegidas por `is_relative_to`
- 100% dos clientes HTTP de webhook protegidos contra SSRF

## Referências
- [OWASP Top 10 (2021)](https://owasp.org/www-project-top-ten/)
- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
