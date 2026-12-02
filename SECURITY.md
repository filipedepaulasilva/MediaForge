# Política de Segurança — MediaForge

## Escopo de Segurança
O **MediaForge** trata a proteção dos arquivos locais e da privacidade dos usuários como prioridade máxima:
- Nunca modifica ou apaga arquivos originais automaticamente.
- Nunca executa comandos de shell derivados de entradas do usuário (`shell=False` estrito com listas estruturadas).
- Aplica proteções contra Zip Slip, Path Traversal, symlinks/hardlinks maliciosos, archive bombs, executáveis disfarçados e CSV Formula Injection.
- Nunca executa macros de documentos Office/planilhas.
- Nunca desabilita verificação TLS, nunca coleta cookies/sessões de navegadores e nunca habilita componentes remotos arbitrários no `yt-dlp`.
- Redige automaticamente senhas, tokens e credenciais antes de gravar logs locais.

## Como Reportar uma Vulnerabilidade
**Não abra uma issue pública para vulnerabilidades de segurança.**

1. Utilize o recurso **GitHub Security Advisories** ("Report a vulnerability") na aba *Security* do repositório assim que publicado.
2. Inclua:
   - Descrição clara do impacto e dos passos para reproduzir.
   - Versão afetada do MediaForge e sistema operacional.
   - Evidência controlada (sem dados pessoais ou arquivos confidenciais).
3. Responderemos assim que possível para confirmar o recebimento, investigar a causa raiz e coordenar a correção antes da divulgação pública.
