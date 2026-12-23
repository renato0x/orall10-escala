# Escala de Auxiliares (Orall10)

Ferramenta interna para montar a escala mensal de auxiliares da clínica Orall10 sem editar diretamente a planilha histórica no servidor Samba.

## Acesso rápido no Windows

1. Na primeira instalação, execute `Criar Atalho na Area de Trabalho.bat` (cria o atalho **Escala de Auxiliares** com o ícone da clínica na Área de Trabalho e abre o app sem janela preta de terminal).
2. No uso diário pela auxiliar, basta clicar duas vezes no atalho **Escala de Auxiliares**.
3. Para configurar o servidor pela primeira vez, clique em **Config. TI → Desbloquear ajustes de TI**, informe o caminho único da planilha `.xlsx` no Samba (ex.: `\\servidor\escala\Escala.xlsx` ou `Z:\Escala.xlsx`) e clique em **Testar caminho**.
4. Preencha uma semana normal e use **Repetir semana no mês** para replicá-la para o restante do mês em um clique; alterações locais salvam automaticamente.
5. Para atualizar o servidor para impressão, clique em **Salvar no Servidor (.xlsx)**. A ferramenta faz um backup automático antes de criar ou atualizar a aba do mês (`MM-AAAA`).

## Testes automatizados

```powershell
.venv\Scripts\python.exe -m pytest -v
```
