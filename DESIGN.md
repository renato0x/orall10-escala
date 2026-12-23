---
name: Escala de Auxiliares — Orall10
description: Mesa de escala clínica inspirada diretamente na folha impressa da Orall10, com foco em velocidade no teclado e segurança de histórico.
colors:
  clinical-teal: "#0b6e68"
  clinical-teal-hover: "#085752"
  clinical-teal-soft: "#e3f2f0"
  clinical-paper: "#f2f4f7"
  surface-white: "#ffffff"
  rail-graphite: "#1f2933"
  sheet-charcoal: "#43474b"
  sheet-header-silver: "#d9dee4"
  ink-primary: "#141a21"
  ink-secondary: "#3f4b57"
  ink-muted: "#4f5d6b"
  warn-amber: "#8c5200"
  warn-amber-bg: "#fff4db"
  success-green: "#146c43"
  success-green-bg: "#e7f5ee"
typography:
  title:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "1.4rem"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  heading:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "1.2rem"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.42
  label:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 600
    lineHeight: 1.3
rounded:
  sm: "6px"
  md: "8px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "14px"
  lg: "22px"
components:
  button-primary:
    backgroundColor: "{colors.clinical-teal}"
    textColor: "{colors.surface-white}"
    rounded: "{rounded.sm}"
    padding: "0 13px"
    height: "34px"
  button-primary-hover:
    backgroundColor: "{colors.clinical-teal-hover}"
  button-secondary:
    backgroundColor: "{colors.surface-white}"
    textColor: "{colors.ink-primary}"
    rounded: "{rounded.sm}"
    padding: "0 13px"
    height: "34px"
---

# Design System: Escala de Auxiliares — Orall10

## Overview

**Creative North Star: "A Mesa da Escala Impressa"**

A interface parte da folha física de duas colunas usada diariamente na clínica Orall10, transformando o formulário em papel em uma mesa de trabalho digital rápida, previsível e livre de distrações. A experiência foi pensada para telas modestas de consultório (PCs de 2ª geração, boa legibilidade sem efeitos pesados), mantendo a grade de edição com o mesmo ritmo visual do papel impresso.

Recusam-se decorações genéricas de painel SaaS (cards de métricas de topo, textos com gradiente, vidro fosco decorativo, barras laterais coloridas e emojis no lugar de ícones). Todo destaque cromático trabalha a serviço da tarefa: localizar o dia no mês, preencher nomes pelo teclado e publicar com segurança no servidor.

**Key Characteristics:**
- **Fidelidade à folha física:** Cabeçalhos e coluna de setor em carvão (`#43474b`), datas em prata suave (`#d9dee4`), separadores em branco e linha `ESTERILIZAÇÃO` em fundo claro com texto escuro.
- **Cor de ação única:** Verde-clínico profundo (`#0b6e68`) reservado exclusivamente ao botão principal, seleção ativa e anel de foco.
- **Tipografia única offline:** `Public Sans` auto-hospedada com numerais tabulares para datas, contagens e horários.

## Colors

Paleta clínica contida de alto contraste em fundo claro, com trilho lateral escuro para separar a navegação mensal da folha de edição.

### Primary
- **Clinical Teal** (`#0b6e68`): Botão principal *Salvar no Servidor (.xlsx)*, item do dia selecionado e anel de foco (`#0e8a83`).
- **Clinical Teal Soft** (`#e3f2f0`): Fundo de realce no item destacado do autocomplete e seleção de texto.

### Neutral
- **Clinical Paper** (`#f2f4f7`): Fundo base da área de trabalho.
- **Surface White** (`#ffffff`): Cartões da grade de escala, barra superior e modais.
- **Rail Graphite** (`#1f2933`): Barra lateral de navegação dos dias do mês.
- **Sheet Charcoal** (`#43474b`): Cabeçalhos de turno (`MANHÃ`, `AUXILIAR`, `TARDE`, `AUXILIAR`) e coluna fixa de setores, espelhando a folha impressa.

### Semantic
- **Warn Amber** (`#8c5200` sobre `#fff4db`, borda `#e5aa2b`): Conflitos não-bloqueantes de turno/setor e status de alterações pendentes.
- **Success Green** (`#146c43` sobre `#e7f5ee`): Confirmação de sincronização com a planilha do servidor.

**The Action-Only Accent Rule.** Nenhuma superfície decorativa usa verde-clínico saturado; quando aparece na tela, indica ação primária ou seleção ativa.

## Typography

**Body / UI / Table Font:** `Public Sans` em toda a interface e também na visualização/impressão A4. Numerais tabulares (`tabular-nums`) garantem alinhamento perfeito de dias do mês e horários.

### Hierarchy
- **Title** (700, `1.4rem`, `-0.015em`): Título principal da barra superior.
- **Heading** (700, `1.2rem`): Cabeçalho do dia ativo acima da grade.
- **Body** (400/600, `0.9375rem`): Controles gerais, diálogos e células editáveis em maiúsculas.
- **Label** (600, `0.8125rem`): Rótulos de campos, dicas e cabeçalhos compactos.

## Layout

- **Desktop (> 820px):** Barra superior fixa + grade em duas colunas (`268px` para o trilho do mês + área flexível para o editor diário ou par lado a lado em `1fr 1fr`).
- **Compacto (<= 820px):** O trilho do mês converte-se em faixa horizontal rolável acima do editor, e a tabela preserva largura mínima de `600px` com rolagem horizontal para nunca truncar nomes.
- **Impressão (`@media print`):** Oculta toda a interface operacional e imprime exclusivamente `#print-area` em folha A4 paisagem (2 dias lado a lado).

## Elevation & Depth

Superfície predominantemente plana sustentada por bordas finas (`#d5dce4` e `#b6c2cf`) e contraste tonal entre trilho escuro, papel frio e folhas brancas. Sombras suaves aparecem apenas em botões secundários (`0 1px 2px rgba(20, 26, 33, 0.06)`) e no menu flutuante de autocomplete (`0 8px 24px rgba(15, 23, 32, 0.16)`).

## Shapes

Cantos discretos de `6px` em botões, inputs e itens do trilho; `8px` em containers de folha, painéis e diálogos; cantos retos (`0px`) dentro da grade tabular para preservar a fidelidade à folha impressa da clínica.

## Components

- **Botões (`btn-primary`, `btn-secondary`, `btn-outline`, `btn-danger-ghost`):** Altura fixa de `34px` (`30px` na barra do dia), texto em negrito leve (`600`), foco visível com contorno de `2px`.
- **Célula de Escala (`slot-cell` / `slot-input`):** Input em maiúsculas centralizado, botão `×` discreto ao passar o mouse/focar, e borda/fundo âmbar quando participa de algum conflito.
- **Popover de Autocomplete (`autocomplete-popover`):** Posicionado com `position: fixed` acima ou abaixo da célula ativa, agrupando *Profissionais* e *Auxiliares* por coluna e permitindo inclusão imediata de nomes novos.

## Do's and Don'ts

### Do:
- **Do** manter todos os nomes da escala normalizados em MAIÚSCULAS e em largura legível.
- **Do** usar ícones SVG finos e consistentes (`stroke-width: 1.75–2`) sem caixas decorativas ao redor.
- **Do** exibir avisos de conflito em âmbar sem bloquear o salvamento local.

### Don't:
- **Don't** usar vidro fosco, gradientes em títulos ou cards de métricas no topo da ferramenta.
- **Don't** alterar a ordem fixa das 13 linhas de setor e dos 2 separadores sem refletir tanto no `@media print` quanto no `excel_sync.py`.
