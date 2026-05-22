# core/profiles.py
# Gerenciamento de perfis de configuração do PixEasy
# Perfis são armazenados em data/profiles.json

import json
from pathlib import Path


# Caminho do arquivo de perfis
CAMINHO_PERFIS = Path(__file__).parent.parent / "data" / "profiles.json"

# Perfis padrão embutidos (usados se o arquivo não existir)
PERFIS_PADRAO = [
    {
        "nome": "Instagram Stories",
        "modo_redimensionamento": "fixo",
        "largura": 1080,
        "altura": 1920,
        "porcentagem": 100,
        "formato_saida": "JPG",
        "qualidade": 90,
        "modo_renomeacao": "original",
        "prefixo": "stories_"
    },
    {
        "nome": "Instagram Feed",
        "modo_redimensionamento": "fixo",
        "largura": 1080,
        "altura": 1080,
        "porcentagem": 100,
        "formato_saida": "JPG",
        "qualidade": 90,
        "modo_renomeacao": "original",
        "prefixo": "feed_"
    },
    {
        "nome": "E-commerce",
        "modo_redimensionamento": "fixo",
        "largura": 800,
        "altura": 800,
        "porcentagem": 100,
        "formato_saida": "JPG",
        "qualidade": 85,
        "modo_renomeacao": "prefixo",
        "prefixo": "produto_"
    },
    {
        "nome": "Wallpaper HD",
        "modo_redimensionamento": "fixo",
        "largura": 1920,
        "altura": 1080,
        "porcentagem": 100,
        "formato_saida": "PNG",
        "qualidade": 100,
        "modo_renomeacao": "original",
        "prefixo": "wallpaper_"
    },
    {
        "nome": "Web Otimizado",
        "modo_redimensionamento": "largura",
        "largura": 1200,
        "altura": 800,
        "porcentagem": 100,
        "formato_saida": "WEBP",
        "qualidade": 80,
        "modo_renomeacao": "original",
        "prefixo": "web_"
    }
]


class GerenciadorPerfis:
    """
    Gerencia os perfis de configuração salvos pelo usuário.
    Os perfis são persistidos em data/profiles.json.
    """

    def __init__(self):
        self._garantir_arquivo()

    def _garantir_arquivo(self):
        """Cria o arquivo de perfis com os padrões se não existir."""
        CAMINHO_PERFIS.parent.mkdir(parents=True, exist_ok=True)
        if not CAMINHO_PERFIS.exists():
            self.salvar_todos(PERFIS_PADRAO)

    def carregar_todos(self) -> list[dict]:
        """Carrega todos os perfis do arquivo JSON."""
        try:
            with open(CAMINHO_PERFIS, "r", encoding="utf-8") as f:
                dados = json.load(f)
                return dados if isinstance(dados, list) else []
        except Exception:
            return list(PERFIS_PADRAO)

    def salvar_todos(self, perfis: list[dict]):
        """Sobrescreve o arquivo com a lista completa de perfis."""
        CAMINHO_PERFIS.parent.mkdir(parents=True, exist_ok=True)
        with open(CAMINHO_PERFIS, "w", encoding="utf-8") as f:
            json.dump(perfis, f, ensure_ascii=False, indent=2)

    def obter_nomes(self) -> list[str]:
        """Retorna lista com os nomes de todos os perfis."""
        return [p["nome"] for p in self.carregar_todos()]

    def obter_por_nome(self, nome: str) -> dict | None:
        """Retorna um perfil pelo nome, ou None se não encontrado."""
        for perfil in self.carregar_todos():
            if perfil["nome"] == nome:
                return perfil
        return None

    def salvar_perfil(self, perfil: dict) -> bool:
        """
        Salva (cria ou atualiza) um perfil.
        Se já existe um perfil com o mesmo nome, substitui.
        Retorna True se salvo com sucesso.
        """
        try:
            perfis = self.carregar_todos()
            # Verificar se já existe e substituir
            for i, p in enumerate(perfis):
                if p["nome"] == perfil["nome"]:
                    perfis[i] = perfil
                    self.salvar_todos(perfis)
                    return True
            # Novo perfil
            perfis.append(perfil)
            self.salvar_todos(perfis)
            return True
        except Exception:
            return False

    def excluir_perfil(self, nome: str) -> bool:
        """
        Remove um perfil pelo nome.
        Retorna True se removido, False se não encontrado.
        """
        try:
            perfis = self.carregar_todos()
            novos = [p for p in perfis if p["nome"] != nome]
            if len(novos) == len(perfis):
                return False  # Não encontrado
            self.salvar_todos(novos)
            return True
        except Exception:
            return False

    def restaurar_padroes(self):
        """Restaura os perfis padrão (adiciona se não existirem)."""
        perfis = self.carregar_todos()
        nomes_existentes = {p["nome"] for p in perfis}
        for padrao in PERFIS_PADRAO:
            if padrao["nome"] not in nomes_existentes:
                perfis.append(padrao)
        self.salvar_todos(perfis)
