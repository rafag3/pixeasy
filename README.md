# ⚡ PixEasy

**Redimensionador e conversor de imagens em lote para Windows**

PixEasy é um aplicativo desktop moderno que permite redimensionar, converter e comprimir centenas de imagens de uma vez — com preview em tempo real e perfis de configuração salvos.

Desenvolvido com Python + CustomTkinter, com visual inspirado no Windows 11.

---

## ✨ Funcionalidades

- **Drag & drop** de imagens e pastas inteiras
- **Redimensionamento inteligente** — sem achatamento:
  - ✂ Recortar pelo centro (ideal para redes sociais)
  - ⬜ Conter com fundo colorido (letterbox)
  - Dimensões fixas, por largura, altura ou porcentagem
- **Conversão de formato**: JPG, PNG, WEBP
- **Compressão** com slider de qualidade (1–100)
- **Perfis salvos** (Instagram Stories, Feed, E-commerce, Wallpaper HD, Web)
- **Processamento paralelo** com `concurrent.futures`
- **Preview em tempo real** antes de processar
- **Renomeação em lote** com prefixo e sequência
- **Histórico de sessões** em JSON
- **Sistema de licença Pro** com chave de ativação

---

## 🖥️ Interface

Layout em três painéis:

| Painel | Conteúdo |
|--------|----------|
| Esquerdo | Lista de imagens com thumbnails |
| Central | Configurações de processamento |
| Direito | Preview com configurações aplicadas |

---

## 🚀 Como rodar (desenvolvimento)

### Pré-requisitos

- Python 3.10+
- Windows 10/11

### Instalação

```bash
git clone https://github.com/seu-usuario/pixeasy.git
cd pixeasy
pip install -r requirements.txt
```

### Configurar o segredo da licença

O sistema de licença usa um segredo HMAC privado. Para rodar localmente, crie o arquivo `core/_secret.py` (não está no repositório):

```python
# core/_secret.py
SEGREDO = b'seu-segredo-aqui'
```

> Sem esse arquivo, o app roda normalmente mas não valida chaves Pro.

### Executar

```bash
python main.py
```

---

## 📦 Gerar o .exe

```bash
# Instalar PyInstaller
pip install pyinstaller

# Build com duplo clique
build.bat

# Ou manualmente:
pyinstaller --onefile --windowed --name "PixEasy" --icon "assets/icon.ico" \
  --add-data "assets;assets" --add-data "data/profiles.json;data" \
  --collect-all customtkinter main.py
```

O executável é gerado em `dist/PixEasy.exe`.

---

## 🗂️ Estrutura do projeto

```
pixeasy/
├── main.py                    # Entry point
├── requirements.txt
├── build.bat                  # Script de build do .exe
├── ui/
│   ├── app.py                 # Janela principal
│   ├── sidebar.py             # Lista de imagens + drag & drop
│   ├── settings_panel.py      # Painel de configurações
│   ├── preview.py             # Preview em tempo real
│   └── activation_dialog.py  # Janela de ativação Pro
├── core/
│   ├── processor.py           # Motor de processamento (Pillow)
│   ├── profiles.py            # Gerenciamento de perfis JSON
│   └── license.py             # Validação de licença (HMAC-SHA256)
├── data/
│   └── profiles.json          # Perfis padrão
└── assets/
    └── icon.ico
```

---

## 🛠️ Stack

| Tecnologia | Uso |
|-----------|-----|
| [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) | Interface moderna (Windows 11 style) |
| [Pillow](https://python-pillow.org/) | Processamento de imagens |
| `concurrent.futures` | Processamento paralelo |
| `hmac` + `hashlib` | Sistema de licença |
| `json` | Perfis e histórico |

---

## 📋 Versão Gratuita vs Pro

| Funcionalidade | Grátis | Pro |
|---|:---:|:---:|
| Imagens por sessão | 10 | Ilimitado |
| Formatos (JPG, PNG) | ✅ | ✅ |
| WEBP | ✅ | ✅ |
| Perfis salvos | ✅ | ✅ |
| Processamento paralelo | ✅ | ✅ |

---

## 📄 Licença

Este projeto é proprietário. O código-fonte é disponibilizado para fins de portfólio.  
Não é permitido uso comercial sem autorização do autor.

---

*Desenvolvido por Rafael G.*
