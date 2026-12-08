# 🎮 Vanilla - Radar de Ofertas Premium

O Vanilla é um bot para Discord que monitora a Steam em busca de ofertas "Nível AAA". Ele filtra automaticamente jogos populares e bem avaliados, entregando um Top 10 organizado com conversão direta para Real.

## ✨ Funcionalidades
- **Top 10 Mensal/Semanal:** Ranking com pódio de medalhas.
- **Filtro de Qualidade:** Apenas jogos com +20.000 avaliações ou Metacritic 85+.
- **Conversão de Moeda:** Busca a cotação do Dólar em tempo real para o BRL.
- **Selo de Pechincha:** Alerta visual para descontos de 90% ou mais.

## 🚀 Como rodar o projeto
1. Clone o repositório: `git clone https://github.com/AugustoDoctype/VanillaSteam.git`
2. Crie seu ambiente virtual: `python -m venv venv`
3. Instale as dependências: `pip install -r requirements.txt`
4. Copie `.env.example` para `.env` e preencha o token do bot e o ID numérico do canal de ofertas.
5. Execute: `python bot.py`

## Vanilla Daily V2

O jornal publica às 10h e às 14h30, no horário de Brasília. O dono do bot
também pode publicar com `/forcarjornal`. Cada edição tem uma única mensagem
com o destaque e o resumo das categorias. Os botões abrem a seleção da
edição em um painel visível apenas para quem clicou.

As seleções ficam em `data/vanilla_daily.sqlite3`. Use `JORNAL_DB_PATH` para
configurar outro caminho gravável e `JORNAL_RETENCAO_DIAS` para ajustar a retenção
(padrão de 30 dias). Após a retenção, os botões mostram um aviso privado de
indisponibilidade. O banco é limpo na inicialização e ao gravar uma edição.

Na Discloud, a continuidade dos botões depende da preservação do mesmo
arquivo SQLite. Use um caminho persistente e gravável, se disponível no
ambiente. Se uma atualização substituir os arquivos da aplicação, preserve
uma cópia consistente do SQLite e restaure-a no caminho configurado antes de
reiniciar. Para copiar diretamente o arquivo, pare o bot antes da cópia.

## Deploy na Discloud

O projeto usa Python 3.12, `bot.py` como entrada e dependências fixadas em
`requirements.txt`. Confirme a cota de RAM no painel e acompanhe o consumo
durante o primeiro Daily. Use apenas uma instância do bot com este token.

1. Se já existe uma aplicação na Discloud, pare a instância anterior e
   baixe um backup privado. Confirme que ele contém o SQLite atual e guarde
   o `.env` separadamente. Preserve também eventuais arquivos SQLite
   auxiliares na cópia, se existirem. Para transferir a base, prefira uma
   cópia consistente gerada pela API de backup do SQLite.
2. Gere o ZIP a partir do commit aprovado. Mantenha `bot.py`,
   `discloud.config`, `requirements.txt` e os diretórios de código na raiz.
   Exclua `.git`, venv, logs, testes e o diretório local `data/`.
3. Em uma área temporária privada, adicione ao ZIP o `.env` de produção na
   raiz. Se precisar preservar edições e o deploy substituir a área de
   armazenamento, restabeleça uma cópia consistente da base de produção
   antes de iniciar a instância. Se o painel iniciar automaticamente no
   upload, prepare essa cópia no caminho configurado antes do upload.
   Confirme que a base de destino é a correta antes de restaurar.
4. Envie o ZIP pelo painel da Discloud. Confira os logs, o `/buscar` e os
   botões de uma edição ainda dentro da retenção. Elimine o pacote com
   credenciais depois do upload.

O disco local deste bot não oferece uma garantia de sobrevivência a
recriações da aplicação. Uma instalação com armazenamento vazio cria uma
base nova, e os botões de edições anteriores passam a indicar que a seleção
não está disponível. Faça backup antes de cada atualização e confirme com
o plano da hospedagem se há armazenamento persistente disponível.

Validação local com os serviços simulados e banco temporário:

```bash
python -m unittest discover -s tests -v
```
