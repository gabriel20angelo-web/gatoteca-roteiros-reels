-- OS 05: ficha livre da passada (um campo por chave de texto; listas em JSON) e a busca por palavra nela.
CREATE TABLE IF NOT EXISTS ficha_livre (
  codigo TEXT PRIMARY KEY,
  tese TEXT, em_uma_frase TEXT, crenca_contestada TEXT, virada TEXT, exemplo_central TEXT,
  forma_livre TEXT, gancho TEXT, pergunta_plantada TEXT, tela_x_fala TEXT, acrescenta TEXT,
  temas_livres TEXT, conceitos TEXT, abordagem_livre TEXT, autores TEXT, obras TEXT,
  legenda_rotulos TEXT, blocos TEXT, bloco_que_paga TEXT, publico TEXT,
  procedencia TEXT
);
CREATE VIRTUAL TABLE IF NOT EXISTS texto_ficha USING fts5 (
  codigo UNINDEXED, tese, em_uma_frase, crenca_contestada, virada, exemplo_central,
  temas_conceitos, autores_obras, gancho,
  tokenize="unicode61 remove_diacritics 2"
);
