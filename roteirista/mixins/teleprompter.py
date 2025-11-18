import threading

from CTkMessagebox import CTkMessagebox


class TeleprompterMixin:
    def _cancelar_traducao_em_andamento(self):
        """Interrompe qualquer thread de tradução ativa."""
        if self._translation_cancel_event:
            self._translation_cancel_event.set()
        self._translation_cancel_event = None
        self._translation_thread = None

    def _disparar_traducao_completa(self):
        """Traduz todas as cenas assim que um roteiro é selecionado."""
        if not self.cenas_do_roteiro:
            return

        self._cancelar_traducao_em_andamento()

        for cena in self.cenas_do_roteiro:
            cena['audio_en'] = None
            cena['audio_en_status'] = "pending"

        if not self.ia_client.api_key_set and not self.pedir_api_key():
            for cena in self.cenas_do_roteiro:
                cena['audio_en_status'] = "error"
            self._mostrar_status_traducao_ingles("Configure a API Key do Gemini para ver o texto em inglês.")
            return

        self._mostrar_status_traducao_ingles("Traduzindo o roteiro completo para inglês...")
        cancel_event = threading.Event()
        self._translation_cancel_event = cancel_event
        self._translation_thread = threading.Thread(
            target=self._traduzir_roteiro_worker,
            args=(cancel_event,),
            daemon=True)
        self._translation_thread.start()


    def _traduzir_roteiro_worker(self, cancel_event: threading.Event | None):
        """Thread que solicita a tradução completa de todas as cenas em uma única chamada."""
        blocos = [cena.get('audio', '') for cena in self.cenas_do_roteiro]

        try:
            traduções = self.ia_client.translate_sections(blocos)
        except Exception as exc:
            for cena in self.cenas_do_roteiro:
                cena['audio_en'] = None
                cena['audio_en_status'] = "error"
            self.after(0, lambda msg=str(exc): self._notificar_erro_traducao(msg))
            return

        if cancel_event and cancel_event.is_set():
            return

        if len(traduções) != len(self.cenas_do_roteiro):
            for cena in self.cenas_do_roteiro:
                cena['audio_en'] = None
                cena['audio_en_status'] = "error"
            self.after(0, lambda: self._notificar_erro_traducao("Quantidade de blocos traduzidos não corresponde ao roteiro."))
            return

        for cena, tradução in zip(self.cenas_do_roteiro, traduções):
            cena['audio_en'] = (tradução or "").strip()
            cena['audio_en_status'] = "done"

        self.after(0, self._finalizar_traducao_roteiro)

    def _atualizar_cena_traduzida(self, cena):
        """Re-renderiza o painel em inglês caso a cena traduzida esteja ativa."""
        if not self.cenas_do_roteiro:
            return
        if cena is self.cenas_do_roteiro[self.cena_atual_index]:
            self._atualizar_texto_teleprompter_en(cena.get('audio_en', ''))

    def _finalizar_traducao_roteiro(self):
        """Chamada quando todas as cenas foram traduzidas."""
        self._translation_thread = None
        self._translation_cancel_event = None
        if self.cenas_do_roteiro:
            cena = self.cenas_do_roteiro[self.cena_atual_index]
            texto = cena.get('audio_en', '')
            if texto:
                self._atualizar_texto_teleprompter_en(texto)
            else:
                self._mostrar_status_traducao_ingles("Roteiro traduzido.")

    def _notificar_erro_traducao(self, mensagem: str):
        CTkMessagebox(
            title="Erro ao traduzir",
            message=f"Não foi possível traduzir o teleprompter.\nDetalhes: {mensagem}",
            icon="warning")
        self._mostrar_status_traducao_ingles("Tradução indisponível no momento.")

    def _retraduzir_cena(self, cena):
        """Traduz novamente uma cena após edição."""
        if not self.ia_client.api_key_set:
            return

        cena['audio_en'] = None
        cena['audio_en_status'] = "translating"
        self._mostrar_status_traducao_ingles("Gerando tradução atualizada...")

        def worker():
            try:
                traducao = self._traduzir_audio_para_ingles(cena.get('audio', ''))
            except Exception as exc:
                cena['audio_en'] = None
                cena['audio_en_status'] = "error"
                self.after(0, lambda msg=str(exc): self._notificar_erro_traducao(msg))
                return

            cena['audio_en'] = traducao or ""
            cena['audio_en_status'] = "done"
            self.after(0, lambda c=cena: self._atualizar_cena_traduzida(c))

        threading.Thread(target=worker, daemon=True).start()

    def parse_roteiro_em_cenas(self, roteiro_completo):
        """Processa o texto da tabela em uma lista de 'cenas' e 'atos'."""
        lista_de_cenas = []
        lista_de_atos = []
        current_ato = "INTRODUÇÃO"  # Padrão

        linhas = roteiro_completo.strip().split('\n')

        for linha in linhas:
            linha = linha.strip()
            if not linha.startswith('|') or linha.startswith('| :---') or "Tempo (Aprox.)" in linha:
                continue

            partes = [p.strip() for p in linha.split('|')]

            if len(partes) < 5:
                continue

            # Detecta Títulos de Seção (ex: | **ATO 1: O GANCHO** | | |)
            if partes[1].startswith('**ATO'):
                current_ato = partes[1].replace('**', '').strip()
                if current_ato not in lista_de_atos:
                    lista_de_atos.append(current_ato)
                continue  # Esta linha é um título, não uma cena

            tempo = partes[1]
            visual = partes[2]
            audio = partes[3]

            # Só adiciona se houver conteúdo
            if tempo or visual or audio:
                cena = {
                    "ato": current_ato,
                    "tempo": tempo,
                    "visual": visual,
                    "audio": audio,
                    "audio_en": None,
                    "audio_en_status": "pending"
                }
                lista_de_cenas.append(cena)

        if not lista_de_atos:  # Se nenhum ATO foi encontrado
            lista_de_atos = ["Roteiro"]

        return lista_de_cenas, lista_de_atos

    def _traduzir_audio_para_ingles(self, texto_original: str) -> str | None:
        """Traduz o texto do teleprompter para inglês utilizando o Gemini."""
        if not texto_original.strip():
            return ""

        if not self.ia_client.api_key_set:
            raise RuntimeError("API Key do Gemini não configurada para tradução.")

        traducoes = self.ia_client.translate_sections([texto_original], source_language="pt-BR", target_language="en-US")
        return traducoes[0] if traducoes else ""

    def _obter_texto_ingles_para_exibicao(self, cena):
        """Retorna o texto (ou status) correspondente à coluna em inglês."""
        status = cena.get('audio_en_status', 'pending')
        if status == "done" and cena.get('audio_en'):
            return cena['audio_en']
        if status == "error":
            return "Tradução indisponível para esta cena."
        if status == "translating":
            return "Traduzindo roteiro para inglês..."
        if status == "pending":
            return "Preparando tradução para inglês..."
        return ""

    def exibir_cena_atual(self):
        """Atualiza a UI do teleprompter com a cena atual."""
        if not self.cenas_do_roteiro:
            return

        cena = self.cenas_do_roteiro[self.cena_atual_index]
        total_cenas = len(self.cenas_do_roteiro)

        # 1. Atualiza o Título da Cena
        self.label_cena_atual.configure(text=f"Cena {self.cena_atual_index + 1} de {total_cenas}")

        # 2. Atualiza o Dropdown de Ato (sem disparar o 'command')
        self.ato_dropdown_var.set(cena['ato'])

        # 3. Atualiza o Teleprompter (Áudio)
        texto_audio = cena.get('audio', '')
        self._atualizar_texto_teleprompter(texto_audio)
        self._set_textbox_audio_state("disabled")  # Trava por padrão
        self._ocultar_teleprompter_hint()

        texto_ingles = self._obter_texto_ingles_para_exibicao(cena)
        self._atualizar_texto_teleprompter_en(texto_ingles)

        # 4. Atualiza o Contexto (Tempo e Visual)
        tempo_texto = cena['tempo'] if cena['tempo'] else "--"
        self.label_tempo_cena.configure(text=f"⏱️ Tempo aproximado: {tempo_texto}")

        self.textbox_visual_cena.configure(state="normal")
        self.textbox_visual_cena.delete("1.0", "end")
        self.textbox_visual_cena.insert("1.0", cena['visual'])
        self.textbox_visual_cena.configure(state="disabled")
        self._ocultar_visual_hint()

        # 5. Atualiza estado dos botões de navegação
        self.btn_anterior.configure(state="normal" if self.cena_atual_index > 0 else "disabled")
        self.btn_proximo.configure(state="normal" if self.cena_atual_index < total_cenas - 1 else "disabled")

        progresso = (self.cena_atual_index + 1) / total_cenas if total_cenas else 0
        self.progress_bar.set(progresso)
        self.progress_value_label.configure(text=f"{int(progresso * 100)}% do roteiro")

        # 6. Reseta o botão de "Lock"
        self.btn_toggle_lock.configure(text="🔒 Bloquear edição (PT)", state="normal")

    def ir_para_proxima_cena(self):
        if self.cena_atual_index < len(self.cenas_do_roteiro) - 1:
            self.cena_atual_index += 1
            self.exibir_cena_atual()

    def ir_para_cena_anterior(self):
        if self.cena_atual_index > 0:
            self.cena_atual_index -= 1
            self.exibir_cena_atual()

    def pular_para_ato(self, ato_selecionado: str):
        """Encontra a primeira cena que corresponde ao Ato e pula para ela."""
        for i, cena in enumerate(self.cenas_do_roteiro):
            if cena['ato'] == ato_selecionado:
                self.cena_atual_index = i
                self.exibir_cena_atual()
                return  # Para na primeira cena encontrada

    def aumentar_fonte(self):
        self.fonte_teleprompter_size += 2
        self._aplicar_fonte_teleprompter()

    def diminuir_fonte(self):
        if self.fonte_teleprompter_size > 12:  # Limite mínimo
            self.fonte_teleprompter_size -= 2
            self._aplicar_fonte_teleprompter()

    def travar_destravar_edicao(self):
        """Alterna o estado de edição da caixa de áudio."""
        if self._get_textbox_audio_state() == "disabled":
            self._set_textbox_audio_state("normal")
            self.btn_toggle_lock.configure(text="🔒 Bloquear edição (PT)")
            self.textbox_audio_pt.focus()  # Foca na caixa de texto
        else:
            self._set_textbox_audio_state("disabled")
            self.btn_toggle_lock.configure(text="🔓 Editar teleprompter (PT)")
            # Salvar a edição (opcional, mas bom)
            if self.cenas_do_roteiro:
                cena_atual = self.cenas_do_roteiro[self.cena_atual_index]
                texto_editado = self.textbox_audio_pt.get("1.0", "end-1c")
                cena_atual['audio'] = texto_editado
                cena_atual['audio_en'] = None
                cena_atual['audio_en_status'] = "pending"
                self._retraduzir_cena(cena_atual)
