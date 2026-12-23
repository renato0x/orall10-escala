# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Python local (FastAPI + openpyxl) com interface web HTML/CSS/JS pura abrindo em janela maximizada no Edge/Chrome.

## Users

- **Usuária primária:** Pessoa responsável por montar a escala mensal de trabalho das auxiliares em clínica odontológica, operando em notebook Windows.
- **Usuária secundária (saída):** Funcionária que imprime diariamente os pares de dias ("Hoje e Amanhã") em folha A4 paisagem acessando a planilha `.xlsx` compartilhada em servidor de rede.

## Product Purpose

Substituir a edição direta, lenta e frágil de uma planilha `.xlsx` grande no servidor de arquivos por uma ferramenta dedicada, intuitiva e rápida para montar a escala do mês inteiro de uma vez, preservando as abas históricas do `.xlsx` e publicando abas mensais formatadas prontas para impressão A4.

## Positioning

Diferente de planilhas genéricas onde cada mês exige copiar formatação manualmente e arriscar corromper o histórico pela rede, o **Escala de Auxiliares** separa o rascunho diário local (instantâneo, com autocomplete por papel, repetição semanal e alertas de conflito não-bloqueantes) da publicação atômica e com backup em abas mensais do `.xlsx` do servidor.

## Operating Context

- Clínica odontológica com fluxo de impressão diário (2 dias lado a lado em A4 paisagem).
- Um notebook monta a escala do mês inteiro de uma vez; máquinas simples na rede imprimem as folhas.
- Servidor de arquivos compartilhado (Samba) guardando o arquivo `.xlsx` histórico.
- Nenhum dado de paciente ou dado pessoal pré-carregado entra no código-fonte público; nomes da equipe são cadastrados localmente em `data/config.json`.

## Capabilities and Constraints

- Grade fixa alinhada à folha física: 13 linhas de setor (`ORTO FUNDO` x4, separador branco, `ORTO FRENTE` x2, `ORTO MEIO` x2, separador branco, `CG FUNDO` x2, `CG MEIO` x1, `CG FRENTE` x1, `ESTERILIZAÇÃO` x1 com padrão editável `08:00 AS 13:12` / `ESTERILIZAÇÃO`) e colunas `MANHÃ`, `AUXILIAR`, `TARDE`, `AUXILIAR`.
- Nomes sempre normalizados em MAIÚSCULAS, separados por papel (*Profissionais* e *Auxiliares*) com criação instantânea pela grade ou pela janela **Equipe**.
- Alertas visuais sem bloquear salvamento para mesma pessoa em setores diferentes no mesmo turno ou mesmo profissional em duas posições no mesmo turno; mesma auxiliar em duas posições do mesmo setor no mesmo turno é válida.
- Geração mensal padrão Segunda a Sábado (configurável), alternância de feriados/folgas, cópia de dia e repetição de semana completa no mês.
- Auto-save local imediato em JSON + publicação explícita (*Salvar no Servidor (.xlsx)*) com backup automático, detecção de bloqueio do Excel (`~$...`) e preservação integral das abas antigas.
- Impressão A4 deitada (2 dias lado a lado) direto da interface.

## Brand Commitments

- Identidade discreta inspirada no emblema da Orall10 e título claro **Escala de Auxiliares** no topo.
- Autoria discreta: Desenvolvido por Renato (Suporte TI).

## Product Principles

1. Nunca perder trabalho: cada edição salva na hora localmente, mesmo sem rede.
2. Zero atrito de formatação: foco apenas em escolher nomes, repetir semanas ou marcar folgas.
3. Segurança sobre o histórico: abas antigas intocadas, configurações de TI travadas contra edição acidental e backup automático antes de tocar no `.xlsx` do servidor.
4. Clareza imediata no uso real: legível e rápido mesmo em hardware modesto.
