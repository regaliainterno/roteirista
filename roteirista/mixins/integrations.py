import subprocess
import sys
from pathlib import Path

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox

from .. import db_manager


class IntegrationsMixin:
    def pedir_api_key(self):
        """
        Pede ao usuário pela API Key e a valida.
        Esta é a função 'fallback' se o .env falhar.
        """
        dialog = ctk.CTkInputDialog(
            text="Não foi possível encontrar a API Key no .env.\n\nPor favor, insira sua API Key do Google Gemini:",
            title="Configuração da API Key")
        key = dialog.get_input()

        if key:
            if self.ia_client.set_api_key(key):
                # self.ia_client.api_key_set já é True
                CTkMessagebox(title="Sucesso",
                              message=f"API Key configurada! Modelo encontrado: {self.ia_client.model}", icon="check")
                return True
            else:
                CTkMessagebox(title="Erro",
                              message="API Key inválida ou não foi possível encontrar um modelo. Verifique sua chave e conexão.",
                              icon="cancel")
                return False
        return False

    def abrir_janela_gerar_ia(self):
        """Pede o tópico e gera o roteiro."""
        # Se a chave não foi carregada do .env, pede ao usuário
        if not self.ia_client.api_key_set:
            if not self.pedir_api_key():
                return  # Usuário cancelou ou a chave falhou

        # Se a chave foi validada (do .env ou do popup), pede o tópico
        dialog = ctk.CTkInputDialog(text="Digite o tópico para o novo roteiro (Ex: A criação do Adão):",
                                    title="Gerar Roteiro com IA")
        topic = dialog.get_input()

        if not topic:
            return  # Usuário cancelou

        # Mostrar "Loading"
        loading_window = ctk.CTkToplevel(self)
        loading_window.title("Aguarde")
        self._dimensionar_janela(loading_window, preferred_width=420, preferred_height=160, padding=(60, 120))
        loading_window.transient(self)
        loading_window.grab_set()
        loading_window.resizable(False, False)
        ctk.CTkLabel(loading_window, text="🤖 Gerando roteiro com o Gemini...\nIsso pode levar até um minuto.",
                     font=ctk.CTkFont(size=14)).pack(pady=20, padx=20)
        self.update_idletasks()  # Força a janela a aparecer

        # Chamar a API
        try:
            raw_script = self.ia_client.generate_script(topic)

            if raw_script.startswith("ERRO_API:"):
                raise Exception(raw_script)

            # Processar o roteiro
            linhas = raw_script.strip().split('\n')
            if not linhas[0].startswith("Título: "):
                raise Exception("A IA retornou um formato de título inesperado.")

            titulo = linhas[0].replace("Título: ", "").strip()
            conteudo = "\n".join(linhas[1:]).strip()

            # Adicionar ao DB
            if db_manager.adicionar_roteiro(titulo, conteudo):
                loading_window.destroy()  # Fecha o loading
                CTkMessagebox(title="Sucesso", message=f"Roteiro '{titulo}' foi gerado e salvo!", icon="check")
                self.atualizar_listas()
            else:
                loading_window.destroy()  # Fecha o loading
                CTkMessagebox(title="Erro", message="Um roteiro com este título já existe no banco de dados.",
                              icon="warning")

        except Exception as e:
            loading_window.destroy()  # Fecha o loading
            CTkMessagebox(title="Erro de Geração", message=f"Ocorreu um erro ao gerar o roteiro: {e}", icon="cancel")

    def abrir_scrap_imagens(self):
        """Abre a ferramenta externa de scraping de imagens em um novo processo."""
        base_dir = Path(__file__).resolve().parent.parent.parent
        script_path = base_dir / "ScrapImagens" / "main.py"

        if not script_path.exists():
            CTkMessagebox(title="Arquivo não encontrado",
                          message="Não encontrei o script ScrapImagens/main.py nesta pasta.",
                          icon="warning")
            return

        if self.scrap_process and self.scrap_process.poll() is None:
            CTkMessagebox(title="Aplicação já aberta",
                          message="A janela do Scrap Imagens já está em execução.",
                          icon="info")
            return

        try:
            self.scrap_process = subprocess.Popen([sys.executable, str(script_path)],
                                                  cwd=str(script_path.parent))
        except Exception as exc:
            self.scrap_process = None
            CTkMessagebox(title="Erro ao abrir",
                          message=f"Não consegui abrir o Scrap Imagens:\n{exc}",
                          icon="cancel")
