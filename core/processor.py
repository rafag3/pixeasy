# core/processor.py
# Motor de processamento de imagens do PixEasy
# Pillow + concurrent.futures para processamento paralelo

import os
import json
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image


# ─────────────────────────────────────────────────────────────────────────────
# Modos de ajuste para redimensionamento FIXO (sem achatar!)
#
#  "recortar" → escala para cobrir, corta o excesso pelo centro (CSS cover)
#               ideal para redes sociais com dimensão exata obrigatória
#  "conter"   → encaixa dentro e preenche bordas com cor de fundo (letterbox)
#               preserva 100% da foto, adiciona margens
#  "esticar"  → distorce para forçar as dimensões exatas (evite para fotos)
# ─────────────────────────────────────────────────────────────────────────────

def _aplicar_modo_fixo(img, largura, altura, modo_ajuste, cor_fundo):
    """Redimensiona para dimensões fixas SEM achatar a imagem."""

    if modo_ajuste == 'esticar':
        return img.resize((largura, altura), Image.LANCZOS)

    elif modo_ajuste == 'recortar':
        # Escala para cobrir toda a área — corta bordas pelo centro
        w, h = img.size
        escala = max(largura / w, altura / h)
        nw, nh = int(w * escala), int(h * escala)
        img = img.resize((nw, nh), Image.LANCZOS)
        esq  = (nw - largura) // 2
        topo = (nh - altura)  // 2
        return img.crop((esq, topo, esq + largura, topo + altura))

    else:  # 'conter' — padrão profissional (letterbox / pillarbox)
        w, h = img.size
        escala = min(largura / w, altura / h)
        nw, nh = int(w * escala), int(h * escala)
        img_fit = img.resize((nw, nh), Image.LANCZOS)
        modo_tela = 'RGBA' if img.mode == 'RGBA' else 'RGB'
        tela = Image.new(modo_tela, (largura, altura), cor_fundo)
        ox = (largura - nw) // 2
        oy = (altura  - nh) // 2
        if img.mode == 'RGBA':
            tela.paste(img_fit, (ox, oy), img_fit)
        else:
            tela.paste(img_fit, (ox, oy))
        return tela


def _preparar_imagem(img, formato_saida):
    """Converte modo da imagem conforme o formato de destino."""
    if formato_saida == 'JPG':
        if img.mode in ('RGBA', 'LA'):
            fundo = Image.new('RGB', img.size, (255, 255, 255))
            fundo.paste(img, mask=img.split()[-1])
            return fundo
        elif img.mode == 'P':
            img = img.convert('RGBA')
            fundo = Image.new('RGB', img.size, (255, 255, 255))
            fundo.paste(img, mask=img.split()[-1])
            return fundo
        elif img.mode != 'RGB':
            return img.convert('RGB')
    elif img.mode == 'P':
        return img.convert('RGBA')
    return img


def _hex_para_rgb(hex_str):
    h = hex_str.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def calcular_novas_dimensoes(imagem, config):
    """Calcula as dimensões finais conforme o modo de redimensionamento."""
    w, h = imagem.size
    modo = config.get('modo_redimensionamento', 'fixo')

    if modo == 'porcentagem':
        pct = config.get('porcentagem', 100) / 100
        return int(w * pct), int(h * pct)
    elif modo == 'largura':
        nw = config.get('largura', w)
        return nw, int(h * (nw / w))
    elif modo == 'altura':
        nh = config.get('altura', h)
        return int(w * (nh / h)), nh
    else:  # fixo — retorna dimensões alvo (ajuste feito em _aplicar_modo_fixo)
        return config.get('largura', w), config.get('altura', h)


def gerar_nome_saida(caminho_original, indice, config):
    """Gera o nome do arquivo de saída."""
    modo = config.get('modo_renomeacao', 'original')
    fmt  = config.get('formato_saida', 'JPG').lower()
    ext  = 'jpg' if fmt == 'jpg' else fmt
    base = Path(caminho_original).stem
    if modo == 'prefixo':
        return f"{config.get('prefixo', 'imagem_')}{indice:03d}.{ext}"
    return f'{base}.{ext}'


def processar_imagem(args):
    """Processa uma única imagem — chamado em paralelo pelo ProcessadorLote."""
    caminho_entrada, pasta_saida, config, indice = args
    try:
        with Image.open(caminho_entrada) as img:
            fmt = config.get('formato_saida', 'JPG').upper()
            img = _preparar_imagem(img, fmt)
            modo = config.get('modo_redimensionamento', 'fixo')

            if modo == 'fixo':
                larg      = config.get('largura', img.width)
                alt       = config.get('altura',  img.height)
                ajuste    = config.get('modo_ajuste', 'conter')
                cor_fundo = _hex_para_rgb(config.get('cor_fundo', '#FFFFFF'))
                img = _aplicar_modo_fixo(img, larg, alt, ajuste, cor_fundo)
            else:
                nw, nh = calcular_novas_dimensoes(img, config)
                if (nw, nh) != img.size:
                    img = img.resize((nw, nh), Image.LANCZOS)

            os.makedirs(pasta_saida, exist_ok=True)
            nome  = gerar_nome_saida(caminho_entrada, indice, config)
            saida = os.path.join(pasta_saida, nome)
            qual  = config.get('qualidade', 90)

            if fmt == 'JPG':
                img.save(saida, 'JPEG', quality=qual, optimize=True)
            elif fmt == 'PNG':
                nivel = max(0, min(9, 9 - int(qual / 11)))
                img.save(saida, 'PNG', compress_level=nivel, optimize=True)
            elif fmt == 'WEBP':
                img.save(saida, 'WEBP', quality=qual, method=6)

        return {'sucesso': True,  'arquivo_entrada': caminho_entrada, 'arquivo_saida': saida, 'erro': None}
    except Exception as e:
        return {'sucesso': False, 'arquivo_entrada': caminho_entrada, 'arquivo_saida': None,  'erro': str(e)}


def gerar_preview(caminho, config, tamanho_max=(400, 300)):
    """Gera preview com as configurações aplicadas (para exibir na UI)."""
    try:
        with Image.open(caminho) as img:
            fmt = config.get('formato_saida', 'JPG').upper()
            img = _preparar_imagem(img, fmt)
            modo = config.get('modo_redimensionamento', 'fixo')

            if modo == 'fixo':
                larg      = config.get('largura', img.width)
                alt       = config.get('altura',  img.height)
                ajuste    = config.get('modo_ajuste', 'conter')
                cor_fundo = _hex_para_rgb(config.get('cor_fundo', '#FFFFFF'))
                img = _aplicar_modo_fixo(img, larg, alt, ajuste, cor_fundo)
            else:
                nw, nh = calcular_novas_dimensoes(img, config)
                if (nw, nh) != img.size:
                    img = img.resize((nw, nh), Image.LANCZOS)

            img.thumbnail(tamanho_max, Image.LANCZOS)
            return img.copy()
    except Exception:
        return None


# ── Processador em lote ───────────────────────────────────────────────────────

class ProcessadorLote:
    """Processa múltiplas imagens em paralelo usando ThreadPoolExecutor."""

    def __init__(self, max_workers=None):
        self.max_workers = max_workers or max(2, (os.cpu_count() or 4) // 2)

    def processar(self, arquivos, pasta_saida, config, callback_progresso=None):
        total = len(arquivos)
        resultados = []
        sucesso = falhas = 0
        tarefas = [(arq, pasta_saida, config, i + 1) for i, arq in enumerate(arquivos)]

        with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
            futuros    = {ex.submit(processar_imagem, t): t for t in tarefas}
            concluidos = 0
            for futuro in as_completed(futuros):
                res = futuro.result()
                resultados.append(res)
                concluidos += 1
                if res['sucesso']: sucesso += 1
                else:              falhas  += 1
                if callback_progresso:
                    callback_progresso(concluidos, total, res)

        return {'total': total, 'sucesso': sucesso, 'falhas': falhas, 'resultados': resultados}


# ── Histórico de sessões ──────────────────────────────────────────────────────

CAMINHO_HISTORICO = Path(__file__).parent.parent / 'data' / 'history.json'


def carregar_historico():
    try:
        if CAMINHO_HISTORICO.exists():
            with open(CAMINHO_HISTORICO, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    return []


def salvar_historico(entrada):
    hist = carregar_historico()
    hist.insert(0, {'data': datetime.now().strftime('%d/%m/%Y %H:%M'), **entrada})
    hist = hist[:100]
    CAMINHO_HISTORICO.parent.mkdir(parents=True, exist_ok=True)
    with open(CAMINHO_HISTORICO, 'w', encoding='utf-8') as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
