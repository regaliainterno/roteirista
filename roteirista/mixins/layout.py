import customtkinter as ctk


class LayoutMixin:
    def _dimensionar_janela(self, janela, preferred_width, preferred_height,
                             min_width=None, min_height=None, padding=(80, 120)):
        """Centraliza e limita o tamanho das janelas para evitar sobreposições em telas menores."""
        pad_x, pad_y = padding
        janela.update_idletasks()
        screen_w = janela.winfo_screenwidth()
        screen_h = janela.winfo_screenheight()

        max_width = max(400, screen_w - pad_x)
        max_height = max(300, screen_h - pad_y)

        width = min(preferred_width, max_width)
        height = min(preferred_height, max_height)

        if min_width is not None:
            width = max(width, min(min_width, max_width))
        if min_height is not None:
            height = max(height, min(min_height, max_height))

        x = max((screen_w - width) // 2, 0)
        y = max((screen_h - height) // 2, 0)

        janela.geometry(f"{int(width)}x{int(height)}+{x}+{y}")

        if min_width is not None or min_height is not None:
            min_w = int(min(min_width or width, max_width))
            min_h = int(min(min_height or height, max_height))
            janela.minsize(min_w, min_h)

    def _mostrar_teleprompter_hint(self, mensagem):
        if hasattr(self, "teleprompter_hint"):
            self.teleprompter_hint_label.configure(text=mensagem)
            self.teleprompter_hint.lift()
            self.teleprompter_hint.grid()

    def _ocultar_teleprompter_hint(self):
        if hasattr(self, "teleprompter_hint"):
            self.teleprompter_hint.grid_remove()

    def _mostrar_visual_hint(self, mensagem):
        if hasattr(self, "visual_hint"):
            self.visual_hint_label.configure(text=mensagem)
            self.visual_hint.lift()
            self.visual_hint.grid()

    def _ocultar_visual_hint(self):
        if hasattr(self, "visual_hint"):
            self.visual_hint.grid_remove()

    def _set_textbox_audio_state(self, state: str):
        """Atualiza e armazena o estado atual do textbox do teleprompter."""
        self._textbox_audio_state = state
        if hasattr(self, "textbox_audio_pt"):
            self.textbox_audio_pt.configure(state=state)

    def _get_textbox_audio_state(self) -> str:
        """Retorna o estado lógico atual do textbox do teleprompter."""
        return getattr(self, "_textbox_audio_state", "disabled")

    def _atualizar_texto_teleprompter(self, texto):
        """Atualiza o conteúdo do teleprompter preservando o estado atual."""
        estado_atual = self._get_textbox_audio_state()
        self.textbox_audio_pt.configure(state="normal")
        self.textbox_audio_pt.delete("1.0", "end")
        self.textbox_audio_pt.insert("1.0", texto)
        self.textbox_audio_pt.configure(state=estado_atual)

    def _atualizar_texto_teleprompter_en(self, texto):
        """Atualiza o texto da coluna em inglês."""
        if not hasattr(self, "textbox_audio_en"):
            return
        self.textbox_audio_en.configure(state="normal")
        self.textbox_audio_en.delete("1.0", "end")
        self.textbox_audio_en.insert("1.0", texto)
        self.textbox_audio_en.configure(state="disabled")

    def _aplicar_fonte_teleprompter(self):
        """Garante que ambos os textos usem o mesmo tamanho."""
        fonte = ctk.CTkFont(size=self.fonte_teleprompter_size)
        if hasattr(self, "textbox_audio_pt"):
            self.textbox_audio_pt.configure(font=fonte)
        if hasattr(self, "textbox_audio_en"):
            self.textbox_audio_en.configure(font=fonte)

    def _mostrar_status_traducao_ingles(self, mensagem: str):
        """Exibe um aviso temporário na coluna em inglês."""
        self._atualizar_texto_teleprompter_en(mensagem)

    def _on_main_resize(self, event):
        if event.widget is self and hasattr(self, "sidebar"):
            self._aplicar_layout_compacto(event.width < self.compact_threshold)

    def _ajustar_layout_inicial(self):
        self._aplicar_layout_compacto(self.winfo_width() < self.compact_threshold)

    def _aplicar_layout_compacto(self, compacto: bool):
        if not hasattr(self, "sidebar") or not hasattr(self, "main_content"):
            return
        if compacto == self.layout_compacto_ativo:
            return

        if compacto:
            self.sidebar.grid_configure(row=2, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="nsew")
            self.main_content.grid_configure(row=1, column=0, columnspan=2, padx=20, pady=(0, 10), sticky="nsew")
            self.grid_columnconfigure(0, weight=1, minsize=0)
            self.grid_columnconfigure(1, weight=0, minsize=0)
            self.grid_rowconfigure(2, weight=1)
        else:
            self.sidebar.grid_configure(row=1, column=0, columnspan=1, padx=(20, 10), pady=(0, 20), sticky="nsew")
            self.main_content.grid_configure(row=1, column=1, columnspan=1, padx=(10, 20), pady=(0, 20), sticky="nsew")
            self.grid_columnconfigure(0, weight=1, minsize=320)
            self.grid_columnconfigure(1, weight=3, minsize=760)
            self.grid_rowconfigure(2, weight=0)

        self.layout_compacto_ativo = compacto

    def _construir_header(self):
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        self.header_frame.grid_columnconfigure(1, weight=1)
        self.header_frame.grid_columnconfigure(2, weight=0)

        title_container = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        title_container.grid(row=0, column=0, rowspan=2, sticky="w")
        ctk.CTkLabel(title_container,
                     text="Central de Roteiros",
                     font=ctk.CTkFont(size=26, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title_container,
                     text="Pesquise, organize e apresente seus roteiros com clareza.",
                     font=ctk.CTkFont(size=13),
                     text_color="#B3B3B3").pack(anchor="w")

        self.search_entry = ctk.CTkEntry(self.header_frame,
                                         placeholder_text="Buscar por título ou palavra-chave...",
                                         textvariable=self.search_var, height=40)
        self.search_entry.grid(row=0, column=1, padx=20, sticky="ew")

        actions_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        actions_frame.grid(row=0, column=2, rowspan=2, sticky="e")

        self.btn_gerar_ia = ctk.CTkButton(actions_frame, text="🤖 Gerar com IA",
                                          command=self.abrir_janela_gerar_ia,
                                          fg_color=self.title_color, hover_color="#31689D",
                                          height=40, width=160)
        self.btn_gerar_ia.grid(row=0, column=0, padx=5)

        self.btn_adicionar = ctk.CTkButton(actions_frame, text="âž• Adicionar Manual",
                                           command=self.abrir_janela_adicionar,
                                           fg_color=self.secondary_button_fg,
                                           hover_color=self.secondary_button_hover,
                                           text_color=self.secondary_button_text,
                                           height=40, width=160)
        self.btn_adicionar.grid(row=0, column=1, padx=5)
        self.btn_scrap_imagens = ctk.CTkButton(actions_frame, text="Scrap Imagens",
                                               command=self.abrir_scrap_imagens,
                                               fg_color=self.secondary_button_fg,
                                               hover_color=self.secondary_button_hover,
                                               text_color=self.secondary_button_text,
                                               height=40, width=160)
        self.btn_scrap_imagens.grid(row=0, column=2, padx=5)

    def _construir_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, corner_radius=18, fg_color=self.ui_palette["sidebar"])
        self.sidebar.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=(0, 20))
        self.sidebar.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self.sidebar, text="Biblioteca de roteiros",
                     font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=15, pady=(20, 5), sticky="w")
        ctk.CTkLabel(self.sidebar,
                     text="Filtre, selecione e organize o que vai aparecer no teleprompter.",
                     text_color=self.ui_palette["muted_text"],
                     wraplength=260,
                     font=ctk.CTkFont(size=12)).grid(row=1, column=0, padx=15, pady=(0, 10), sticky="w")

        stats_frame = ctk.CTkFrame(self.sidebar, corner_radius=12, fg_color=self.ui_palette["card"])
        stats_frame.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")
        stats_frame.grid_columnconfigure((0, 1), weight=1)

        self.valor_nao_usados = ctk.CTkLabel(stats_frame, text="0", font=ctk.CTkFont(size=32, weight="bold"))
        self.valor_nao_usados.grid(row=0, column=0, pady=(10, 0))
        ctk.CTkLabel(stats_frame, text="Em produção", text_color="#6C757D").grid(row=1, column=0, pady=(0, 10))

        self.valor_usados = ctk.CTkLabel(stats_frame, text="0", font=ctk.CTkFont(size=32, weight="bold"))
        self.valor_usados.grid(row=0, column=1, pady=(10, 0))
        ctk.CTkLabel(stats_frame, text="Finalizados", text_color="#6C757D").grid(row=1, column=1, pady=(0, 10))

        self.lista_tabs = ctk.CTkTabview(self.sidebar, fg_color=self.ui_palette["card"])
        self.lista_tabs.grid(row=3, column=0, sticky="nsew", padx=15, pady=10)
        tab_nao = self.lista_tabs.add("Em produção")
        tab_usado = self.lista_tabs.add("Finalizados")

        self.frame_nao_usados = ctk.CTkScrollableFrame(tab_nao, label_text="")
        self.frame_nao_usados.pack(fill="both", expand=True, padx=5, pady=5)

        self.frame_usados = ctk.CTkScrollableFrame(tab_usado, label_text="")
        self.frame_usados.pack(fill="both", expand=True, padx=5, pady=5)

        self.sidebar_actions = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.sidebar_actions.grid(row=4, column=0, sticky="ew", padx=15, pady=(5, 15))
        self.sidebar_actions.grid_columnconfigure(0, weight=1)

        self.btn_marcar_usado = ctk.CTkButton(self.sidebar_actions, text="✔️ Marcar como usado",
                                              command=self.marcar_como_usado, state="disabled",
                                              fg_color=self.secondary_button_fg,
                                              hover_color=self.secondary_button_hover,
                                              text_color=self.secondary_button_text)

        self.btn_marcar_usado.grid(row=0, column=0, pady=4, sticky="ew")

        self.btn_marcar_nao_usado = ctk.CTkButton(self.sidebar_actions, text="↩️ Retornar para produção",
                                                  command=self.marcar_como_nao_usado, state="disabled",
                                                  fg_color=self.secondary_button_fg,
                                                  hover_color=self.secondary_button_hover,
                                                  text_color=self.secondary_button_text)

        self.btn_marcar_nao_usado.grid(row=1, column=0, pady=4, sticky="ew")

        self.btn_limpar = ctk.CTkButton(self.sidebar_actions, text="🧹 Limpar seleção",
                                        command=self.limpar_selecao, state="disabled",
                                        fg_color=self.secondary_button_fg, hover_color=self.secondary_button_hover,
                                        text_color=self.secondary_button_text)
        self.btn_limpar.grid(row=2, column=0, pady=4, sticky="ew")

        self.btn_excluir = ctk.CTkButton(self.sidebar_actions, text="❌ Excluir roteiro",
                                         command=self.excluir_roteiro, state="disabled",
                                         fg_color="#D9534F", hover_color="#C9302C")
        self.btn_excluir.grid(row=3, column=0, pady=(8, 0), sticky="ew")

    def _construir_main_view(self):
        self.main_content = ctk.CTkFrame(self, corner_radius=18, fg_color=self.ui_palette["card"])
        self.main_content.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=(0, 20))
        self.main_content.grid_columnconfigure(0, weight=3)
        self.main_content.grid_columnconfigure(1, weight=2)
        self.main_content.grid_rowconfigure(2, weight=1)
        self.main_content.grid_rowconfigure(4, weight=0)

        self.roteiro_header = ctk.CTkFrame(self.main_content, fg_color="transparent")
        self.roteiro_header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        self.roteiro_header.grid_columnconfigure(0, weight=1)
        self.roteiro_header.grid_columnconfigure(2, weight=0)

        self.label_roteiro_titulo = ctk.CTkLabel(self.roteiro_header, text="Selecione um roteiro",
                                                 font=ctk.CTkFont(size=20, weight="bold"))
        self.label_roteiro_titulo.grid(row=0, column=0, sticky="w")

        self.lbl_status_badge = ctk.CTkLabel(self.roteiro_header, text="—",
                                             font=ctk.CTkFont(size=15, weight="bold"),
                                             text_color=self.badge_colors["default"])
        self.lbl_status_badge.grid(row=0, column=1, padx=10, sticky="w")

        self.label_cena_atual = ctk.CTkLabel(self.roteiro_header, text="Nenhum roteiro carregado",
                                             font=ctk.CTkFont(size=14))
        self.label_cena_atual.grid(row=1, column=0, sticky="w")

        self.ato_dropdown_var = ctk.StringVar(value=self.atos_do_roteiro[0])
        self.ato_dropdown = ctk.CTkOptionMenu(self.roteiro_header, values=self.atos_do_roteiro,
                                              variable=self.ato_dropdown_var, command=self.pular_para_ato,
                                              state="disabled", width=220)
        self.ato_dropdown.grid(row=0, column=2, rowspan=2, sticky="e")

        self.progress_section = ctk.CTkFrame(self.main_content, fg_color=self.ui_palette["card_alt"])
        self.progress_section.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20)
        self.progress_section.grid_columnconfigure(0, weight=1)

        self.progress_bar = ctk.CTkProgressBar(self.progress_section)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.progress_value_label = ctk.CTkLabel(self.progress_section, text="0% do roteiro",
                                                 font=ctk.CTkFont(size=12))
        self.progress_value_label.grid(row=1, column=0, sticky="w", padx=10, pady=(0, 10))

        self.teleprompter_card = ctk.CTkFrame(self.main_content, corner_radius=16, fg_color=self.ui_palette["card"])
        self.teleprompter_card.grid(row=2, column=0, sticky="nsew", padx=(20, 10), pady=10)
        self.teleprompter_card.grid_rowconfigure(1, weight=1)
        self.teleprompter_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.teleprompter_card, text="Teleprompter",
                     font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))

        self.teleprompter_body = ctk.CTkFrame(self.teleprompter_card, fg_color="transparent")
        self.teleprompter_body.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.teleprompter_body.grid_rowconfigure(0, weight=0)
        self.teleprompter_body.grid_rowconfigure(1, weight=1)
        self.teleprompter_body.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(self.teleprompter_body, text="Português",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        ctk.CTkLabel(self.teleprompter_body, text="English",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=1, sticky="w", pady=(0, 6))

        self.textbox_audio_pt = ctk.CTkTextbox(
            self.teleprompter_body,
            font=ctk.CTkFont(size=self.fonte_teleprompter_size),
            wrap="word")
        self.textbox_audio_pt.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        self.textbox_audio_pt.configure(state="disabled")

        self.textbox_audio_en = ctk.CTkTextbox(
            self.teleprompter_body,
            font=ctk.CTkFont(size=self.fonte_teleprompter_size),
            wrap="word")
        self.textbox_audio_en.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        self.textbox_audio_en.configure(state="disabled")
        self._mostrar_status_traducao_ingles("Selecione um roteiro para ver a tradução.")

        self.teleprompter_hint = ctk.CTkFrame(self.teleprompter_body, corner_radius=14,
                                              fg_color=self.ui_palette["surface_highlight"])
        self.teleprompter_hint.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        hint_inner = ctk.CTkFrame(self.teleprompter_hint, fg_color="transparent")
        hint_inner.pack(expand=True, fill="both", padx=10, pady=10)
        ctk.CTkLabel(hint_inner, text="🧭", font=ctk.CTkFont(size=30)).pack()
        self.teleprompter_hint_label = ctk.CTkLabel(
            hint_inner,
            text="Selecione um roteiro para desbloquear o teleprompter.",
            font=ctk.CTkFont(size=13),
            text_color=self.ui_palette["muted_text"],
            wraplength=420,
            justify="center")
        self.teleprompter_hint_label.pack(pady=(6, 0))

        self.context_card = ctk.CTkFrame(self.main_content, corner_radius=16, fg_color=self.ui_palette["card"])
        self.context_card.grid(row=2, column=1, sticky="nsew", padx=(10, 20), pady=10)
        self.context_card.grid_columnconfigure(0, weight=1)
        self.context_card.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self.context_card, text="Briefing da cena",
                     font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="w",
                                                                    padx=15, pady=(15, 5))
        self.label_tempo_cena = ctk.CTkLabel(self.context_card, text="⏱️ Tempo aproximado: --",
                                             font=ctk.CTkFont(size=13))
        self.label_tempo_cena.grid(row=1, column=0, sticky="w", padx=15)

        ctk.CTkLabel(self.context_card, text="🖼️ Visual sugerido",
                     font=ctk.CTkFont(size=13, weight="bold")).grid(row=2, column=0, sticky="w",
                                                                    padx=15, pady=(10, 0))
        self.visual_body = ctk.CTkFrame(self.context_card, fg_color="transparent")
        self.visual_body.grid(row=3, column=0, padx=15, pady=(5, 15), sticky="nsew")
        self.visual_body.grid_rowconfigure(0, weight=1)
        self.visual_body.grid_columnconfigure(0, weight=1)

        self.textbox_visual_cena = ctk.CTkTextbox(self.visual_body, font=ctk.CTkFont(size=13), wrap="word",
                                                  fg_color=("#F6F6F6", "#111111"))
        self.textbox_visual_cena.grid(row=0, column=0, sticky="nsew")
        self.textbox_visual_cena.configure(state="disabled")

        self.visual_hint = ctk.CTkFrame(self.visual_body, corner_radius=12,
                                        fg_color=self.ui_palette["surface_highlight"])
        self.visual_hint.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        visual_inner = ctk.CTkFrame(self.visual_hint, fg_color="transparent")
        visual_inner.pack(expand=True, fill="both", padx=10, pady=10)
        ctk.CTkLabel(visual_inner, text="💡", font=ctk.CTkFont(size=26)).pack()
        self.visual_hint_label = ctk.CTkLabel(
            visual_inner,
            text="Os detalhes visuais da cena aparecem aqui.",
            wraplength=260,
            justify="center",
            text_color=self.ui_palette["muted_text"],
            font=ctk.CTkFont(size=12))
        self.visual_hint_label.pack(pady=(6, 0))

        self.controls_section = ctk.CTkFrame(self.main_content, corner_radius=14, fg_color=self.ui_palette["card_alt"])
        self.controls_section.grid(row=3, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        self.controls_section.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        self.btn_anterior = ctk.CTkButton(self.controls_section, text="⬅️ Cena anterior",
                                          command=self.ir_para_cena_anterior, state="disabled")
        self.btn_anterior.grid(row=0, column=0, padx=6, pady=12, sticky="ew")

        self.btn_font_decrease = ctk.CTkButton(self.controls_section, text="A-",
                                               command=self.diminuir_fonte, state="disabled", width=60)
        self.btn_font_decrease.grid(row=0, column=1, padx=6, pady=12)

        self.btn_font_increase = ctk.CTkButton(self.controls_section, text="A+",
                                               command=self.aumentar_fonte, state="disabled", width=60)
        self.btn_font_increase.grid(row=0, column=2, padx=6, pady=12)

        self.btn_toggle_lock = ctk.CTkButton(self.controls_section, text="🔓 Editar teleprompter (PT)",
                                              command=self.travar_destravar_edicao, state="disabled")
        self.btn_toggle_lock.grid(row=0, column=3, padx=6, pady=12, sticky="ew")

        self.btn_proximo = ctk.CTkButton(self.controls_section, text="Próxima cena ➡️",
                                         command=self.ir_para_proxima_cena, state="disabled")
        self.btn_proximo.grid(row=0, column=4, padx=6, pady=12, sticky="ew")

        self.quick_tips_card = ctk.CTkFrame(self.main_content, corner_radius=14, fg_color=self.ui_palette["card"])
        self.quick_tips_card.grid(row=4, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        for col in range(3):
            self.quick_tips_card.grid_columnconfigure(col, weight=1)

        dicas = [
            ("🎯", "Selecione um roteiro",
             "Use a biblioteca lateral ou a busca para carregar um roteiro e liberar o teleprompter."),
            ("✨", "Ajuste o texto",
             "Aumente/diminua a fonte e use o bloqueio para editar o texto com segurança."),
            ("🎥", "Planeje a gravação",
             "No painel de contexto estão tempo e visual sugerido para alinhar câmera e ritmo.")
        ]

        for idx, (icon, titulo, descricao) in enumerate(dicas):
            tip = ctk.CTkFrame(self.quick_tips_card, fg_color="transparent")
            tip.grid(row=0, column=idx, sticky="nsew", padx=12, pady=12)
            ctk.CTkLabel(tip, text=icon, font=ctk.CTkFont(size=24)).pack(anchor="w")
            ctk.CTkLabel(tip, text=titulo, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", pady=(4, 0))
            ctk.CTkLabel(tip, text=descricao, wraplength=240, justify="left",
                         text_color=self.ui_palette["muted_text"],
                         font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(4, 0))

        self._mostrar_teleprompter_hint("Selecione um roteiro para desbloquear o teleprompter.")
        self._mostrar_visual_hint("Os detalhes visuais aparecem assim que um roteiro for carregado.")

    def _atualizar_status_badge(self, status):
        texto = "Em produção" if status == 'não usado' else "Finalizado"
        cor = self.badge_colors.get(status, self.badge_colors["default"])
        self.lbl_status_badge.configure(text=texto, text_color=cor)
