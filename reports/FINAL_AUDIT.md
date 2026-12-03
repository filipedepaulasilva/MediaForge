# Auditoria Final — MediaForge `v1.0.0-rc.2`

- **Data**: 2026-12-02
- **Versão auditada**: `1.0.0-rc.2` (branch `refactor/dual-interface-audit`)
- **Baseline anterior preservado**: `1.0.0-rc.1` (branch `main` @ `cd420cf` + artefatos em `dist/release/`)
- **Veredito Técnico**: **APROVADO COMO RELEASE CANDIDATE `1.0.0-rc.2` PARA HOMOLOGAÇÃO HUMANA FINAL** *(promoção a `1.0.0` estável e merge em `main` bloqueados até validação manual explícita do mantenedor)*.

---

## 1. Síntese Executiva dos Marcos M10, M11 e M12

1. **M10 — Auditoria Independente e Correção de Causas Raiz**:
   - Identificado e corrigido crash real de `libkvazaar` (`0xC0000005`) em builds LGPL de FFmpeg via probe real de encoders CPU no `HardwareDetector` + fallback automático GPU→CPU no `VideoEngine`.
   - Corrigidos qualidade CQP AMD AMF, `-pix_fmt yuv420p`, junção de áudios com taxas distintas (`aformat`), prioridade H.264/MP4 compatível + staging atômico no `YtDlpEngine`, endurecimento SSRF IPv4-mapped IPv6 em `url_policy.py` e CLI guard em `archive_engine.py`.
   - Auditadas todas as **799 regras** da matriz (`688` validadas, `77` parciais, `34` opcionais) e completados os avisos de licenças (`BSD-2-CLAUSE-OPENH264.txt`, `PSF-2.0-NOTICE.txt`).
2. **M11 — Interface Dupla sobre Infraestrutura Única**:
   - Implementado **Modo Simples** (padrão na primeira abertura) com tela inicial calma (*"O que você quer fazer?"*), Conversor e Downloader em 3 passos, **Mais Ferramentas** (27 ações prontas) e banners claros de conclusão/erro com abertura segura (`open_file_safely`).
   - Reorganizado o **Modo Avançado** com controles técnicos completos (codecs validados dinamicamente, FPS, sample rate, canais, sufixo, stream específico `format_id`) e nova central de **Diagnóstico Avançado** com exportação sanitizada.
   - Implementada alternância instantânea `[ Modo Simples | Modo Avançado ]` (`Ctrl+M`) medida em **`12,16 ms`** (`+0,8 MB` após 20 ciclos), preservando tarefas ativas, arquivos selecionados e link analisado.
   - Inspeção visual real das capturas identificou e corrigiu 7 defeitos visuais (glifos Segoe UI, fundos de `QScrollArea`, scroll no Conversor Avançado, contraste de botões ativos, largura da coluna de ações, formatação do diagnóstico e neutralização de caminhos).
3. **M12 — Regressão, Empacotamento e Kit de Homologação**:
   - **152/152 testes aprovados** (`149` suíte principal + `3` E2E reais nos binários empacotados), **86,24%** de cobertura global, **93,87%** em `security/`.
   - `ruff`: **0** | `mypy`: **0** (101 arquivos) | `bandit`: **0** (16.770 linhas) | `pip-audit`: **0 CVEs** | Processos órfãos: **0**.
   - Artefatos `v1.0.0-rc.2` gerados e verificados com conversões reais dentro do executável e do ZIP portátil, preservando todos os artefatos `v1.0.0-rc.1`.
   - Kit de Homologação criado em `homologacao/` (16 arquivos sintéticos, guia de 20 testes, checklist e script launcher).

---

## 2. Evidências e Inventário de Relatórios
- [M10_RELEASE_READINESS.md](M10_RELEASE_READINESS.md) — Auditoria técnica completa M10.
- [M11_DUAL_INTERFACE_REPORT.md](M11_DUAL_INTERFACE_REPORT.md) — Redesign, arquitetura da Interface Dupla e ajustes visuais.
- [M12_FINAL_VALIDATION.md](M12_FINAL_VALIDATION.md) — Validação final, hashes SHA-256 reais e E2E empacotado.
- [TEST_REPORT.md](TEST_REPORT.md) — 152 testes, 86,24% cobertura de código vs cobertura funcional.
- [SECURITY_REPORT.md](SECURITY_REPORT.md) — Bandit 0, pip-audit 0, 93,87% cobertura de segurança e controles.
- [LICENSE_REPORT.md](LICENSE_REPORT.md) — 45 runtime + 50 dev, 0 GPL/AGPL, conformidade `--onedir` LGPLv3/LGPLv2.1.
- [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) — Benchmarks comparativos reais `rc.1` vs `rc.2`.
- [sbom-cyclonedx.json](sbom-cyclonedx.json) — SBOM CycloneDX 1.5 atualizado para `1.0.0-rc.2`.

---

## 3. Limitações Explícitas e Pendências Antes de `1.0.0` Estável
1. **Validação manual pelo mantenedor**: executar `homologacao/GUIA_DE_TESTES.md` (especialmente instalação interativa de `MediaForge-v1.0.0-rc.2-windows-x64-setup.exe` em Windows 10/11 limpo e download ao vivo de mídia pública autorizada no YouTube).
2. **Assinatura digital Authenticode**: não há certificado comercial configurado; binários são distribuídos com `SHA256SUMS.txt` e aviso transparente sobre SmartScreen.
3. **GitHub Actions remoto**: repositório privado sem `gh` CLI autenticado localmente — confirmar a execução dos workflows na aba Actions do GitHub após o push da branch `refactor/dual-interface-audit`.
4. **Merge e Release**: a branch `refactor/dual-interface-audit` **não foi mesclada em `main`** e nenhuma Release foi publicada, aguardando aprovação final do mantenedor.
