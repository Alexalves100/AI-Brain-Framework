# Anti-Scraping & Bot Defense Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Governance

## Capacidade
Proteger sites, catálogos, preços, dados proprietários e APIs públicas contra **web scraping automatizado, bots de IA/crawlers abusivos, credential stuffing e exfiltração em massa**, aplicando defesa em camadas (WAF/CDN, Rate Limiting multidimensional, detecção comportamental/TLS fingerprint, proteção de paginação, honeypots e desafios adaptativos) **sem prejudicar usuários legítimos, acessibilidade nem SEO**.

## Inputs
- Rotas públicas, endpoints de busca/catálogo/listagem, páginas HTML e logs de acesso (IP, ASN, User-Agent, JA3/JA4)
- Requisitos de SEO (quais crawlers são permitidos: Googlebot/Bingbot vs scrapers não autorizados)

## Outputs
- Arquitetura anti-scraping em camadas (Edge/WAF + Aplicação + API)
- Regras de Rate Limiting por IP/ASN/Sessão/Endpoint, proteção de paginação e bloqueio de bots abusivos
- Política de `robots.txt` + detecção ativa (pois scrapers maliciosos ignoram `robots.txt`)

## Defesa em Camadas Contra Web Scraping

| Camada | Técnica | O que Bloqueia |
| :--- | :--- | :--- |
| **1. Edge / CDN / WAF** | TLS Fingerprint (**JA3/JA4**), reputação de ASN/datacenter, HTTP/2 fingerprint | Scrapers simples (`curl`, `python-requests`, `Scrapy`) e redes de VPS/proxies baratos |
| **2. Rate Limiting Adaptativo** | Limite por IP + Sessão + Rota + Velocidade de navegação (sliding window) | Coleta acelerada em massa e enumeração sequencial |
| **3. Desafios Progressivos** | Step-up challenge (JS proof / Managed Challenge) apenas para tráfego suspeito | Headless browsers (`Puppeteer`, `Playwright`) sem atrapalhar usuários normais |
| **4. Blindagem de API & Paginação** | Cursor opaco assinado, limite rígido de páginas públicas, exigir auth após página N | Dump completo do banco via `?page=1..10000` ou IDs sequenciais (`1, 2, 3`) |
| **5. Honeypots & Canary Traps** | Links invisíveis (`aria-hidden="true"`, fora do foco) ou tokens canário em dados | Bots que seguem cegamente todo `href` do HTML ou republicam sua base |
| **6. Política de Crawlers** | `robots.txt` explícito + verificação de Reverse DNS/ASN para bots "oficiais" | Bots que fingem `User-Agent: Googlebot` (spoofing) |

## Invariantes
- **Nunca Confiar Apenas em `robots.txt` ou `User-Agent`:** `robots.txt` é voluntário e `User-Agent` é trivialmente falsificável; toda proteção real deve operar em rede/comportamento/API.
- **Zero Enumeração Sequencial:** Nunca expor IDs auto-incrementais (`/produtos/1`, `/produtos/2`) em rotas sensíveis; usar slugs ou UUIDv4/ULID.
- **Paginação Pública Limitada:** Limitar profundidade de paginação anônima (ex.: máximo 10–20 páginas sem autenticação) e usar cursores opacos assinados (HMAC).
- **SEO & Acessibilidade Preservados:** Nunca bloquear Googlebot verificado (validar via Reverse DNS/IP oficial) nem aplicar desafios que quebrem leitores de tela.

## Interfaces
- `30-rate-limiting-skill.md` & `61-owasp-api-security-skill.md` & `66-web-injection-ssrf-csrf-skill.md`

## Quando Usar
- Em e-commerces (proteção de preços/catálogo), portais SaaS, marketplaces, diretórios, APIs públicas e sites com conteúdo proprietário

## Quando NÃO Usar
- Em páginas estáticas de documentação open-source destinadas a indexação pública irrestrita

## Anti-Patterns
- ❌ Bloquear apenas por IP único (scrapers usam proxies residenciais rotativos e CGNAT compartilha IPs entre milhares de usuários móveis legítimos)
- ❌ Exibir CAPTCHA agressivo para 100% dos usuários humanos logo na primeira página (destrói conversão e acessibilidade)
- ❌ Entregar o JSON inteiro do banco em uma única rota pública `/api/all-products`

## Checklist Completo de Implementação e Auditoria
- [ ] WAF / CDN configurado na borda (Cloudflare / Cloud Armor / AWS WAF) com Bot Management e bloqueio de ASNs de datacenter suspeitos.
- [ ] Rate Limiting multidimensional (por IP, por sessão/cookie, por `tenant_id` e por rota cara como `/search`).
- [ ] Verificação de crawlers legítimos (Googlebot/Bingbot) por Reverse DNS / faixas de IP oficiais (bloquear *User-Agent spoofing*).
- [ ] Paginação pública com teto máximo de itens/páginas e cursores opacos assinados por HMAC.
- [ ] Substituição de IDs sequenciais por UUIDv4/ULID/slugs em recursos sensíveis.
- [ ] Honeypot link invisível (com `rel="nofollow"`, `tabindex="-1"`, `aria-hidden="true"`) para marcar/bloquear bots que o acessam.
- [ ] Desafios adaptativos (*step-up*): aplicar desafio apenas quando o score de risco ultrapassar o limiar, mantendo UX limpa para humanos.
- [ ] Headers de segurança e remoção de dados desnecessários no payload JSON (API3 / BOPLA — não enviar campos internos).
- [ ] Alertas de anomalia no monitoramento (pico súbito de `404` por enumeração, taxa anômala de requisições sem carregamento de assets CSS/JS).
- [ ] Política de resposta escalonada: `429 Too Many Requests` → *tarpit* / desafio → bloqueio temporário (nunca banimento permanente de IP de operadora móvel).

## Antes vs Depois (Exposto vs Protegido)

### ❌ Antes (Exposto — dump trivial do catálogo inteiro)
```python
@app.get("/api/products")
def list_products(page: int = 1, limit: int = 10000):
    # Sem teto de limit, sem limite de página, sem rate limit
    return db.query_all(offset=(page - 1) * limit, limit=limit)
```

### ✅ Depois (Sênior — teto rígido, cursor assinado e proteção contra enumeração)
```python
import hashlib, hmac

MAX_PUBLIC_PAGE_SIZE = 24
MAX_ANONYMOUS_PAGES = 10

def verify_cursor(cursor: str, secret: bytes) -> int:
    try:
        raw_page, sig = cursor.split(".", 1)
        expected = hmac.new(secret, raw_page.encode(), hashlib.sha256).hexdigest()[:16]
        if not hmac.compare_digest(expected, sig):
            raise ValueError("Invalid cursor signature")
        page = int(raw_page)
        if page < 1 or page > MAX_ANONYMOUS_PAGES:
            raise PermissionError("Authentication required for deeper pagination")
        return page
    except ValueError:
        raise ValueError("Malformed pagination cursor")
```

## Casos Reais e Cenários de Produção
- **Caso 1 — Concorrente raspando preços a cada 5 minutos:** Um bot rotacionava 500 IPs de datacenter consultando `/api/v1/prices?limit=5000`. **Solução:** reduzir `limit` máximo para `24`, exigir cursor assinado, bloquear ASNs de datacenter na borda e aplicar desafio adaptativo — tráfego de bots caiu 94% sem afetar clientes.
- **Caso 2 — Bloqueio acidental de usuários de operadora móvel (CGNAT):** Regra de rate limit agressiva apenas por IP bloqueou clientes legítimos em 4G/5G compartilhando o mesmo IP público. **Solução:** chave composta (`IP + JA4/session_cookie`) + resposta progressiva (`429` com `Retry-After`) em vez de banimento duro por IP.

## Edge Cases e Armadilhas Críticas
- **CGNAT e Wi-Fi corporativo/universitário:** Centenas de humanos legítimos compartilham 1 único IP; nunca banir IP permanentemente sem sinal comportamental adicional.
- **Proxies residenciais + Headless browsers (Playwright Stealth):** Rate limit por IP não basta; combinar sinais de comportamento (velocidade de leitura, ausência de carregamento de assets, padrão de navegação) + desafio gerenciado na borda.
- **Honeypot acessado por leitor de tela ou crawler bom:** Sempre marcar o link honeypot com `aria-hidden="true"`, `tabindex="-1"`, `rel="nofollow"` e listar o caminho em `Disallow` no `robots.txt` para que apenas bots maliciosos caiam nele.
- **Endpoints móveis / APIs de parceiros:** Garantir que apps nativos e integrações B2B usem API keys/mTLS dedicados para não serem bloqueados por regras de browser JS.
- **Exfiltração via Sitemap XML:** Se o `sitemap.xml` lista todas as URLs sensíveis, scrapers leem o sitemap diretamente; incluir no sitemap apenas páginas destinadas a SEO público.

## Métricas de Sucesso
- Redução >= `90%` no tráfego automatizado não autorizado em rotas de catálogo/busca
- Taxa de falso positivo em usuários humanos legítimos < `0.1%` e 0 impacto negativo em indexação SEO

## Referências
- [OWASP Automated Threats to Web Applications (OAT)](https://owasp.org/www-project-automated-threats-to-web-applications/)
- [Cloudflare — Bot Management & JA4 Fingerprinting](https://developers.cloudflare.com/bots/)
