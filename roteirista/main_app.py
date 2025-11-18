import customtkinter as ctk

from . import gemini_client
from .mixins.integrations import IntegrationsMixin
from .mixins.layout import LayoutMixin
from .mixins.roteiros import RoteirosMixin
from .mixins.teleprompter import TeleprompterMixin

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class App(IntegrationsMixin, TeleprompterMixin, RoteirosMixin, LayoutMixin, ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Gerenciador de Roteiros 📝 (Com Gemini AI)")
        self._dimensionar_janela(self, preferred_width=1400, preferred_height=860,
                                 min_width=1200, min_height=720)

        # === Variáveis de Estado ===
        self.roteiro_selecionado_id = None
        self.roteiro_selecionado_status = None
        self.roteiro_selecionado_titulo = ""
        self.cenas_do_roteiro = []
        self.atos_do_roteiro = ["Nenhum Ato"]
        self.cena_atual_index = 0
        self.fonte_teleprompter_size = 22
        self._textbox_audio_state = "disabled"
        self._translation_thread = None
        self._translation_cancel_event = None
        self.layout_compacto_ativo = False
        self.compact_threshold = 1180
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.atualizar_listas())
        self.scrap_process = None

        # Instancia o cliente Gemini (que tentará carregar a key do .env)
        self.ia_client = gemini_client.GeminiClient()

        # Cores e atalhos reutilizados
        self.title_color = ("#3A7EBF", "#3A7EBF")
        self.badge_colors = {
            "não usado": "#F5C16C",
            "usado": "#53D8A2",
            "default": "#9E9E9E"
        }
        self.ui_palette = {
            "sidebar": ("#F0F1F5", "#101010"),
            "card": ("white", "#141414"),
            "card_alt": ("#F7F7FA", "#171717"),
            "surface_highlight": ("#E7F1FF", "#111925"),
            "muted_text": ("#6C757D", "#B7B7B7")
        }
        self.secondary_button_fg = ("#E5E9F4", "#2A2A2A")
        self.secondary_button_hover = ("#D8DEEB", "#404040")
        self.secondary_button_text = ("#1F1F1F", "#F6F7FB")

        self.grid_columnconfigure(0, weight=1, minsize=320)
        self.grid_columnconfigure(1, weight=3, minsize=760)
        self.grid_rowconfigure(1, weight=1)

        self.botoes_lista = {}

        self._construir_header()
        self._construir_sidebar()
        self._construir_main_view()

        self.atualizar_listas()
        self.bind("<Configure>", self._on_main_resize)
        self.after(250, self._ajustar_layout_inicial)
