# core/license.py
# Sistema de licenciamento do PixEasy
# Valida chaves no formato: PIXEASY-XXXX-XXXX-XXXX-XXXX

import hmac
import hashlib
import json
from datetime import datetime
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# O segredo fica em core/_secret.py (gitignored).
# Sem ele, o app roda em modo demo (não valida chaves reais).
# ─────────────────────────────────────────────────────────────────────────────
try:
    from core._secret import SEGREDO as _SEGREDO
except ImportError:
    _SEGREDO = b'DEMO_KEY_REPLACE_WITH_REAL_SECRET'

# Alfabeto sem caracteres ambíguos (sem I, O, 0, 1 — evita confusão na digitação)
ALFABETO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'

CAMINHO_LICENCA = Path(__file__).parent.parent / 'data' / 'license.json'


def _calcular_checksum(payload: str) -> str:
    """Calcula 4 caracteres de checksum HMAC para o payload de 12 chars."""
    h = hmac.new(_SEGREDO, payload.upper().encode(), hashlib.sha256).digest()
    valor = int.from_bytes(h[:3], 'big')
    checksum = ''
    for _ in range(4):
        checksum += ALFABETO[valor % len(ALFABETO)]
        valor //= len(ALFABETO)
    return checksum


def validar_chave(chave: str) -> bool:
    """
    Valida se uma chave é legítima.
    Formato esperado: PIXEASY-XXXX-XXXX-XXXX-XXXX
    Retorna True se válida, False caso contrário.
    """
    try:
        chave = chave.upper().strip()

        # Remover prefixo se presente
        if chave.startswith('PIXEASY-'):
            chave = chave[len('PIXEASY-'):]

        partes = chave.split('-')
        if len(partes) != 4:
            return False

        # Verificar tamanho de cada parte
        if any(len(p) != 4 for p in partes):
            return False

        payload = ''.join(partes[:3])         # 12 chars de dados
        checksum_informado = partes[3]         # 4 chars de verificação

        # Verificar que todos os chars são do alfabeto válido
        for c in payload + checksum_informado:
            if c not in ALFABETO:
                return False

        # Recalcular e comparar checksum (compare_digest evita timing attacks)
        checksum_esperado = _calcular_checksum(payload)
        return hmac.compare_digest(checksum_informado, checksum_esperado)

    except Exception:
        return False


def formatar_chave(chave: str) -> str:
    """Formata a chave no padrão PIXEASY-XXXX-XXXX-XXXX-XXXX."""
    chave = chave.upper().strip().replace(' ', '').replace('-', '')
    if chave.startswith('PIXEASY'):
        chave = chave[7:]
    chave = chave.replace('-', '')
    if len(chave) == 16:
        return f"PIXEASY-{chave[0:4]}-{chave[4:8]}-{chave[8:12]}-{chave[12:16]}"
    return chave


# ── Persistência de licença ───────────────────────────────────────────────────

def carregar_licenca() -> dict:
    """
    Carrega a licença salva localmente.
    Retorna dict com 'ativa', 'chave', 'data_ativacao'.
    """
    try:
        if CAMINHO_LICENCA.exists():
            with open(CAMINHO_LICENCA, 'r', encoding='utf-8') as f:
                dados = json.load(f)
            # Re-validar a chave salva (evita edição manual do arquivo)
            if dados.get('ativa') and validar_chave(dados.get('chave', '')):
                return dados
    except Exception:
        pass
    return {'ativa': False, 'chave': '', 'data_ativacao': ''}


def salvar_licenca(chave: str) -> bool:
    """
    Salva a licença ativada localmente.
    Retorna True se salvo com sucesso.
    """
    try:
        CAMINHO_LICENCA.parent.mkdir(parents=True, exist_ok=True)
        dados = {
            'ativa': True,
            'chave': chave.upper().strip(),
            'data_ativacao': datetime.now().strftime('%d/%m/%Y %H:%M')
        }
        with open(CAMINHO_LICENCA, 'w', encoding='utf-8') as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def desativar_licenca() -> bool:
    """Remove a licença salva (para testes ou suporte)."""
    try:
        if CAMINHO_LICENCA.exists():
            CAMINHO_LICENCA.unlink()
        return True
    except Exception:
        return False


def is_pro() -> bool:
    """Atalho: retorna True se o app está ativado como Pro."""
    return carregar_licenca().get('ativa', False)
