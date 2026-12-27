-- OS O4 PECAS: pecas por Reel (gancho, fecho, chamada por posicao; tese, exemplo, em_uma_frase da passada).
CREATE TABLE IF NOT EXISTS peca_reel (
  codigo TEXT, ordem INTEGER, tipo TEXT, texto TEXT, inicio REAL, fim REAL,
  fonte TEXT, tempo TEXT, versao TEXT, procedencia TEXT
);
CREATE INDEX IF NOT EXISTS peca_reel_c ON peca_reel (codigo);
CREATE INDEX IF NOT EXISTS peca_reel_t ON peca_reel (tipo);
