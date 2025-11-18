import customtkinter as ctk
from CTkMessagebox import CTkMessagebox

from .. import db_manager


class RoteirosMixin:
    def atualizar_listas(self):
        """Limpa e recarrega ambas as listas de roteiros do banco de dados."""
        filtro = self.search_var.get().strip().lower()

        for frame in (self.frame_nao_usados, self.frame_usados):
            for widget in frame.winfo_children():
                widget.destroy()

        self.botoes_lista.clear()

        lista_nao_usados = db_manager.get_roteiros_por_status('não usado')
        self.valor_nao_usados.configure(text=str(len(lista_nao_usados)))
        self._popular_lista(self.frame_nao_usados, lista_nao_usados, 'não usado', filtro)

        lista_usados = db_manager.get_roteiros_por_status('usado')
        self.valor_usados.configure(text=str(len(lista_usados)))
        self._popular_lista(self.frame_usados, lista_usados, 'usado', filtro)

        if self.roteiro_selecionado_id in self.botoes_lista:
            self.botoes_lista[self.roteiro_selecionado_id].configure(
                fg_color=self.title_color, text_color="white", border_color=self.title_color)

    def _popular_lista(self, frame, roteiros, status, filtro):
        encontrou = False
        for roteiro_id, titulo in roteiros:
            if filtro and filtro not in titulo.lower():
                continue
            encontrou = True
            btn = ctk.CTkButton(frame, text=titulo, anchor="w", fg_color="transparent",
                                text_color=("gray10", "gray90"), border_width=1,
                                border_color=("gray85", "#2B2B2B"), hover_color=("gray90", "#1F1F1F"),
                                command=lambda r_id=roteiro_id, r_status=status, r_title=titulo: self.selecionar_roteiro(
                                    r_id, r_status, r_title))
            btn.pack(fill="x", pady=3, padx=5)
            self.botoes_lista[roteiro_id] = btn

        if not encontrou:
            ctk.CTkLabel(frame, text="Nenhum roteiro encontrado.", text_color="#7A7A7A").pack(pady=10)

    def selecionar_roteiro(self, roteiro_id, status, titulo=None):
        """Chamado quando um roteiro é clicado na lista."""
        self.roteiro_selecionado_id = roteiro_id
        self.roteiro_selecionado_status = status
        self.roteiro_selecionado_titulo = titulo or db_manager.get_roteiro_titulo(roteiro_id)
        self.label_roteiro_titulo.configure(text=self.roteiro_selecionado_titulo or "Roteiro selecionado")
        self._atualizar_status_badge(status)
        self.btn_limpar.configure(state="normal")
        self._cancelar_traducao_em_andamento()

        roteiro_completo = db_manager.get_roteiro_completo(roteiro_id)
        self.cenas_do_roteiro, self.atos_do_roteiro = self.parse_roteiro_em_cenas(roteiro_completo)
        self.cena_atual_index = 0

        self.fonte_teleprompter_size = 22
        self._aplicar_fonte_teleprompter()

        # Atualizar o dropdown de Atos
        self.ato_dropdown.configure(values=self.atos_do_roteiro, state="normal")
        self.ato_dropdown_var.set(self.atos_do_roteiro[0])

        if self.cenas_do_roteiro:
            self._disparar_traducao_completa()
            self.exibir_cena_atual()
            self.btn_font_decrease.configure(state="normal")
            self.btn_font_increase.configure(state="normal")
        else:
            self.limpar_teleprompter("Erro: Roteiro vazio ou em formato inválido.", reset_header=False)

        for btn in self.botoes_lista.values():
            btn.configure(fg_color="transparent", border_color=("gray85", "#2B2B2B"),
                          text_color=("gray10", "gray90"))
        if roteiro_id in self.botoes_lista:
            self.botoes_lista[roteiro_id].configure(fg_color=self.title_color, border_color=self.title_color,
                                                    text_color="white")

        self.btn_excluir.configure(state="normal")
        if status == 'não usado':
            self.btn_marcar_usado.configure(state="normal")
            self.btn_marcar_nao_usado.configure(state="disabled")
        else:
            self.btn_marcar_usado.configure(state="disabled")
            self.btn_marcar_nao_usado.configure(state="normal")

    def limpar_teleprompter(self, mensagem="Selecione um Roteiro...", reset_header=True):
        """Limpa o painel do teleprompter para um estado inicial."""
        self._cancelar_traducao_em_andamento()
        self.cenas_do_roteiro = []
        self.atos_do_roteiro = ["Nenhum Ato"]
        self.cena_atual_index = 0

        self.label_cena_atual.configure(text=mensagem)
        self.textbox_audio_pt.configure(state="normal")
        self.textbox_audio_pt.delete("1.0", "end")
        self._set_textbox_audio_state("disabled")
        self.label_tempo_cena.configure(text="⏱️ Tempo aproximado: --")
        self.textbox_visual_cena.configure(state="normal")
        self.textbox_visual_cena.delete("1.0", "end")
        self.textbox_visual_cena.configure(state="disabled")
        self._mostrar_teleprompter_hint(mensagem)
        self._mostrar_visual_hint("Os detalhes visuais aparecem assim que um roteiro for carregado.")
        self._mostrar_status_traducao_ingles("Tradução aparecerá aqui.")

        if reset_header:
            self.label_roteiro_titulo.configure(text="Selecione um roteiro")
            self.lbl_status_badge.configure(text="—", text_color=self.badge_colors["default"])
            self.roteiro_selecionado_titulo = ""

        self.progress_bar.set(0)
        self.progress_value_label.configure(text="0% do roteiro")

        # Desabilitar controles
        self.btn_anterior.configure(state="disabled")
        self.btn_proximo.configure(state="disabled")
        self.btn_font_decrease.configure(state="disabled")
        self.btn_font_increase.configure(state="disabled")
        self.btn_toggle_lock.configure(text="🔓 Editar teleprompter (PT)", state="disabled")
        self.ato_dropdown.configure(values=self.atos_do_roteiro, state="disabled")
        self.ato_dropdown_var.set(self.atos_do_roteiro[0])

    def limpar_selecao(self):
        """Limpa a seleção atual e reseta a interface."""
        self.roteiro_selecionado_id = None
        self.roteiro_selecionado_status = None

        self.limpar_teleprompter()

        self.btn_marcar_usado.configure(state="disabled")
        self.btn_marcar_nao_usado.configure(state="disabled")
        self.btn_excluir.configure(state="disabled")
        self.btn_limpar.configure(state="disabled")

        self.atualizar_listas()

    def marcar_como_usado(self):
        if self.roteiro_selecionado_id:
            db_manager.atualizar_status(self.roteiro_selecionado_id, 'usado')
            self.limpar_selecao()

    def marcar_como_nao_usado(self):
        if self.roteiro_selecionado_id:
            db_manager.atualizar_status(self.roteiro_selecionado_id, 'não usado')
            self.limpar_selecao()

    def excluir_roteiro(self):
        if self.roteiro_selecionado_id:
            msg = CTkMessagebox(title="Excluir Roteiro?",
                                message="Tem certeza que deseja excluir este roteiro permanentemente? Esta ação não pode ser desfeita.",
                                icon="warning", option_1="Cancelar", option_2="Excluir")

            if msg.get() == "Excluir":
                db_manager.excluir_roteiro(self.roteiro_selecionado_id)
                self.limpar_selecao()

    def abrir_janela_adicionar(self):
        """Abre uma nova janela (Toplevel) para adicionar um roteiro manually."""
        janela_adicionar = ctk.CTkToplevel(self)
        janela_adicionar.title("Adicionar Novo Roteiro Manual")
        self._dimensionar_janela(janela_adicionar, preferred_width=820, preferred_height=640,
                                 min_width=640, min_height=520)
        janela_adicionar.transient(self)
        janela_adicionar.grab_set()

        janela_adicionar.grid_columnconfigure(0, weight=1)
        janela_adicionar.grid_rowconfigure(3, weight=1)

        label_titulo = ctk.CTkLabel(janela_adicionar, text="Título do Roteiro:")
        label_titulo.grid(row=0, column=0, padx=10, pady=5, sticky="w")

        entry_titulo = ctk.CTkEntry(janela_adicionar)
        entry_titulo.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        label_conteudo = ctk.CTkLabel(janela_adicionar,
                                      text="Roteiro Completo (Cole o roteiro com formato de tabela aqui):")
        label_conteudo.grid(row=2, column=0, padx=10, pady=(10, 0), sticky="w")

        text_roteiro = ctk.CTkTextbox(janela_adicionar, height=420)
        text_roteiro.grid(row=3, column=0, padx=10, pady=5, sticky="nsew")
        text_roteiro.insert("1.0",
                            "Título: [Cole o título aqui, mas ele será pego do campo acima]\n| Tempo (Aprox.) | Visual (O que mostrar na tela) | Áudio (O que você vai falar) |\n| :--- | :--- | :--- |\n| **ATO 1: NOME DO ATO** | | |\n| 0:00 - 0:10 | (Música dramática...) | (VOZ SÉRIA...) |\n")

        def salvar_novo_roteiro():
            titulo = entry_titulo.get()
            roteiro_completo = text_roteiro.get("1.0", "end")

            if not titulo or not roteiro_completo.strip():
                CTkMessagebox(title="Erro", message="Por favor, preencha o título e o roteiro.", icon="warning")
                return

            # Remove a linha "Título:" do roteiro se ela existir, pois o título vem do campo de entrada
            primeira_linha = roteiro_completo.split('\n')[0]
            if primeira_linha.startswith("Título:"):
                roteiro_completo = "\n".join(roteiro_completo.split('\n')[1:])

            try:
                salvo = db_manager.adicionar_roteiro(titulo, roteiro_completo)
            except Exception as exc:
                CTkMessagebox(title="Erro", message=f"Falha ao salvar o roteiro: {exc}", icon="cancel")
                return

            if salvo:
                janela_adicionar.destroy()
                self.atualizar_listas()
            else:
                CTkMessagebox(title="Erro", message="Um roteiro com este título já existe no banco de dados.",
                              icon="warning")

        btn_salvar = ctk.CTkButton(janela_adicionar, text="Salvar Roteiro", command=salvar_novo_roteiro)
        btn_salvar.grid(row=4, column=0, padx=10, pady=10, sticky="ew")
