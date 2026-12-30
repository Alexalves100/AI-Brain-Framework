# Web Injection, SSRF, CSRF & Deserialization Defense Skill

**Versão:** 1.0.0 | **Status:** Oficial | **Categoria:** Governance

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

## Métricas de Sucesso
- 0 ocorrências de `shell=True`, `pickle.loads`, `yaml.load` inseguro ou `eval`/`exec` em código de produção
- 100% das operações de arquivo com input externo protegidas por `is_relative_to`
- 100% dos clientes HTTP de webhook protegidos contra SSRF

## Referências
- [OWASP Top 10 (2021)](https://owasp.org/www-project-top-ten/)
- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
