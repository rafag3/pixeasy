# ui/settings_panel.py
# Painel central de configurações do PixEasy
# Inclui controle de modo de ajuste (recortar/conter/esticar) para modo fixo

import os
import customtkinter as ctk
from tkinter import filedialog
from core.profiles import GerenciadorPerfis


class PainelConfiguracoes(ctk.CTkFrame):
    def __init__(self, master, callback_config_alterada=None, **kwargs):
        super().__init__(master, **kwargs)
        self.callback_config_alterada = callback_config_alterada
        self.gerenciador_perfis = GerenciadorPerfis()
        self.pasta_saida = ''
        self._construir()
        self._carregar_perfis()

    def _construir(self):
        self.configure(fg_color='#FFFFFF', corner_radius=0)
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color='#FFFFFF',
            scrollbar_button_color='#BDBDBD',
            scrollbar_button_hover_color='#9E9E9E'
        )
        self.scroll.pack(fill='both', expand=True)
        c = self.scroll

        ctk.CTkLabel(
            c, text='Configurações',
            font=ctk.CTkFont(family='Segoe UI', size=15, weight='bold'),
            text_color='#1565C0'
        ).pack(anchor='w', padx=16, pady=(14, 10))

        # ── Perfis ────────────────────────────────────────────────────────────
        self._secao(c, 'Perfis Salvos')
        frame_perfis = ctk.CTkFrame(c, fg_color='transparent')
        frame_perfis.pack(fill='x', padx=16, pady=(0, 8))
        self.combo_perfis = ctk.CTkComboBox(
            frame_perfis, values=['Selecionar perfil...'],
            font=ctk.CTkFont(family='Segoe UI', size=12),
            fg_color='#F5F5F5', border_color='#E0E0E0',
            button_color='#42A5F5', button_hover_color='#1565C0',
            dropdown_fg_color='#FFFFFF', dropdown_hover_color='#E3F2FD',
            width=200, command=self._carregar_perfil_selecionado
        )
        self.combo_perfis.pack(side='left', fill='x', expand=True)
        ctk.CTkButton(
            frame_perfis, text='Salvar',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            fg_color='#42A5F5', hover_color='#1565C0',
            width=70, height=32, corner_radius=6,
            command=self._salvar_perfil
        ).pack(side='left', padx=(6, 0))
        ctk.CTkButton(
            frame_perfis, text='Excluir',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            fg_color='transparent', text_color='#666666',
            hover_color='#FFEBEE', border_width=1, border_color='#E0E0E0',
            width=60, height=32, corner_radius=6,
            command=self._excluir_perfil
        ).pack(side='left', padx=(4, 0))
        self._separador(c)

        # ── Redimensionamento ─────────────────────────────────────────────────
        self._secao(c, 'Redimensionamento')
        self.var_modo = ctk.StringVar(value='fixo')
        frame_modos = ctk.CTkFrame(c, fg_color='transparent')
        frame_modos.pack(fill='x', padx=16, pady=(0, 8))
        for texto, valor in [('Fixo (px)', 'fixo'), ('Largura', 'largura'), ('Altura', 'altura'), ('Porcentagem', 'porcentagem')]:
            ctk.CTkRadioButton(
                frame_modos, text=texto, value=valor, variable=self.var_modo,
                font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#444444',
                fg_color='#1565C0', hover_color='#42A5F5',
                command=self._atualizar_campos_dimensao
            ).pack(side='left', padx=(0, 12))

        # Campos de dimensão
        self.frame_dimensoes = ctk.CTkFrame(c, fg_color='transparent')
        self.frame_dimensoes.pack(fill='x', padx=16, pady=(0, 4))

        self.frame_largura = ctk.CTkFrame(self.frame_dimensoes, fg_color='transparent')
        self.frame_largura.pack(side='left')
        ctk.CTkLabel(self.frame_largura, text='Largura (px)', font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#666666').pack(anchor='w')
        self.entry_largura = ctk.CTkEntry(self.frame_largura, placeholder_text='1920', font=ctk.CTkFont(family='Segoe UI', size=12), width=90, height=32, fg_color='#F5F5F5', border_color='#E0E0E0')
        self.entry_largura.pack()
        self.entry_largura.bind('<KeyRelease>', self._notificar_alteracao)

        self.frame_altura = ctk.CTkFrame(self.frame_dimensoes, fg_color='transparent')
        self.frame_altura.pack(side='left', padx=(12, 0))
        ctk.CTkLabel(self.frame_altura, text='Altura (px)', font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#666666').pack(anchor='w')
        self.entry_altura = ctk.CTkEntry(self.frame_altura, placeholder_text='1080', font=ctk.CTkFont(family='Segoe UI', size=12), width=90, height=32, fg_color='#F5F5F5', border_color='#E0E0E0')
        self.entry_altura.pack()
        self.entry_altura.bind('<KeyRelease>', self._notificar_alteracao)

        self.frame_pct = ctk.CTkFrame(self.frame_dimensoes, fg_color='transparent')
        ctk.CTkLabel(self.frame_pct, text='Porcentagem (%)', font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#666666').pack(anchor='w')
        self.entry_pct = ctk.CTkEntry(self.frame_pct, placeholder_text='50', font=ctk.CTkFont(family='Segoe UI', size=12), width=90, height=32, fg_color='#F5F5F5', border_color='#E0E0E0')
        self.entry_pct.pack()
        self.entry_pct.bind('<KeyRelease>', self._notificar_alteracao)

        # ── Modo de Ajuste de Proporção (visível apenas no modo fixo) ─────────
        self.frame_ajuste = ctk.CTkFrame(
            c, fg_color='#F0F7FF', corner_radius=8,
            border_width=1, border_color='#BBDEFB'
        )
        # (empacotado/desempacotado dinamicamente em _atualizar_campos_dimensao)
        self.frame_ajuste.pack(fill='x', padx=16, pady=(8, 4))

        ctk.CTkLabel(
            self.frame_ajuste,
            text='AJUSTE DE PROPORÇÃO',
            font=ctk.CTkFont(family='Segoe UI', size=9, weight='bold'),
            text_color='#1565C0'
        ).pack(anchor='w', padx=10, pady=(8, 4))

        self.var_ajuste = ctk.StringVar(value='conter')
        frame_opcoes = ctk.CTkFrame(self.frame_ajuste, fg_color='transparent')
        frame_opcoes.pack(fill='x', padx=10, pady=(0, 6))

        # Recortar
        col_rec = ctk.CTkFrame(frame_opcoes, fg_color='transparent')
        col_rec.pack(side='left', padx=(0, 16))
        ctk.CTkRadioButton(
            col_rec, text='✂  Recortar', value='recortar', variable=self.var_ajuste,
            font=ctk.CTkFont(family='Segoe UI', size=11, weight='bold'),
            text_color='#1565C0', fg_color='#1565C0', hover_color='#42A5F5',
            command=self._notificar_alteracao
        ).pack(anchor='w')
        ctk.CTkLabel(
            col_rec, text='Corta bordas pelo centro\nFoto sem distorção, sem margens',
            font=ctk.CTkFont(family='Segoe UI', size=9),
            text_color='#555555', justify='left'
        ).pack(anchor='w', padx=(20, 0))

        # Conter
        col_con = ctk.CTkFrame(frame_opcoes, fg_color='transparent')
        col_con.pack(side='left', padx=(0, 16))
        ctk.CTkRadioButton(
            col_con, text='⬜  Conter', value='conter', variable=self.var_ajuste,
            font=ctk.CTkFont(family='Segoe UI', size=11, weight='bold'),
            text_color='#1565C0', fg_color='#1565C0', hover_color='#42A5F5',
            command=self._notificar_alteracao
        ).pack(anchor='w')
        ctk.CTkLabel(
            col_con, text='Encaixa foto inteira\nAdiciona margens coloridas',
            font=ctk.CTkFont(family='Segoe UI', size=9),
            text_color='#555555', justify='left'
        ).pack(anchor='w', padx=(20, 0))

        # Esticar (desaconselhado)
        col_est = ctk.CTkFrame(frame_opcoes, fg_color='transparent')
        col_est.pack(side='left')
        ctk.CTkRadioButton(
            col_est, text='↔  Esticar', value='esticar', variable=self.var_ajuste,
            font=ctk.CTkFont(family='Segoe UI', size=11),
            text_color='#AAAAAA', fg_color='#CCCCCC', hover_color='#DDDDDD',
            command=self._notificar_alteracao
        ).pack(anchor='w')
        ctk.CTkLabel(
            col_est, text='Distorce a imagem\n(evite para fotos)',
            font=ctk.CTkFont(family='Segoe UI', size=9),
            text_color='#BBBBBB', justify='left'
        ).pack(anchor='w', padx=(20, 0))

        # Cor de fundo (para o modo Conter)
        frame_cor = ctk.CTkFrame(self.frame_ajuste, fg_color='transparent')
        frame_cor.pack(fill='x', padx=10, pady=(2, 10))
        ctk.CTkLabel(
            frame_cor, text='Cor de fundo:',
            font=ctk.CTkFont(family='Segoe UI', size=10),
            text_color='#666666'
        ).pack(side='left', padx=(0, 8))

        self.var_cor_fundo = ctk.StringVar(value='#FFFFFF')
        self._botoes_cor = {}
        for nome_cor, hex_cor, txt_cor in [
            ('Branco', '#FFFFFF', '#333333'),
            ('Preto',  '#000000', '#FFFFFF'),
            ('Cinza',  '#808080', '#FFFFFF'),
        ]:
            btn = ctk.CTkButton(
                frame_cor, text=nome_cor, width=68, height=22,
                corner_radius=4, font=ctk.CTkFont(family='Segoe UI', size=10),
                fg_color=hex_cor, text_color=txt_cor,
                border_width=2, border_color='#42A5F5' if hex_cor == '#FFFFFF' else hex_cor,
                hover_color='#42A5F5',
                command=lambda h=hex_cor: self._selecionar_cor_fundo(h)
            )
            btn.pack(side='left', padx=(0, 4))
            self._botoes_cor[hex_cor] = btn

        self._separador(c)

        # ── Formato de saída ──────────────────────────────────────────────────
        self._secao(c, 'Formato de Saída')
        self.var_formato = ctk.StringVar(value='JPG')
        frame_formatos = ctk.CTkFrame(c, fg_color='transparent')
        frame_formatos.pack(fill='x', padx=16, pady=(0, 8))
        for fmt in ['JPG', 'PNG', 'WEBP']:
            ctk.CTkRadioButton(
                frame_formatos, text=fmt, value=fmt, variable=self.var_formato,
                font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#444444',
                fg_color='#1565C0', hover_color='#42A5F5',
                command=self._notificar_alteracao
            ).pack(side='left', padx=(0, 16))
        self._separador(c)

        # ── Qualidade ─────────────────────────────────────────────────────────
        self._secao(c, 'Qualidade de Compressão')
        frame_qual = ctk.CTkFrame(c, fg_color='transparent')
        frame_qual.pack(fill='x', padx=16, pady=(0, 8))
        self.slider_qualidade = ctk.CTkSlider(
            frame_qual, from_=1, to=100, number_of_steps=99,
            fg_color='#E0E0E0', progress_color='#42A5F5',
            button_color='#1565C0', button_hover_color='#0D47A1',
            command=self._atualizar_label_qualidade
        )
        self.slider_qualidade.set(90)
        self.slider_qualidade.pack(side='left', fill='x', expand=True)
        self.label_qualidade = ctk.CTkLabel(
            frame_qual, text='90%',
            font=ctk.CTkFont(family='Segoe UI', size=12, weight='bold'),
            text_color='#1565C0', width=40
        )
        self.label_qualidade.pack(side='right', padx=(8, 0))
        self._separador(c)

        # ── Renomeação ────────────────────────────────────────────────────────
        self._secao(c, 'Renomeação de Arquivos')
        self.var_renomeacao = ctk.StringVar(value='original')
        frame_rename = ctk.CTkFrame(c, fg_color='transparent')
        frame_rename.pack(fill='x', padx=16, pady=(0, 6))
        ctk.CTkRadioButton(
            frame_rename, text='Manter nome original', value='original',
            variable=self.var_renomeacao,
            font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#444444',
            fg_color='#1565C0', hover_color='#42A5F5',
            command=self._toggle_prefixo
        ).pack(side='left', padx=(0, 16))
        ctk.CTkRadioButton(
            frame_rename, text='Prefixo + sequência', value='prefixo',
            variable=self.var_renomeacao,
            font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#444444',
            fg_color='#1565C0', hover_color='#42A5F5',
            command=self._toggle_prefixo
        ).pack(side='left')

        self.frame_prefixo = ctk.CTkFrame(c, fg_color='transparent')
        self.frame_prefixo.pack(fill='x', padx=16, pady=(0, 8))
        ctk.CTkLabel(self.frame_prefixo, text='Prefixo:', font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#666666').pack(side='left', padx=(0, 8))
        self.entry_prefixo = ctk.CTkEntry(
            self.frame_prefixo, placeholder_text='foto_',
            font=ctk.CTkFont(family='Segoe UI', size=12),
            width=130, height=30, fg_color='#F5F5F5', border_color='#E0E0E0',
            state='disabled'
        )
        self.entry_prefixo.pack(side='left')
        self.entry_prefixo.bind('<KeyRelease>', self._notificar_alteracao)
        ctk.CTkLabel(self.frame_prefixo, text='→ foto_001.jpg', font=ctk.CTkFont(family='Segoe UI', size=10), text_color='#9E9E9E').pack(side='left', padx=(8, 0))
        self._separador(c)

        # ── Pasta de saída ────────────────────────────────────────────────────
        self._secao(c, 'Pasta de Saída')
        frame_saida = ctk.CTkFrame(c, fg_color='transparent')
        frame_saida.pack(fill='x', padx=16, pady=(0, 16))
        self.label_pasta_saida = ctk.CTkLabel(
            frame_saida, text='Mesma pasta das originais',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            text_color='#666666', anchor='w'
        )
        self.label_pasta_saida.pack(side='left', fill='x', expand=True)
        ctk.CTkButton(
            frame_saida, text='Escolher...',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            fg_color='#42A5F5', hover_color='#1565C0',
            width=90, height=30, corner_radius=6,
            command=self._escolher_pasta_saida
        ).pack(side='right')

    # ── Helpers de layout ─────────────────────────────────────────────────────

    def _secao(self, master, titulo):
        ctk.CTkLabel(
            master, text=titulo.upper(),
            font=ctk.CTkFont(family='Segoe UI', size=10, weight='bold'),
            text_color='#9E9E9E'
        ).pack(anchor='w', padx=16, pady=(6, 4))

    def _separador(self, master):
        ctk.CTkFrame(master, height=1, fg_color='#F0F0F0').pack(fill='x', padx=16, pady=6)

    # ── Lógica de interface ───────────────────────────────────────────────────

    def _atualizar_campos_dimensao(self):
        modo = self.var_modo.get()
        self.frame_largura.pack_forget()
        self.frame_altura.pack_forget()
        self.frame_pct.pack_forget()

        if modo == 'fixo':
            self.frame_largura.pack(side='left')
            self.frame_altura.pack(side='left', padx=(12, 0))
            # Mostrar painel de ajuste de proporção
            self.frame_ajuste.pack(fill='x', padx=16, pady=(8, 4))
        else:
            # Esconder painel de ajuste (irrelevante para outros modos)
            self.frame_ajuste.pack_forget()
            if modo == 'largura':
                self.frame_largura.pack(side='left')
            elif modo == 'altura':
                self.frame_altura.pack(side='left')
            elif modo == 'porcentagem':
                self.frame_pct.pack(side='left')

        self._notificar_alteracao()

    def _selecionar_cor_fundo(self, hex_cor):
        self.var_cor_fundo.set(hex_cor)
        # Atualizar borda dos botões para indicar seleção
        for h, btn in self._botoes_cor.items():
            btn.configure(border_color='#42A5F5' if h == hex_cor else h)
        self._notificar_alteracao()

    def _atualizar_label_qualidade(self, valor):
        self.label_qualidade.configure(text=f'{int(valor)}%')
        self._notificar_alteracao()

    def _toggle_prefixo(self):
        estado = 'normal' if self.var_renomeacao.get() == 'prefixo' else 'disabled'
        self.entry_prefixo.configure(state=estado)
        self._notificar_alteracao()

    def _escolher_pasta_saida(self):
        pasta = filedialog.askdirectory(title='Selecionar Pasta de Saída')
        if pasta:
            self.pasta_saida = pasta
            exibicao = pasta if len(pasta) <= 35 else '...' + pasta[-32:]
            self.label_pasta_saida.configure(text=exibicao, text_color='#333333')
            self._notificar_alteracao()

    def _notificar_alteracao(self, event=None):
        if self.callback_config_alterada:
            self.callback_config_alterada(self.obter_configuracao())

    # ── Perfis ────────────────────────────────────────────────────────────────

    def _carregar_perfis(self):
        nomes = self.gerenciador_perfis.obter_nomes()
        self.combo_perfis.configure(values=['Selecionar perfil...'] + nomes)

    def _carregar_perfil_selecionado(self, nome):
        if nome == 'Selecionar perfil...':
            return
        perfil = self.gerenciador_perfis.obter_por_nome(nome)
        if perfil:
            self.aplicar_configuracao(perfil)

    def _salvar_perfil(self):
        dialogo = ctk.CTkInputDialog(text='Nome do perfil:', title='Salvar Perfil')
        nome = dialogo.get_input()
        if not nome or not nome.strip():
            return
        config = self.obter_configuracao()
        config['nome'] = nome.strip()
        if self.gerenciador_perfis.salvar_perfil(config):
            self._carregar_perfis()
            self.combo_perfis.set(nome.strip())
            self._mostrar_toast(f'Perfil "{nome.strip()}" salvo!')

    def _excluir_perfil(self):
        nome = self.combo_perfis.get()
        if nome == 'Selecionar perfil...':
            return
        if self.gerenciador_perfis.excluir_perfil(nome):
            self._carregar_perfis()
            self.combo_perfis.set('Selecionar perfil...')
            self._mostrar_toast(f'Perfil "{nome}" excluído.')

    def _mostrar_toast(self, mensagem):
        toast = ctk.CTkToplevel(self)
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)
        toast.configure(fg_color='#1565C0')
        ctk.CTkLabel(toast, text=mensagem, font=ctk.CTkFont(family='Segoe UI', size=11), text_color='#FFFFFF', padx=16, pady=8).pack()
        toast.update_idletasks()
        x = self.winfo_rootx() + self.winfo_width() - toast.winfo_width() - 20
        y = self.winfo_rooty() + self.winfo_height() - 60
        toast.geometry(f'+{x}+{y}')
        toast.after(2000, toast.destroy)

    # ── Obter / aplicar configuração ──────────────────────────────────────────

    def obter_configuracao(self):
        modo = self.var_modo.get()
        try:    largura = int(self.entry_largura.get() or 0)
        except: largura = 0
        try:    altura = int(self.entry_altura.get() or 0)
        except: altura = 0
        try:    pct = float(self.entry_pct.get() or 100)
        except: pct = 100

        return {
            'modo_redimensionamento': modo,
            'largura':    largura or 1920,
            'altura':     altura  or 1080,
            'porcentagem': pct,
            'modo_ajuste':  self.var_ajuste.get(),
            'cor_fundo':    self.var_cor_fundo.get(),
            'formato_saida':   self.var_formato.get(),
            'qualidade':       int(self.slider_qualidade.get()),
            'modo_renomeacao': self.var_renomeacao.get(),
            'prefixo':    self.entry_prefixo.get() or 'imagem_',
            'pasta_saida': self.pasta_saida
        }

    def aplicar_configuracao(self, config):
        modo = config.get('modo_redimensionamento', 'fixo')
        self.var_modo.set(modo)
        self._atualizar_campos_dimensao()

        self.entry_largura.delete(0, 'end')
        self.entry_largura.insert(0, str(config.get('largura', '')))
        self.entry_altura.delete(0, 'end')
        self.entry_altura.insert(0, str(config.get('altura', '')))
        self.entry_pct.delete(0, 'end')
        self.entry_pct.insert(0, str(config.get('porcentagem', 100)))

        self.var_ajuste.set(config.get('modo_ajuste', 'conter'))
        self._selecionar_cor_fundo(config.get('cor_fundo', '#FFFFFF'))
        self.var_formato.set(config.get('formato_saida', 'JPG'))
        self.slider_qualidade.set(config.get('qualidade', 90))
        self.label_qualidade.configure(text=f"{config.get('qualidade', 90)}%")
        self.var_renomeacao.set(config.get('modo_renomeacao', 'original'))
        self._toggle_prefixo()
        self.entry_prefixo.configure(state='normal')
        self.entry_prefixo.delete(0, 'end')
        self.entry_prefixo.insert(0, config.get('prefixo', 'imagem_'))
        if config.get('modo_renomeacao') != 'prefixo':
            self.entry_prefixo.configure(state='disabled')
        self._notificar_alteracao()

    def obter_pasta_saida(self, pasta_entrada=''):
        if self.pasta_saida:
            return self.pasta_saida
        if pasta_entrada:
            return os.path.join(os.path.dirname(pasta_entrada), 'PixEasy_output')
        return os.path.join(os.path.expanduser('~'), 'Desktop', 'PixEasy_output')
