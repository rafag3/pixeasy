# ui/sidebar.py
# Painel esquerdo do PixEasy — lista de imagens com thumbnails e drag & drop

import os
import tkinter as tk
from pathlib import Path
import customtkinter as ctk
from PIL import Image, ImageTk

# Extensões aceitas
EXTENSOES_ACEITAS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tiff", ".tif"}


class ItemImagem(ctk.CTkFrame):
    """
    Widget de item individual na lista de imagens.
    Exibe thumbnail, nome do arquivo e botão de remoção.
    """

    def __init__(self, master, caminho: str, callback_selecionar, callback_remover, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.caminho = caminho
        self.callback_selecionar = callback_selecionar
        self.callback_remover = callback_remover
        self.selecionado = False

        self._construir()

    def _construir(self):
        self.configure(
            corner_radius=8,
            fg_color="transparent",
            cursor="hand2"
        )

        # Frame interno clicável
        self.frame_conteudo = ctk.CTkFrame(
            self,
            corner_radius=8,
            fg_color="#FFFFFF",
            border_width=1,
            border_color="#E0E0E0"
        )
        self.frame_conteudo.pack(fill="x", padx=4, pady=2)

        # Thumbnail
        self.label_thumb = ctk.CTkLabel(
            self.frame_conteudo,
            text="",
            width=48,
            height=48
        )
        self.label_thumb.pack(side="left", padx=(6, 4), pady=4)
        self._carregar_thumbnail()

        # Nome do arquivo
        nome = Path(self.caminho).name
        nome_exibido = nome if len(nome) <= 22 else nome[:19] + "..."
        self.label_nome = ctk.CTkLabel(
            self.frame_conteudo,
            text=nome_exibido,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#333333",
            anchor="w",
            wraplength=130
        )
        self.label_nome.pack(side="left", fill="x", expand=True, padx=(0, 4))

        # Botão remover (×)
        self.btn_remover = ctk.CTkButton(
            self.frame_conteudo,
            text="×",
            width=24,
            height=24,
            font=ctk.CTkFont(size=14),
            fg_color="transparent",
            text_color="#999999",
            hover_color="#FFEBEE",
            command=self._remover
        )
        self.btn_remover.pack(side="right", padx=(0, 4), pady=4)

        # Eventos de clique para seleção
        for widget in [self.frame_conteudo, self.label_thumb, self.label_nome]:
            widget.bind("<Button-1>", self._selecionar)

    def _carregar_thumbnail(self):
        """Carrega e exibe o thumbnail da imagem."""
        try:
            with Image.open(self.caminho) as img:
                img.thumbnail((48, 48), Image.LANCZOS)
                # Converter para RGB se necessário
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                foto = ImageTk.PhotoImage(img)
                self.label_thumb.configure(image=foto)
                self.label_thumb.image = foto  # Manter referência
        except Exception:
            # Ícone padrão se não conseguir carregar
            self.label_thumb.configure(text="🖼", font=ctk.CTkFont(size=24))

    def _selecionar(self, event=None):
        self.callback_selecionar(self.caminho)

    def _remover(self):
        self.callback_remover(self.caminho)

    def definir_selecionado(self, selecionado: bool):
        """Atualiza o visual de seleção do item."""
        self.selecionado = selecionado
        if selecionado:
            self.frame_conteudo.configure(
                fg_color="#E3F2FD",
                border_color="#42A5F5"
            )
        else:
            self.frame_conteudo.configure(
                fg_color="#FFFFFF",
                border_color="#E0E0E0"
            )


class Sidebar(ctk.CTkFrame):
    """
    Painel esquerdo com a lista de imagens carregadas.
    Suporta drag & drop, adição por botão e remoção individual.
    """

    LIMITE_GRATUITO = 10

    def __init__(self, master, is_pro: bool = False, callback_selecao=None, callback_lista_alterada=None, **kwargs):
        super().__init__(master, **kwargs)

        self.is_pro = is_pro
        self.callback_selecao = callback_selecao          # Chamado ao selecionar imagem
        self.callback_lista_alterada = callback_lista_alterada  # Chamado ao adicionar/remover

        self.arquivos: list[str] = []          # Lista de caminhos
        self.itens_widgets: dict[str, ItemImagem] = {}  # caminho -> widget
        self.selecionado: str | None = None    # Caminho selecionado

        self._construir()
        self._configurar_drop()

    def _construir(self):
        self.configure(
            fg_color="#F5F5F5",
            corner_radius=0
        )

        # Cabeçalho
        frame_header = ctk.CTkFrame(self, fg_color="transparent")
        frame_header.pack(fill="x", padx=12, pady=(12, 6))

        ctk.CTkLabel(
            frame_header,
            text="Imagens",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color="#1565C0"
        ).pack(side="left")

        self.label_contagem = ctk.CTkLabel(
            frame_header,
            text="0",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#666666"
        )
        self.label_contagem.pack(side="right")

        # Botão adicionar imagens
        self.btn_adicionar = ctk.CTkButton(
            self,
            text="+ Adicionar Imagens",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            corner_radius=8,
            height=34,
            command=self._abrir_seletor
        )
        self.btn_adicionar.pack(fill="x", padx=12, pady=(0, 6))

        # Área de drop com scroll
        self.frame_drop = ctk.CTkFrame(
            self,
            fg_color="#EEEEEE",
            corner_radius=8,
            border_width=2,
            border_color="#BDBDBD"
        )
        self.frame_drop.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        # Label de instrução de drop (visível quando vazio)
        self.label_drop = ctk.CTkLabel(
            self.frame_drop,
            text="Arraste imagens\nou pastas aqui",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#9E9E9E",
            justify="center"
        )
        self.label_drop.place(relx=0.5, rely=0.5, anchor="center")

        # ScrollFrame para lista de imagens
        self.scroll = ctk.CTkScrollableFrame(
            self.frame_drop,
            fg_color="transparent",
            scrollbar_button_color="#BDBDBD",
            scrollbar_button_hover_color="#9E9E9E"
        )
        self.scroll.pack(fill="both", expand=True, padx=4, pady=4)

        # Rodapé: botão limpar tudo
        self.btn_limpar = ctk.CTkButton(
            self,
            text="Limpar Tudo",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            text_color="#666666",
            hover_color="#FFEBEE",
            border_width=1,
            border_color="#E0E0E0",
            corner_radius=6,
            height=28,
            command=self.limpar_tudo
        )
        self.btn_limpar.pack(fill="x", padx=12, pady=(0, 12))

    def _configurar_drop(self):
        """
        Configura drag & drop usando tkinterdnd2 se disponível,
        ou fallback com bindings nativos do tkinter.
        """
        try:
            # Tentar usar tkinterdnd2 (opcional)
            import tkinterdnd2
            self.frame_drop.drop_target_register("DND_Files")
            self.frame_drop.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            # Fallback: arrastar não funciona, mas o botão ainda funciona
            pass

    def _on_drop(self, event):
        """Processa os arquivos soltos via drag & drop."""
        # O evento retorna uma string com caminhos entre chaves
        dados = event.data
        caminhos = self._parsear_drop(dados)
        self.adicionar_arquivos(caminhos)

    def _parsear_drop(self, dados: str) -> list[str]:
        """Extrai caminhos da string de evento de drop."""
        caminhos = []
        # Formato pode ser {caminho1} {caminho2} ou caminho1\ncaminho2
        dados = dados.strip()
        if dados.startswith("{"):
            # Formato: {/caminho/arquivo.jpg} {/outro/arquivo.png}
            import re
            caminhos = re.findall(r"\{([^}]+)\}", dados)
        else:
            caminhos = dados.split("\n")

        resultado = []
        for c in caminhos:
            c = c.strip().strip("{}")
            if os.path.isdir(c):
                # Adicionar todas as imagens da pasta
                resultado.extend(self._listar_imagens_pasta(c))
            elif os.path.isfile(c):
                resultado.append(c)
        return resultado

    def _listar_imagens_pasta(self, pasta: str) -> list[str]:
        """Lista todas as imagens numa pasta (não recursivo)."""
        imagens = []
        try:
            for entrada in sorted(Path(pasta).iterdir()):
                if entrada.is_file() and entrada.suffix.lower() in EXTENSOES_ACEITAS:
                    imagens.append(str(entrada))
        except Exception:
            pass
        return imagens

    def _abrir_seletor(self):
        """Abre diálogo para selecionar arquivos de imagem."""
        from tkinter import filedialog
        caminhos = filedialog.askopenfilenames(
            title="Selecionar Imagens",
            filetypes=[
                ("Imagens", "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tiff *.tif"),
                ("JPEG", "*.jpg *.jpeg"),
                ("PNG", "*.png"),
                ("WebP", "*.webp"),
                ("Todos os arquivos", "*.*")
            ]
        )
        if caminhos:
            self.adicionar_arquivos(list(caminhos))

    def adicionar_arquivos(self, caminhos: list[str]) -> int:
        """
        Adiciona arquivos à lista. Respeita o limite da versão gratuita.
        Retorna o número de arquivos efetivamente adicionados.
        """
        adicionados = 0
        for caminho in caminhos:
            # Verificar se já está na lista
            if caminho in self.arquivos:
                continue

            # Verificar extensão
            if Path(caminho).suffix.lower() not in EXTENSOES_ACEITAS:
                continue

            # Verificar limite gratuito
            if not self.is_pro and len(self.arquivos) >= self.LIMITE_GRATUITO:
                self._mostrar_modal_pro()
                break

            self.arquivos.append(caminho)
            self._adicionar_widget(caminho)
            adicionados += 1

        self._atualizar_visual()

        if adicionados > 0 and self.callback_lista_alterada:
            self.callback_lista_alterada(self.arquivos)

        return adicionados

    def _adicionar_widget(self, caminho: str):
        """Cria e adiciona o widget de item para o caminho dado."""
        item = ItemImagem(
            self.scroll,
            caminho=caminho,
            callback_selecionar=self._selecionar_imagem,
            callback_remover=self.remover_arquivo
        )
        item.pack(fill="x", pady=1)
        self.itens_widgets[caminho] = item

        # Selecionar automaticamente a primeira imagem
        if len(self.arquivos) == 1:
            self._selecionar_imagem(caminho)

    def _selecionar_imagem(self, caminho: str):
        """Marca uma imagem como selecionada e notifica o callback."""
        # Desmarcar anterior
        if self.selecionado and self.selecionado in self.itens_widgets:
            self.itens_widgets[self.selecionado].definir_selecionado(False)

        self.selecionado = caminho

        # Marcar nova seleção
        if caminho in self.itens_widgets:
            self.itens_widgets[caminho].definir_selecionado(True)

        if self.callback_selecao:
            self.callback_selecao(caminho)

    def remover_arquivo(self, caminho: str):
        """Remove um arquivo da lista."""
        if caminho in self.arquivos:
            self.arquivos.remove(caminho)

        if caminho in self.itens_widgets:
            self.itens_widgets[caminho].destroy()
            del self.itens_widgets[caminho]

        # Se era o selecionado, selecionar o próximo disponível
        if self.selecionado == caminho:
            self.selecionado = None
            if self.arquivos:
                self._selecionar_imagem(self.arquivos[0])
            elif self.callback_selecao:
                self.callback_selecao(None)

        self._atualizar_visual()
        if self.callback_lista_alterada:
            self.callback_lista_alterada(self.arquivos)

    def limpar_tudo(self):
        """Remove todas as imagens da lista."""
        for widget in self.itens_widgets.values():
            widget.destroy()
        self.itens_widgets.clear()
        self.arquivos.clear()
        self.selecionado = None
        self._atualizar_visual()

        if self.callback_selecao:
            self.callback_selecao(None)
        if self.callback_lista_alterada:
            self.callback_lista_alterada(self.arquivos)

    def _atualizar_visual(self):
        """Atualiza o contador e mostra/esconde o label de drop."""
        total = len(self.arquivos)
        limite = "∞" if self.is_pro else str(self.LIMITE_GRATUITO)
        self.label_contagem.configure(text=f"{total}/{limite}")

        if total == 0:
            self.label_drop.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.label_drop.place_forget()

    def _mostrar_modal_pro(self):
        """Exibe modal informando sobre o limite da versão gratuita."""
        modal = ctk.CTkToplevel(self)
        modal.title("PixEasy Pro")
        modal.geometry("380x260")
        modal.resizable(False, False)
        modal.grab_set()  # Modal bloqueante
        modal.focus()

        # Centralizar
        modal.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() // 2) - 190
        y = self.winfo_rooty() + (self.winfo_height() // 2) - 130
        modal.geometry(f"+{x}+{y}")

        # Conteúdo
        ctk.CTkLabel(
            modal,
            text="⚡ Limite da versão gratuita",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color="#1565C0"
        ).pack(pady=(24, 8))

        ctk.CTkLabel(
            modal,
            text=f"A versão gratuita do PixEasy permite\nprocessar até {self.LIMITE_GRATUITO} imagens por sessão.",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#555555",
            justify="center"
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            modal,
            text="Com o PixEasy Pro você tem:\n✓ Imagens ilimitadas\n✓ Processamento prioritário\n✓ Recursos exclusivos",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#444444",
            justify="left"
        ).pack(pady=(0, 16))

        frame_btns = ctk.CTkFrame(modal, fg_color="transparent")
        frame_btns.pack(pady=(0, 16))

        ctk.CTkButton(
            frame_btns,
            text="Conhecer o Pro →",
            fg_color="#1565C0",
            hover_color="#0D47A1",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            width=150,
            height=36,
            corner_radius=8,
            command=modal.destroy
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            frame_btns,
            text="Fechar",
            fg_color="transparent",
            text_color="#666666",
            hover_color="#F5F5F5",
            border_width=1,
            border_color="#CCCCCC",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            width=100,
            height=36,
            corner_radius=8,
            command=modal.destroy
        ).pack(side="left", padx=6)

    def obter_arquivos(self) -> list[str]:
        """Retorna a lista atual de caminhos de arquivos."""
        return list(self.arquivos)
