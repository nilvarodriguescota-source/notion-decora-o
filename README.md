# notion-decoração

Painel **The Classroom** para o Notion, separado em seções (um bloco de Embed para cada).

| Seção | Link |
|---|---|
| Cabeçalho | `/cabecalho/` |
| Navigation | `/navegacao/` |
| Pomodoro | `/pomodoro/` |
| Lofi Study Room | `/lofi/` |
| Missão de Hoje | `/missao/` |
| Próximos 7 Dias | `/proximos/` |
| Rotina de Hoje | `/rotina/` |
| Contador de Questões | `/contador/` |
| Calendário | `/calendario/` |

A raiz (`/`) mostra o painel inteiro. Cada seção se ajusta ao tamanho do bloco, sem rolagem.

## Atualização automática

A cada 10 minutos, o GitHub (`.github/workflows/atualizar-painel.yml`) lê os bancos do Notion
(Missões, Agenda, Matérias, Questões e Meu dia) com `fonte/sync_notion.py`, remonta o painel com
`fonte/build.py` e publica, só quando algo mudou.

Precisa de um segredo do repositório chamado `NOTION_TOKEN` com a chave de uma integração
interna do Notion que tenha acesso a esses bancos. Sem ele, o painel continua com os últimos dados.
