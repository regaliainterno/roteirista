# Roteirista

Roteirista é a base da interface que gera e organiza roteiros alimentados pela Gemini AI (e um banco SQLite local). Essa pasta agora está estruturada como um pacote (`roteirista`) para facilitar testes, distribuição e execução via `python -m roteirista`.

## Visão geral
- `app.py` continua sendo o ponto de entrada de conveniência.
- O pacote `roteirista` reúne a aplicação principal, o cliente Gemini, o gerenciador de banco de dados e as misturas de UI.
- Um `ScrapImagens` auxiliar permanece separado e pode ser executado independentemente quando necessário.

## Início rápido
1. Crie/ative um virtualenv (por exemplo `python -m venv .venv`) e ative-o.
2. Instale as dependências:
   ```sh
   python -m pip install -r requirements.txt
   ```
3. Configure a chave do Gemini em um arquivo `.env` no diretório raiz com `GEMINI_API_KEY=...`.
4. Execute a interface:
   - `python app.py` ou
   - `python -m roteirista`

### Variáveis de ambiente opcionais
- `ROTEIRISTA_STORAGE_DIR` (path completo): define onde o banco de dados e os exports em `.txt` serão salvos (padrão `~/Roteirista/roteiros`).
- `ROTEIRISTA_ENV_PATH`: força o `dotenv` a carregar um arquivo `.env` específico quando ele estiver fora do diretório raiz.

## Banco de dados e arquivos
O módulo `roteirista.db_manager` garante que o banco e o diretório de exportações existam, protege os arquivos gerados e mantém as colunas exigidas. Ao detectar um `roteiros.db` legado no repositório, ele copia o arquivo para o storage configurado antes de iniciar.

## Scripts auxiliares
O diretório `ScrapImagens` contém uma ferramenta de raspagem de imagens (dependências: `requests`, `Pillow`, `selenium`, `webdriver-manager`). Ela é executada separadamente (`python ScrapImagens/main.py`) e não depende diretamente do restante da aplicação.

## Qualidade
- Use `python -m compileall roteirista` para verificar sintaxe.
- A reestruturação converteu o projeto em um pacote mais limpo e garante que o SQLite seja inicializado corretamente antes do uso.
