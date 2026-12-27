-- OS O2 ESQUEMA: blocos da ficha leve v2 (plano 2.6). As duas tabelas ja nascem em construir_banco.py com estas colunas;
-- aqui ficam declaradas de novo (IF NOT EXISTS, sem efeito se ja existem) para que a extensao 30 valha sozinha.
-- campos = JSON {campo: valor} de um bloco; vem das camadas <bloco>_<campo>.jsonl (versao v2).
CREATE TABLE IF NOT EXISTS profissional (codigo TEXT PRIMARY KEY, campos TEXT, meio TEXT, versao TEXT, data TEXT, procedencia TEXT);
CREATE TABLE IF NOT EXISTS obra_assunto (codigo TEXT PRIMARY KEY, campos TEXT, meio TEXT, versao TEXT, data TEXT, procedencia TEXT);
