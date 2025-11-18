import os
from pathlib import Path

import google.generativeai as genai
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = REPO_ROOT / ".env"


def _find_env_file():
    env_override = os.getenv("ROTEIRISTA_ENV_PATH")
    if env_override:
        override_path = Path(env_override).expanduser()
        if override_path.exists():
            return override_path
    if DEFAULT_ENV_PATH.exists():
        return DEFAULT_ENV_PATH
    return None


class GeminiClient:
    def __init__(self):
        self.api_key = None
        self.model = None
        self.api_key_set = False  # Flag para sabermos se a chave foi carregada
        self.preferred_model_override = os.getenv("GEMINI_MODEL") or os.getenv("GEMINI_MODEL_OVERRIDE")
        self.model_preferences = self._build_model_preference_list()
        self.load_from_env()  # Tenta carregar a chave do .env automaticamente

    def _build_model_preference_list(self):
        """
        Retorna a ordem de prefer��o de modelos, priorizando os variantes
        \"robotics\" do Gemini 1.5 que costumam performar melhor para gerar e
        traduzir roteiros completos antes de persistir no banco.
        """
        priority_env = os.getenv("GEMINI_MODEL_PRIORITY")
        if priority_env:
            prefs = [p.strip() for p in priority_env.split(",") if p.strip()]
            if prefs:
                return prefs

        return [
            "gemini-1.5-pro-robotics-latest",
            "gemini-1.5-pro-robotics",
            "gemini-1.5-flash-robotics",
            "gemini-1.5-pro-latest",
            "gemini-1.5-flash-latest",
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-pro-latest",
            "gemini-flash-latest",
            "gemini-pro",
        ]

    def load_from_env(self):
        """Carrega a API key do arquivo .env, se existir."""
        env_path = _find_env_file()
        if env_path:
            load_dotenv(env_path)
        else:
            load_dotenv()
        key = os.getenv("GEMINI_API_KEY")
        if key:
            print("API Key encontrada no .env. Configurando...")
            self.set_api_key(key)
        else:
            print("Nenhuma API Key encontrada no .env.")

    def set_api_key(self, api_key):
        """Configura a API Key para uso e retorna True/False."""
        try:
            genai.configure(api_key=api_key)
            self.api_key = api_key
            # Verifica a chave imediatamente listando modelos
            self.find_best_model()
            self.api_key_set = True  # Sucesso
            return True
        except Exception as e:
            print(f"Erro ao configurar API Key: {e}")
            self.api_key = None
            self.api_key_set = False  # Falha
            return False

    def find_best_model(self):
        """
        Encontra o melhor modelo dispon�vel para gera��o de conte�do.
        """
        if not self.api_key:
            raise ValueError("API Key n�o configurada.")

        available_models = {}
        try:
            for m in genai.list_models():
                model_name_simple = m.name.replace("models/", "")
                available_models[model_name_simple] = m.name
        except Exception as e:
            print(f"\nErro fatal ao *listar* os modelos: {e}")
            print("Isso geralmente indica um problema de API Key inv�lida ou faturamento (billing) desativado.\n")
            raise Exception("Erro ao listar modelos. Verifique a API Key e o faturamento.")

        if not available_models:
            raise Exception("Nenhum modelo retornado pela API. Verifique o faturamento.")

        if self.preferred_model_override:
            override = self.preferred_model_override.strip()
            if override in available_models:
                model_info = genai.get_model(available_models[override])
                if 'generateContent' in model_info.supported_generation_methods:
                    self.model = available_models[override]
                    print(f"--- Modelo definido via override: {self.model} ---")
                    return self.model
                else:
                    print(f"Modelo '{override}' encontrado, mas n�o suporta generateContent.")
            else:
                print(f"Modelo override '{override}' n�o foi retornado pela API.")

        robotics_candidates = [
            name for name in available_models.keys()
            if "robotic" in name.lower()
        ]
        robotics_candidates.sort(key=lambda n: (("1.5" not in n), n))

        preference_order = []

        def append_unique(sequence):
            for item in sequence:
                if item not in preference_order:
                    preference_order.append(item)

        append_unique(robotics_candidates)
        append_unique(self.model_preferences)
        append_unique(sorted(available_models.keys()))

        for model_name in preference_order:
            if model_name in available_models:
                model_info = genai.get_model(available_models[model_name])
                if 'generateContent' in model_info.supported_generation_methods:
                    self.model = available_models[model_name]
                    print(f"--- Modelo selecionado com sucesso: {self.model} ---")
                    return self.model

        print("---------------------------------------------------------")
        print("!!! Falha ao encontrar um modelo compat�vel.")
        raise Exception("Nenhum modelo de gera��o de conte�do foi encontrado.")

    def generate_script(self, topic):
        """
        Gera um novo roteiro completo com base em um tópico.
        Retorna o texto bruto do roteiro gerado.
        """
        if not self.model or not self.api_key_set:
            raise Exception("API Key ou Modelo não estão configurados.")

        # O prompt é crucial para forçar o formato da tabela
        prompt = f"""
        Você é um roteirista especialista em documentários de mistério para o YouTube, focado nos Anunnaki.
        Sua tarefa é gerar um roteiro completo para um vídeo de 10-12 minutos sobre o tópico: "{topic}".

        O roteiro DEVE seguir EXATAMENTE o formato de tabela Markdown abaixo.
        O roteiro DEVE ser dividido em 5 Atos (Gancho, Promessa, Jornada, Clímax, Conclusão).
        A primeira linha da sua resposta DEVE ser o título, formatado como: "Título: [Seu Título Criativo Aqui]"
        Não adicione NENHUMA outra formatação, introdução ou texto antes ou depois do roteiro.

        Formato Obrigatório:
        Título: [Título do Vídeo]
        | Tempo (Aprox.) | Visual (O que mostrar na tela) | Áudio (O que você vai falar) |
        | :--- | :--- | :--- |
        | **ATO 1: O GANCHO** | | |
        | 0:00 - 0:10 | (Descrição do B-roll) | (Texto do áudio...) |
        | ... | ... | ... |
        | **ATO 2: A PROMESSA** | | |
        | ... | ... | ... |
        | **ATO 3: A JORNADA** | | |
        | ... | ... | ... |
        | **ATO 4: O CLÍMAX** | | |
        | ... | ... | ... |
        | **ATO 5: CONCLUSÃO E CTA** | | |
        | ... | ... | ... |
        """

        try:
            model_instance = genai.GenerativeModel(self.model)
            response = model_instance.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"ERRO_API: {str(e)}"

    def translate_text(self, text, source_language="pt-BR", target_language="en-US"):
        """
        Usa o Gemini para traduzir trechos já existentes.
        Retorna apenas o texto traduzido.
        """
        if not self.model or not self.api_key_set:
            raise Exception("API Key ou Modelo não estão configurados para a tradução.")

        prompt = (
            f"Traduza o texto abaixo do idioma {source_language} para {target_language}. "
            "Mantenha o estilo, as quebras de linha e quaisquer marcações existentes. "
            "Retorne somente o texto traduzido, sem explicações extras.\n\n"
            f"Texto original:\n{text}"
        )

        model_instance = genai.GenerativeModel(self.model)
        response = model_instance.generate_content(prompt)

        if hasattr(response, "text") and response.text:
            return response.text.strip()

        raise Exception("A tradução não retornou nenhum conteúdo.")



    def translate_sections(self, sections, source_language="pt-BR", target_language="en-US"):
        """Traduza uma lista de blocos mantendo a divisão original."""
        if not sections:
            return []

        if not self.model or not self.api_key_set:
            raise Exception("API Key ou Modelo não estão configurados para a tradução.")

        markers = [f"<<<BLOCO_{idx:04d}>>>" for idx in range(1, len(sections) + 1)]

        instructions = (
            f"Traduza cada bloco abaixo do idioma {source_language} para {target_language}. "
            "MANTENHA os marcadores exatamente como recebidos (por exemplo, '<<<BLOCO_0001>>>') "
            "e devolva a resposta no mesmo formato: marcador sozinho em uma linha seguido do texto "
            "traduzido correspondente. Não adicione textos extras ou explicações."
        )

        payload = []
        for marker, content in zip(markers, sections):
            bloco = content.strip() if content else ""
            payload.append(f"{marker}\n{bloco}")

        prompt = instructions + "\n\n" + "\n\n".join(payload)

        model_instance = genai.GenerativeModel(self.model)
        response = model_instance.generate_content(prompt)

        if not hasattr(response, "text") or not response.text:
            raise Exception("A tradução não retornou nenhum conteúdo.")

        translated_map = {}
        current_marker = None
        buffer = []
        for raw_line in response.text.splitlines():
            stripped = raw_line.strip()
            if stripped in markers:
                if current_marker is not None:
                    translated_map[current_marker] = "\n".join(buffer).strip()
                current_marker = stripped
                buffer = []
            else:
                buffer.append(raw_line)

        if current_marker is not None:
            translated_map[current_marker] = "\n".join(buffer).strip()

        return [translated_map.get(marker, "") for marker in markers]
