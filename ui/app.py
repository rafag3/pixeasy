# ui/app.py
# Janela principal do PixEasy — integra todos os painéis e orquestra o fluxo

import os
import threading
import customtkinter as ctk

from ui.sidebar import Sidebar
from ui.settings_panel import PainelConfiguracoes
from ui.preview import PainelPreview
from core.processor import ProcessadorLote, salvar_historico
from core.license import is_pro, carregar_licenca

ctk.set_appearance_mode('light')
ctk.set_default_color_theme('blue')


class AppPixEasy(ctk.CTk):
    """Janela principal do PixEasy."""

    def __init__(self):
        super().__init__()

        # Verificar licença na inicialização
        self._is_pro = is_pro()

        self.title('PixEasy — Redimensionador de Imagens')
        self.geometry('1100x700')
        self.minsize(900, 600)

        try:
            from pathlib import Path
            ico = Path(__file__).parent.parent / 'assets' / 'icon.ico'
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass

        self.config_atual: dict = {}
        self.processando: bool = False
        self._processador = ProcessadorLote()

        self._construir_interface()

    # ── Construção da interface ───────────────────────────────────────────────

    def _construir_interface(self):
        self._construir_topbar()

        self.frame_principal = ctk.CTkFrame(self, fg_color='#F5F5F5', corner_radius=0)
        self.frame_principal.pack(fill='both', expand=True)
        self.frame_principal.columnconfigure(0, weight=0, minsize=220)
        self.frame_principal.columnconfigure(1, weight=1, minsize=320)
        self.frame_principal.columnconfigure(2, weight=1, minsize=280)
        self.frame_principal.rowconfigure(0, weight=1)

        self.sidebar = Sidebar(
            self.frame_principal,
            is_pro=self._is_pro,
            callback_selecao=self._on_imagem_selecionada,
            callback_lista_alterada=self._on_lista_alterada,
            width=220
        )
        self.sidebar.grid(row=0, column=0, sticky='nsew')

        ctk.CTkFrame(self.frame_principal, width=1, fg_color='#E0E0E0').grid(
            row=0, column=0, sticky='nse'
        )

        self.painel_config = PainelConfiguracoes(
            self.frame_principal,
            callback_config_alterada=self._on_config_alterada
        )
        self.painel_config.grid(row=0, column=1, sticky='nsew')

        ctk.CTkFrame(self.frame_principal, width=1, fg_color='#E0E0E0').grid(
            row=0, column=2, sticky='nsw'
        )

        self.painel_preview = PainelPreview(self.frame_principal)
        self.painel_preview.grid(row=0, column=2, sticky='nsew')

        self._construir_rodape()

    def _construir_topbar(self):
        """Barra de título com logo, badge de versão e botão Ativar Pro."""
        self.topbar = ctk.CTkFrame(self, fg_color='#1565C0', corner_radius=0, height=52)
        self.topbar.pack(fill='x')
        self.topbar.pack_propagate(False)

        # Logo
        ctk.CTkLabel(
            self.topbar,
            text='⚡ PixEasy',
            font=ctk.CTkFont(family='Segoe UI', size=18, weight='bold'),
            text_color='#FFFFFF'
        ).pack(side='left', padx=16)

        # Badge de versão (clicável para ver info da licença)
        badge_texto = 'PRO' if self._is_pro else 'Grátis'
        badge_cor   = '#FFD600' if self._is_pro else '#42A5F5'
        badge_tc    = '#1A1A1A' if self._is_pro else '#FFFFFF'
        self.badge_versao = ctk.CTkButton(
            self.topbar,
            text=badge_texto,
            font=ctk.CTkFont(family='Segoe UI', size=10, weight='bold'),
            text_color=badge_tc,
            fg_color=badge_cor,
            hover_color='#FFF176' if self._is_pro else '#1E88E5',
            corner_radius=4,
            width=44,
            height=22,
            command=self._on_badge_clicado
        )
        self.badge_versao.pack(side='left', padx=(0, 14))

        # Subtítulo
        ctk.CTkLabel(
            self.topbar,
            text='Redimensione e converta imagens em segundos',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            text_color='#90CAF9'
        ).pack(side='left')

        # Botão "Ativar Pro" — visível apenas na versão gratuita
        if not self._is_pro:
            self.btn_ativar_pro = ctk.CTkButton(
                self.topbar,
                text='✦  Ativar Pro',
                font=ctk.CTkFont(family='Segoe UI', size=11, weight='bold'),
                fg_color='#FFD600',
                text_color='#1A1A1A',
                hover_color='#FFF176',
                corner_radius=6,
                height=30,
                width=110,
                command=self._abrir_dialog_ativacao
            )
            self.btn_ativar_pro.pack(side='right', padx=(0, 12))

        # Versão
        ctk.CTkLabel(
            self.topbar,
            text='v1.1',
            font=ctk.CTkFont(family='Segoe UI', size=10),
            text_color='#90CAF9'
        ).pack(side='right', padx=(0, 8) if not self._is_pro else (0, 16))

    def _construir_rodape(self):
        """Rodapé com botão processar, barra de progresso e log."""
        rodape = ctk.CTkFrame(self, fg_color='#FFFFFF', corner_radius=0, height=160)
        rodape.pack(fill='x', side='bottom')
        rodape.pack_propagate(False)
        ctk.CTkFrame(rodape, height=1, fg_color='#E0E0E0').pack(fill='x')

        conteudo = ctk.CTkFrame(rodape, fg_color='transparent')
        conteudo.pack(fill='both', expand=True, padx=16, pady=10)

        frame_esq = ctk.CTkFrame(conteudo, fg_color='transparent')
        frame_esq.pack(side='left', fill='y')

        self.btn_processar = ctk.CTkButton(
            frame_esq,
            text='▶  Processar Imagens',
            font=ctk.CTkFont(family='Segoe UI', size=14, weight='bold'),
            fg_color='#1565C0',
            hover_color='#0D47A1',
            corner_radius=10,
            height=46,
            width=220,
            command=self._iniciar_processamento,
            state='disabled'
        )
        self.btn_processar.pack(pady=(4, 8))

        frame_prog = ctk.CTkFrame(frame_esq, fg_color='transparent')
        frame_prog.pack(fill='x')

        self.barra_progresso = ctk.CTkProgressBar(
            frame_prog, width=220, height=8,
            fg_color='#E0E0E0', progress_color='#42A5F5', corner_radius=4
        )
        self.barra_progresso.set(0)
        self.barra_progresso.pack(side='left')

        self.label_progresso = ctk.CTkLabel(
            frame_prog, text='0/0',
            font=ctk.CTkFont(family='Segoe UI', size=10),
            text_color='#666666', width=45
        )
        self.label_progresso.pack(side='left', padx=(8, 0))

        frame_dir = ctk.CTkFrame(conteudo, fg_color='transparent')
        frame_dir.pack(side='left', fill='both', expand=True, padx=(20, 0))

        ctk.CTkLabel(
            frame_dir, text='Log',
            font=ctk.CTkFont(family='Segoe UI', size=11, weight='bold'),
            text_color='#9E9E9E'
        ).pack(anchor='w')

        self.texto_log = ctk.CTkTextbox(
            frame_dir, height=90,
            font=ctk.CTkFont(family='Consolas', size=10),
            fg_color='#F8F8F8', text_color='#444444',
            border_width=1, border_color='#E0E0E0',
            corner_radius=6, state='disabled'
        )
        self.texto_log.pack(fill='both', expand=True)

    # ── Ativação Pro ─────────────────────────────────────────────────────────

    def _abrir_dialog_ativacao(self):
        """Abre a janela de inserção da chave de licença."""
        from ui.activation_dialog import DialogAtivacao
        DialogAtivacao(self, callback_ativado=self._on_pro_ativado)

    def _on_badge_clicado(self):
        """Badge clicado: abre info da licença (Pro) ou dialog de ativação (Grátis)."""
        if self._is_pro:
            from ui.activation_dialog import DialogInfoLicenca
            DialogInfoLicenca(self)
        else:
            self._abrir_dialog_ativacao()

    def _on_pro_ativado(self):
        """
        Chamado após ativação bem-sucedida.
        Atualiza a UI sem reiniciar o app.
        """
        self._is_pro = True
        self.sidebar.is_pro = True

        # Atualizar badge para PRO
        self.badge_versao.configure(
            text='PRO',
            fg_color='#FFD600',
            text_color='#1A1A1A',
            hover_color='#FFF176'
        )

        # Remover botão "Ativar Pro"
        if hasattr(self, 'btn_ativar_pro'):
            self.btn_ativar_pro.destroy()

        # Atualizar contador da sidebar
        self.sidebar._atualizar_visual()

        self._log('✦ PixEasy Pro ativado! Obrigado pela sua compra.')

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _on_imagem_selecionada(self, caminho):
        self.painel_preview.atualizar(caminho, self.config_atual)

    def _on_lista_alterada(self, arquivos):
        total = len(arquivos)
        if total == 0:
            self.btn_processar.configure(text='▶  Processar Imagens', state='disabled')
        else:
            self.btn_processar.configure(
                text=f"▶  Processar {total} Imagem{'ns' if total > 1 else ''}",
                state='normal'
            )

    def _on_config_alterada(self, config):
        self.config_atual = config
        if hasattr(self, 'sidebar') and self.sidebar.selecionado:
            self.painel_preview.atualizar(self.sidebar.selecionado, config)

    # ── Processamento ─────────────────────────────────────────────────────────

    def _iniciar_processamento(self):
        if self.processando:
            return

        arquivos = self.sidebar.obter_arquivos()
        if not arquivos:
            self._log('⚠ Nenhuma imagem carregada.')
            return

        config = self.painel_config.obter_configuracao()
        pasta_saida = self.painel_config.obter_pasta_saida(arquivos[0])

        self.processando = True
        self.btn_processar.configure(text='⏳ Processando...', state='disabled')
        self.barra_progresso.set(0)
        self.label_progresso.configure(text=f'0/{len(arquivos)}')
        self._log(f'▶ Iniciando processamento de {len(arquivos)} imagem(ns)...')
        self._log(f'   Pasta de saída: {pasta_saida}')

        threading.Thread(
            target=self._executar_processamento,
            args=(arquivos, pasta_saida, config),
            daemon=True
        ).start()

    def _executar_processamento(self, arquivos, pasta_saida, config):
        def cb(concluidos, total, res):
            nome = os.path.basename(res.get('arquivo_entrada', ''))
            icone = '✓' if res['sucesso'] else '✗'
            erro = '' if res['sucesso'] else f" — {res.get('erro', '')}"
            msg = f'   {icone} {nome}{erro}'
            prog = concluidos / total
            self.after(0, lambda: self._atualizar_progresso(concluidos, total, prog, msg))

        resultado = self._processador.processar(
            arquivos=arquivos,
            pasta_saida=pasta_saida,
            config=config,
            callback_progresso=cb
        )

        salvar_historico({
            'total_imagens': resultado['total'],
            'sucesso': resultado['sucesso'],
            'falhas': resultado['falhas'],
            'pasta_saida': pasta_saida,
            'formato': config.get('formato_saida'),
            'qualidade': config.get('qualidade')
        })

        self.after(0, lambda: self._finalizar_processamento(resultado))

    def _atualizar_progresso(self, concluidos, total, progresso, msg):
        self.barra_progresso.set(progresso)
        self.label_progresso.configure(text=f'{concluidos}/{total}')
        self._log(msg)

    def _finalizar_processamento(self, resultado):
        self.processando = False
        self._log(f"\n✅ Concluído! {resultado['sucesso']}/{resultado['total']} imagem(ns) processadas.")
        if resultado['falhas']:
            self._log(f"   ⚠ {resultado['falhas']} falha(s).")
        arquivos = self.sidebar.obter_arquivos()
        self.btn_processar.configure(
            text=f"▶  Processar {len(arquivos)} Imagem{'ns' if len(arquivos) > 1 else ''}",
            state='normal'
        )
        self.barra_progresso.set(1.0)

    def _log(self, msg):
        self.texto_log.configure(state='normal')
        self.texto_log.insert('end', msg + '\n')
        self.texto_log.see('end')
        self.texto_log.configure(state='disabled')
