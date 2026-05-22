# ui/preview.py
# Painel de preview de imagem do PixEasy
# Mostra visualização da imagem selecionada com configurações aplicadas

import threading
import customtkinter as ctk
from PIL import Image, ImageTk
from pathlib import Path


class PainelPreview(ctk.CTkFrame):
    """
    Painel de preview que exibe a imagem selecionada
    com as configurações aplicadas em tempo real.
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        self.caminho_atual: str | None = None
        self.config_atual: dict = {}
        self.foto_tk = None           # Referência para evitar garbage collection
        self._thread_preview = None   # Thread de carregamento assíncrono

        self._construir()

    def _construir(self):
        self.configure(fg_color="#FAFAFA", corner_radius=0)

        # Cabeçalho
        frame_header = ctk.CTkFrame(self, fg_color="transparent")
        frame_header.pack(fill="x", padx=12, pady=(12, 6))

        ctk.CTkLabel(
            frame_header,
            text="Preview",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color="#1565C0"
        ).pack(side="left")

        self.label_status_preview = ctk.CTkLabel(
            frame_header,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#9E9E9E"
        )
        self.label_status_preview.pack(side="right")

        # Área de imagem
        self.frame_imagem = ctk.CTkFrame(
            self,
            fg_color="#EEEEEE",
            corner_radius=8,
            border_width=1,
            border_color="#E0E0E0"
        )
        self.frame_imagem.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        # Label da imagem (centralizado)
        self.label_imagem = ctk.CTkLabel(
            self.frame_imagem,
            text="Selecione uma imagem\npara ver o preview",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#9E9E9E",
            justify="center",
            image=None
        )
        self.label_imagem.place(relx=0.5, rely=0.5, anchor="center")

        # Indicador de carregamento
        self.label_carregando = ctk.CTkLabel(
            self.frame_imagem,
            text="⟳ Gerando preview...",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#42A5F5"
        )

        # Informações da imagem
        self.frame_info = ctk.CTkFrame(self, fg_color="#F0F0F0", corner_radius=8)
        self.frame_info.pack(fill="x", padx=12, pady=(0, 12))

        frame_info_linha = ctk.CTkFrame(self.frame_info, fg_color="transparent")
        frame_info_linha.pack(fill="x", padx=10, pady=6)

        # Info original
        frame_orig = ctk.CTkFrame(frame_info_linha, fg_color="transparent")
        frame_orig.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            frame_orig,
            text="ORIGINAL",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
            text_color="#9E9E9E"
        ).pack(anchor="w")

        self.label_info_orig = ctk.CTkLabel(
            frame_orig,
            text="—",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#444444"
        )
        self.label_info_orig.pack(anchor="w")

        # Separador vertical
        ctk.CTkFrame(frame_info_linha, width=1, fg_color="#E0E0E0").pack(side="left", fill="y", padx=10)

        # Info resultado
        frame_result = ctk.CTkFrame(frame_info_linha, fg_color="transparent")
        frame_result.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            frame_result,
            text="RESULTADO",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
            text_color="#9E9E9E"
        ).pack(anchor="w")

        self.label_info_result = ctk.CTkLabel(
            frame_result,
            text="—",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#1565C0"
        )
        self.label_info_result.pack(anchor="w")

        # Vincular resize da janela para reajustar a imagem
        self.frame_imagem.bind("<Configure>", self._on_resize)

    def _on_resize(self, event=None):
        """Recarrega o preview quando o painel é redimensionado."""
        if self.caminho_atual:
            self._atualizar_preview_async()

    def atualizar(self, caminho: str | None, config: dict):
        """
        Atualiza o preview com nova imagem ou nova configuração.
        Chamado externamente quando o usuário seleciona imagem ou altera config.
        """
        self.caminho_atual = caminho
        self.config_atual = config

        if not caminho:
            self._limpar()
            return

        self._atualizar_preview_async()

    def _atualizar_preview_async(self):
        """Gera o preview em thread separada para não travar a UI."""
        self.label_carregando.place(relx=0.5, rely=0.5, anchor="center")
        self.label_imagem.place_forget()

        # Cancelar thread anterior se ainda rodando
        caminho = self.caminho_atual
        config = dict(self.config_atual)

        thread = threading.Thread(
            target=self._gerar_preview_thread,
            args=(caminho, config),
            daemon=True
        )
        self._thread_preview = thread
        thread.start()

    def _gerar_preview_thread(self, caminho: str, config: dict):
        """Roda em thread: gera a imagem de preview."""
        try:
            from core.processor import gerar_preview, calcular_novas_dimensoes

            # Tamanho disponível para preview
            largura_area = max(100, self.frame_imagem.winfo_width() - 20)
            altura_area = max(100, self.frame_imagem.winfo_height() - 20)

            img = gerar_preview(caminho, config, (largura_area, altura_area))

            if img:
                # Obter info da imagem original
                with Image.open(caminho) as img_orig:
                    w_orig, h_orig = img_orig.size
                    formato_orig = img_orig.format or Path(caminho).suffix[1:].upper()
                    tamanho_orig = Path(caminho).stat().st_size

                # Calcular dimensões resultado
                with Image.open(caminho) as img_orig2:
                    w_result, h_result = calcular_novas_dimensoes(img_orig2, config)

                formato_result = config.get("formato_saida", "JPG")

                # Agendar atualização na thread principal
                self.after(0, lambda: self._aplicar_preview(
                    img, w_orig, h_orig, formato_orig, tamanho_orig,
                    w_result, h_result, formato_result
                ))
            else:
                self.after(0, self._mostrar_erro_preview)

        except Exception as e:
            self.after(0, self._mostrar_erro_preview)

    def _aplicar_preview(
        self,
        img: Image.Image,
        w_orig: int, h_orig: int, fmt_orig: str, tam_orig: int,
        w_result: int, h_result: int, fmt_result: str
    ):
        """Atualiza os widgets na thread principal com a imagem gerada."""
        try:
            self.foto_tk = ctk.CTkImage(light_image=img, size=img.size)
            self.label_imagem.configure(image=self.foto_tk, text="")
            self.label_imagem.place(relx=0.5, rely=0.5, anchor="center")
            self.label_carregando.place_forget()

            # Atualizar info original
            tam_kb = tam_orig / 1024
            tam_str = f"{tam_kb:.0f} KB" if tam_kb < 1024 else f"{tam_kb/1024:.1f} MB"
            self.label_info_orig.configure(
                text=f"{w_orig}×{h_orig} px  |  {fmt_orig}  |  {tam_str}"
            )

            # Atualizar info resultado
            self.label_info_result.configure(
                text=f"{w_result}×{h_result} px  |  {fmt_result}"
            )

            self.label_status_preview.configure(text="✓ Atualizado")
        except Exception:
            pass

    def _mostrar_erro_preview(self):
        """Exibe mensagem de erro no preview."""
        self.label_carregando.place_forget()
        self.label_imagem.configure(
            text="⚠ Não foi possível\ngerar o preview",
            image=None
        )
        self.label_imagem.place(relx=0.5, rely=0.5, anchor="center")

    def _limpar(self):
        """Reseta o painel para o estado vazio."""
        self.foto_tk = None
        self.label_imagem.configure(
            text="Selecione uma imagem\npara ver o preview",
            image=None
        )
        self.label_imagem.place(relx=0.5, rely=0.5, anchor="center")
        self.label_carregando.place_forget()
        self.label_info_orig.configure(text="—")
        self.label_info_result.configure(text="—")
        self.label_status_preview.configure(text="")
