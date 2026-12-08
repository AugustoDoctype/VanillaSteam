import json
import sqlite3

from contextlib import closing
from time import time


LIMITE_HISTORICO = 6


class RepositorioEdicoes:
    def __init__(self, caminho, retencao_dias):
        self.caminho = caminho
        self.retencao_segundos = retencao_dias * 86400

    def inicializar(self):
        with closing(self._conectar()) as banco, banco:
            self._limpar(banco, int(time()))

    def _conectar(self):
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        banco = sqlite3.connect(self.caminho)
        try:
            banco.execute("PRAGMA foreign_keys = ON")
            banco.execute("""
                CREATE TABLE IF NOT EXISTS edicoes (
                    id TEXT PRIMARY KEY,
                    criada_em INTEGER NOT NULL,
                    categorias TEXT NOT NULL
                )
            """)
            banco.execute("""
                CREATE TABLE IF NOT EXISTS destaques (
                    edicao_id TEXT PRIMARY KEY REFERENCES edicoes(id) ON DELETE CASCADE,
                    app_id TEXT NOT NULL
                )
            """)
        except sqlite3.Error:
            banco.close()
            raise
        return banco

    def _limpar(self, banco, agora):
        banco.execute(
            "DELETE FROM edicoes WHERE criada_em <= ?",
            (agora - self.retencao_segundos,),
        )

    def salvar(self, edicao_id, categorias):
        agora = int(time())
        with closing(self._conectar()) as banco, banco:
            self._limpar(banco, agora)
            banco.execute(
                "INSERT INTO edicoes (id, criada_em, categorias) VALUES (?, ?, ?)",
                (edicao_id, agora, json.dumps(categorias, ensure_ascii=False)),
            )

    def registrar_destaque(self, edicao_id, app_id):
        with closing(self._conectar()) as banco, banco:
            banco.execute(
                "INSERT INTO destaques (edicao_id, app_id) VALUES (?, ?)",
                (edicao_id, str(app_id)),
            )

    def destaques_recentes(self):
        with closing(self._conectar()) as banco:
            linhas = banco.execute("""
                SELECT d.app_id
                FROM destaques AS d JOIN edicoes AS e ON e.id = d.edicao_id
                WHERE e.criada_em > ?
                ORDER BY e.criada_em DESC, d.rowid DESC
                LIMIT ?
            """, (int(time()) - self.retencao_segundos, LIMITE_HISTORICO)).fetchall()
        return [app_id for (app_id,) in linhas]

    def obter_edicao(self, edicao_id):
        with closing(self._conectar()) as banco:
            linha = banco.execute(
                "SELECT categorias FROM edicoes WHERE id = ? AND criada_em > ?",
                (edicao_id, int(time()) - self.retencao_segundos),
            ).fetchone()
        return json.loads(linha[0]) if linha else None

    def obter_categoria(self, edicao_id, categoria):
        edicao = self.obter_edicao(edicao_id)
        return edicao.get(categoria) if edicao else None
