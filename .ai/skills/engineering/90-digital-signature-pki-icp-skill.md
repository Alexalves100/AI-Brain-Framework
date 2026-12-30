# Digital Signature, PKI & ICP-Brasil Agent Skill

**Versão:** 2.0.0 | **Status:** Oficial | **Categoria:** Engineering

## Capacidade
Arquitetar fluxos confiáveis e juridicamente válidos de **assinatura digital com certificados X.509 (A1/A3, ICP-Brasil, eIDAS)** utilizando padrões **PAdES** (PDF), **CAdES** (binários) e **XAdES** (XML/NF-e), garantindo separação estrita entre o agente de IA (triagem/conferência) e o motor criptográfico determinístico (HSM/KMS), com **Carimbo de Tempo (TSA — RFC 3161)**, validação de revogação (**OCSP/LCR**), **Human-in-the-Loop (HITL)** e trilha de auditoria imutável.

## Inputs
- Documento original (PDF, XML, JSON ou binário) + hash `SHA-256`
- Metadados do signatário, nível de assinatura exigido (PAdES-B-B, B-T, B-LT, B-LTA) e referência do certificado no HSM/KMS (nunca o `.pfx`/senha em texto claro no prompt)

## Outputs
- Documento assinado com integridade verificável (PAdES/CAdES/XAdES) + carimbo de tempo RFC 3161
- Recibo de auditoria imutável (hash pré/pós-assinatura, serial do certificado, emissor AC, status OCSP, timestamp UTC, aprovador HITL)

## Arquitetura de Confiança (Separação IA × Criptografia)

| Etapa | Responsável | Regra de Segurança |
| :--- | :--- | :--- |
| **1. Leitura e Conferência** | Agente de IA (read-only) | Extrai partes, valores, cláusulas críticas e compara com o pedido original |
| **2. Resumo + Hash** | Código Determinístico | Calcula `SHA-256` do arquivo exato e exibe resumo + hash ao aprovador humano |
| **3. Aprovação (HITL)** | Usuário / Signatário | Confirmação explícita com MFA/WebAuthn ou PIN do token A3 |
| **4. Assinatura Criptográfica** | Serviço Isolado + HSM/KMS (`pyHanko` / `signxml`) | Chave privada nunca sai do HSM/KMS; assina exatamente o hash aprovado |
| **5. Selagem Long-Term (LTA)** | TSA (RFC 3161) + OCSP/LCR | Embute prova de validade no momento da assinatura (PAdES-B-LT/LTA) |

## Invariantes
- **Zero Chave Privada no LLM:** Arquivos `.pfx`/`.p12`, senhas de certificado ou chaves privadas **jamais** podem entrar no contexto, prompt, logs ou memória de um agente.
- **HITL Obrigatório:** Nenhum agente pode disparar assinatura jurídica vinculante sem aprovação explícita autenticada (ou mandato automatizado formal com limites rígidos em política assinada).
- **Integridade Ponta a Ponta:** O hash `SHA-256` calculado antes da aprovação humana deve ser idêntico ao hash assinado pelo motor criptográfico (*TOCTOU protection*).
- **Validação de Cadeia & Revogação:** Verificar cadeia completa até a AC-Raiz (ex.: ICP-Brasil) e status OCSP/LCR antes de aceitar ou emitir assinatura.

## Interfaces
- `64-cryptography-key-management-skill.md` & `67-llm-agent-security-skill.md` & `68-compliance-soc2-iso27001-pci-skill.md`

## Quando Usar
- Em contratos, procurações, prontuários médicos, documentos fiscais (NF-e/NFS-e), laudos técnicos e aprovações corporativas com valor legal

## Quando NÃO Usar
- Em aprovações internas informais sem exigência legal ou de não-repúdio (use audit log assinado por HMAC)

## Anti-Patterns
- ❌ Passar arquivo `.pfx` e senha para um agente ou variável de ambiente exposta em logs
- ❌ Assinar PDF sem carimbo de tempo (TSA) e sem PAdES-B-LT — após o certificado expirar, a assinatura perde comprovação temporal
- ❌ Modificar o PDF (adicionar marca d'água ou rodapé) **depois** de assinado (invalida a assinatura criptográfica)

## Checklist Completo de Implementação e Auditoria
- [ ] Chave privada A1/A3 armazenada exclusivamente em HSM, Cloud KMS ou cofres dedicados (nunca no repositório ou prompt).
- [ ] Cálculo de `SHA-256` do documento antes da aprovação humana e revalidação do mesmo hash no momento da assinatura.
- [ ] Aprovação HITL registrada com `actor_id`, MFA/sessão autenticada, IP/User-Agent e timestamp UTC.
- [ ] Padrão **PAdES-B-LT** ou **PAdES-B-LTA** configurado para documentos com retenção > 1 ano.
- [ ] Carimbo de tempo **RFC 3161 (TSA)** confiável embutido na assinatura.
- [ ] Verificação de revogação via **OCSP** com fallback para **LCR (CRL)** e validação da cadeia até a AC-Raiz.
- [ ] Trilha de auditoria *append-only* armazenando hash pré-assinatura, hash pós-assinatura e serial do certificado.
- [ ] Teste automatizado validando que qualquer alteração de 1 byte no PDF assinado invalida a verificação.
- [ ] Monitoramento de expiração de certificados com alertas 60, 30 e 7 dias antes do vencimento.
- [ ] Política de bloqueio automático caso o certificado esteja revogado, expirado ou fora do uso permitido (`KeyUsage: nonRepudiation`).

## Antes vs Depois (Inseguro vs Sênior)

### ❌ Antes (Inseguro — chave exposta e sem proteção TOCTOU)
```python
# Ruim: agente recebe caminho do .pfx e senha, assina direto sem HITL nem hash check
def agent_sign_tool(pdf_path: str, pfx_path: str, pfx_password: str):
    return sign_pdf_simple(pdf_path, pfx_path, pfx_password)
```

### ✅ Depois (Sênior — separação estrita, hash binding e KMS/HSM)
```python
import hashlib
from dataclasses import dataclass

@dataclass(frozen=True)
class ApprovalTicket:
    document_sha256: str
    approver_id: str
    mfa_verified: bool

def sign_document_secure(pdf_bytes: bytes, approval: ApprovalTicket, kms_signer) -> bytes:
    if not approval.mfa_verified:
        raise PermissionError("MFA-verified human approval is required before signing")
    actual_hash = hashlib.sha256(pdf_bytes).hexdigest()
    if actual_hash != approval.document_sha256:
        raise ValueError("TOCTOU detected: document changed after human approval")
    # Assinatura delegada ao KMS/HSM com PAdES-B-LT + TSA RFC 3161
    return kms_signer.sign_pades_lt(pdf_bytes, reason=f"Approved by {approval.approver_id}")
```

## Casos Reais e Cenários de Produção
- **Caso 1 — Contrato alterado entre revisão e assinatura (TOCTOU):** Um fluxo assíncrono regerava o PDF com nova data após a aprovação do diretor, invalidando a correspondência com o documento revisado. **Solução:** vincular o `ApprovalTicket` ao `SHA-256` exato do PDF congelado; qualquer divergência aborta a assinatura.
- **Caso 2 — Assinatura válida hoje, inválida após 1 ano:** Contratos assinados apenas em PAdES-B-B (sem TSA/OCSP embutido) passaram a exibir "Assinatura desconhecida/expirada" no Adobe Reader após o vencimento do certificado A1. **Solução:** migração para **PAdES-B-LTA** com carimbo de tempo RFC 3161 e DSS (*Document Security Store*) embutido.

## Edge Cases e Armadilhas Críticas
- **Múltiplas assinaturas no mesmo PDF:** Usar *incremental updates* (`append_only=True`) para que a 2ª assinatura não invalide a 1ª.
- **Certificado A3 (hardware/token):** Exige ponte local segura (assinador desktop/WebPKI) pois a chave privada não é exportável.
- **Indisponibilidade temporária do servidor OCSP/TSA:** Configurar timeout curto, retry com jitter e TSA secundária de contingência.
- **PDFs com conteúdo dinâmico (JavaScript/XFA):** Rejeitar ou achatar (*flatten*) para **PDF/A** antes de assinar para impedir alteração visual pós-assinatura.
- **Fuso horário no carimbo:** Sempre usar UTC vindo da TSA confiável, nunca o relógio local do servidor de aplicação.

## Métricas de Sucesso
- 100% das assinaturas validadas sem avisos no Verificador de Conformidade ITI (ICP-Brasil) / Adobe Acrobat
- 0 exposições de chaves privadas em prompts, logs ou variáveis não protegidas

## Referências
- [ETSI EN 319 142 — PAdES Digital Signatures](https://www.etsi.org/)
- [ITI / ICP-Brasil — Padrões e Verificador de Conformidade](https://validar.iti.gov.br/)
- [RFC 3161 — Time-Stamp Protocol (TSP)](https://datatracker.ietf.org/doc/html/rfc3161)
