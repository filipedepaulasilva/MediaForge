## Descrição
<!-- Explique brevemente o que este Pull Request altera e por quê -->

## Tipo de mudança
- [ ] Correção de bug (`fix`)
- [ ] Novo recurso (`feat`)
- [ ] Refatoração (`refactor`)
- [ ] Documentação (`docs`)
- [ ] Testes (`test`)
- [ ] Build / CI (`build` / `ci`)

## Checklist obrigatório
- [ ] Arquivos originais do usuário permanecem intactos (staging temporário + resolução de colisões).
- [ ] Nenhum comando `subprocess` utiliza `shell=True`.
- [ ] Nenhuma telemetria, segredo, caminho absoluto local ou mídia protegida por direitos autorais foi incluída.
- [ ] Licenciamento de novas dependências verificado e compatível (sem GPL/AGPL no bundle Python).
- [ ] `ruff check`, `mypy`, `bandit` e `pytest` executados com sucesso.
- [ ] `docs/FORMAT_COMPATIBILITY.md` sincronizado se regras de formato foram alteradas.
