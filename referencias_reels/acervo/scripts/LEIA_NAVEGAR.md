# navegar.py: a página local do acervo
1. Abrir: `C:\Users\gabri\AppData\Local\Python\bin\python.exe -X utf8 E:\PerfilGabriel\referencias_reels\acervo\scripts\navegar.py` (porta 8765; outra com `--porta N`).
2. No navegador: http://127.0.0.1:8765/ . Parar com Ctrl+C na janela do comando.
3. Escuta só em 127.0.0.1, banco só para leitura, sem recurso de fora. Busca com texto grava em `registro\consultas.jsonl`.
4. Na ficha do Reel, o botão "usei" chama o mesmo `achar.usei` (marca na última consulta que devolveu o Reel).
5. Facetas fechadas novas aparecem sozinhas nas caixas (lidas da tabela `faceta`).
