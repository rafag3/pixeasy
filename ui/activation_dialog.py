# ui/activation_dialog.py
# Janela de ativação do PixEasy Pro
# Abre quando o usuário clica em "Ativar Pro" na topbar

import customtkinter as ctk
from core.license import validar_chave, salvar_licenca, formatar_chave, carregar_licenca


class DialogAtivacao(ctk.CTkToplevel):
    """
    Janela modal de ativação do PixEasy Pro.
    Após ativação bem-sucedida, chama callback_ativado() para
    atualizar a UI da janela principal sem reiniciar o app.
    """

    def __init__(self, master, callback_ativado=None):
        super().__init__(master)

        self.callback_ativado = callback_ativado
        self.ativado = False

        self.title('Ativar PixEasy Pro')
        self.geometry('480x340')
        self.resizable(False, False)
        self.grab_set()   # Modal — bloqueia a janela principal
        self.focus()

        # Centralizar em relação à janela principal
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width()  // 2) - 240
        y = master.winfo_rooty() + (master.winfo_height() // 2) - 170
        self.geometry(f'+{x}+{y}')

        self._construir()

    def _construir(self):
        # ── Cabeçalho azul ───────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color='#1565C0', corner_radius=0, height=80)
        header.pack(fill='x')
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text='⚡ Ativar PixEasy Pro',
            font=ctk.CTkFont(family='Segoe UI', size=18, weight='bold'),
            text_color='#FFFFFF'
        ).pack(pady=(16, 2))

        ctk.CTkLabel(
            header,
            text='Desbloqueie imagens ilimitadas e todos os recursos',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            text_color='#90CAF9'
        ).pack()

        # ── Corpo ─────────────────────────────────────────────────────────────
        corpo = ctk.CTkFrame(self, fg_color='#FFFFFF', corner_radius=0)
        corpo.pack(fill='both', expand=True)

        ctk.CTkLabel(
            corpo,
            text='Cole sua chave de licença abaixo:',
            font=ctk.CTkFont(family='Segoe UI', size=12),
            text_color='#444444'
        ).pack(anchor='w', padx=28, pady=(22, 6))

        # Campo de entrada da chave
        self.entry_chave = ctk.CTkEntry(
            corpo,
            placeholder_text='PIXEASY-XXXX-XXXX-XXXX-XXXX',
            font=ctk.CTkFont(family='Consolas', size=14),
            height=44,
            fg_color='#F5F5F5',
            border_color='#E0E0E0',
            border_width=2,
            corner_radius=8
        )
        self.entry_chave.pack(fill='x', padx=28, pady=(0, 8))
        self.entry_chave.bind('<KeyRelease>', self._ao_digitar)
        self.entry_chave.bind('<Return>', lambda e: self._ativar())

        # Mensagem de status (erro/sucesso)
        self.label_status = ctk.CTkLabel(
            corpo,
            text='',
            font=ctk.CTkFont(family='Segoe UI', size=11),
            text_color='#E53935',
            height=20
        )
        self.label_status.pack(anchor='w', padx=28)

        # Botão Ativar
        self.btn_ativar = ctk.CTkButton(
            corpo,
            text='Ativar Agora',
            font=ctk.CTkFont(family='Segoe UI', size=13, weight='bold'),
            fg_color='#1565C0',
            hover_color='#0D47A1',
            corner_radius=8,
            height=42,
            command=self._ativar,
            state='disabled'
        )
        self.btn_ativar.pack(fill='x', padx=28, pady=(8, 0))

        # Links auxiliares
        frame_links = ctk.CTkFrame(corpo, fg_color='transparent')
        frame_links.pack(fill='x', padx=28, pady=(12, 0))

        ctk.CTkLabel(
            frame_links,
            text='Não tem uma chave ainda?',
            font=ctk.CTkFont(family='Segoe UI', size=10),
            text_color='#999999'
        ).pack(side='left')

        ctk.CTkButton(
            frame_links,
            text='Comprar PixEasy Pro →',
            font=ctk.CTkFont(family='Segoe UI', size=10, weight='bold'),
            fg_color='transparent',
            text_color='#1565C0',
            hover_color='#E3F2FD',
            height=20,
            corner_radius=4,
            command=self._abrir_compra
        ).pack(side='left', padx=(4, 0))

        # Focar no campo ao abrir
        self.after(100, self.entry_chave.focus)

    def _ao_digitar(self, event=None):
        """Formata a chave enquanto digita e habilita o botão quando completa."""
        texto = self.entry_chave.get().upper().replace(' ', '')

        # Limpar status enquanto digita
        self.label_status.configure(text='')
        self.entry_chave.configure(border_color='#E0E0E0')

        # Habilitar botão apenas quando a chave parece completa (29 chars com prefixo)
        chave_limpa = texto.replace('-', '').replace('PIXEASY', '')
        if len(chave_limpa) >= 16:
            self.btn_ativar.configure(state='normal')
        else:
            self.btn_ativar.configure(state='disabled')

    def _ativar(self):
        """Valida e salva a chave inserida."""
        chave = self.entry_chave.get().strip()

        if not chave:
            self._mostrar_erro('Por favor, insira sua chave de licença.')
            return

        # Formatar para o padrão esperado
        chave_formatada = formatar_chave(chave)

        if not validar_chave(chave_formatada):
            self._mostrar_erro('Chave inválida. Verifique se digitou corretamente.')
            self.entry_chave.configure(border_color='#E53935')
            return

        # Chave válida — salvar
        if salvar_licenca(chave_formatada):
            self._mostrar_sucesso(chave_formatada)
        else:
            self._mostrar_erro('Erro ao salvar licença. Verifique as permissões da pasta.')

    def _mostrar_erro(self, mensagem: str):
        self.label_status.configure(text=f'✗  {mensagem}', text_color='#E53935')

    def _mostrar_sucesso(self, chave: str):
        """Exibe confirmação e notifica a janela principal."""
        self.ativado = True

        # Limpar o campo e mostrar sucesso
        self.entry_chave.configure(border_color='#43A047', state='disabled')
        self.btn_ativar.configure(
            text='✓  Pro Ativado com Sucesso!',
            fg_color='#2E7D32',
            hover_color='#2E7D32',
            state='disabled'
        )
        self.label_status.configure(
            text=f'Bem-vindo ao PixEasy Pro! Aproveite todos os recursos.',
            text_color='#2E7D32'
        )

        # Notificar a janela principal para atualizar a UI
        if self.callback_ativado:
            self.after(1200, self.callback_ativado)

        # Fechar o dialog após 2 segundos
        self.after(2000, self.destroy)

    def _abrir_compra(self):
        """Abre o link de compra no navegador."""
        import webbrowser
        # Trocar pela URL real da sua página de vendas (Gumroad, Hotmart, etc.)
        webbrowser.open('https://seusite.com/pixeasy-pro')


class DialogInfoLicenca(ctk.CTkToplevel):
    """
    Mostra as informações da licença ativa (data de ativação, chave).
    Abre quando o usuário clica no badge PRO na topbar.
    """

    def __init__(self, master):
        super().__init__(master)

        self.title('Sua Licença PixEasy Pro')
        self.geometry('400x240')
        self.resizable(False, False)
        self.grab_set()
        self.focus()

        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width()  // 2) - 200
        y = master.winfo_rooty() + (master.winfo_height() // 2) - 120
        self.geometry(f'+{x}+{y}')

        self._construir()

    def _construir(self):
        licenca = carregar_licenca()

        ctk.CTkLabel(
            self,
            text='⚡ PixEasy Pro — Licença Ativa',
            font=ctk.CTkFont(family='Segoe UI', size=14, weight='bold'),
            text_color='#1565C0'
        ).pack(pady=(24, 16))

        frame_info = ctk.CTkFrame(self, fg_color='#F0F7FF', corner_radius=8)
        frame_info.pack(fill='x', padx=24, pady=(0, 16))

        for label, valor in [
            ('Status', '✓  Ativo'),
            ('Chave', licenca.get('chave', '—')),
            ('Ativado em', licenca.get('data_ativacao', '—')),
        ]:
            linha = ctk.CTkFrame(frame_info, fg_color='transparent')
            linha.pack(fill='x', padx=14, pady=4)
            ctk.CTkLabel(
                linha,
                text=label + ':',
                font=ctk.CTkFont(family='Segoe UI', size=11),
                text_color='#666666',
                width=80,
                anchor='w'
            ).pack(side='left')
            ctk.CTkLabel(
                linha,
                text=valor,
                font=ctk.CTkFont(family='Consolas' if label == 'Chave' else 'Segoe UI', size=11),
                text_color='#2E7D32' if label == 'Status' else '#333333',
                anchor='w'
            ).pack(side='left')

        ctk.CTkButton(
            self,
            text='Fechar',
            font=ctk.CTkFont(family='Segoe UI', size=12),
            fg_color='#1565C0',
            hover_color='#0D47A1',
            corner_radius=8,
            height=36,
            width=120,
            command=self.destroy
        ).pack(pady=(0, 20))
