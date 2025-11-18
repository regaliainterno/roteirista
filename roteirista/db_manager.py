import os
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STORAGE_DIR = Path.home() / "Roteirista" / "roteiros"
LEGACY_DB_PATH = REPO_ROOT / "roteiros.db"


def _prepare_storage():
    """Prepara o diretorio local onde o banco e os roteiros serao gravados."""
    override_dir = os.getenv("ROTEIRISTA_STORAGE_DIR")
    storage_dir = Path(override_dir).expanduser() if override_dir else DEFAULT_STORAGE_DIR
    storage_dir.mkdir(parents=True, exist_ok=True)

    db_path = storage_dir / "roteiros.db"
    if not db_path.exists() and LEGACY_DB_PATH.exists():
        try:
            shutil.copy(LEGACY_DB_PATH, db_path)
        except OSError:
            pass

    return storage_dir, db_path


def _sanitize_filename(valor):
    """Remove caracteres invÃ¡lidos para construir nomes de arquivos."""
    sanitized = re.sub(r"[^\w\s-]", "", valor).strip()
    sanitized = re.sub(r"[\s-]+", "_", sanitized)
    return sanitized or "roteiro"


def _construir_caminho_arquivo(titulo, timestamp):
    """Gera o caminho definitivo para salvar o roteiro como texto."""
    timestamp_prefix = timestamp.strftime("%Y%m%d-%H%M%S-%f")
    safe_name = _sanitize_filename(titulo)[:80]
    return STORAGE_DIR / f"{timestamp_prefix}_{safe_name}.txt"


def _escrever_arquivo_roteiro(destino, titulo, conteudo, timestamp):
    """Registra o roteiro em um arquivo .txt com cabeÃ§alho informativo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    conteudo_limpo = conteudo.strip()
    header = f"TÃ­tulo: {titulo}\nGerado em: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    sufixo = ""
    if conteudo_limpo and not conteudo_limpo.endswith("\n"):
        sufixo = "\n"
    destino.write_text(header + conteudo_limpo + sufixo, encoding="utf-8")


def _remover_arquivo_roteiro(path_str):
    """Apaga o arquivo relacionado ao roteiro, ignorando falhas."""
    if not path_str:
        return
    try:
        Path(path_str).unlink(missing_ok=True)
    except Exception:
        pass


def _assegurar_colunas(cursor):
    """Garante que as colunas extras existam no banco, mesmo apÃ³s migraÃ§Ã£o."""
    cursor.execute("PRAGMA table_info(roteiros)")
    colunas = {row[1] for row in cursor.fetchall()}

    if "criado_em" not in colunas:
        cursor.execute("ALTER TABLE roteiros ADD COLUMN criado_em TEXT")
        cursor.execute("UPDATE roteiros SET criado_em = datetime('now') WHERE criado_em IS NULL")

    if "arquivo_path" not in colunas:
        cursor.execute("ALTER TABLE roteiros ADD COLUMN arquivo_path TEXT")


STORAGE_DIR, DB_PATH = _prepare_storage()

# O roteiro que acabamos de criar.
# Vamos adicionÃ¡-lo ao banco de dados na primeira execuÃ§Ã£o.
PRIMEIRO_ROTEIRO_TITULO = "A Verdade Escondida nas TÃ¡buas SumÃ©rias: Quem Eram os Anunnaki?"
PRIMEIRO_ROTEIRO_CONTEUDO = """
| Tempo (Aprox.) | Visual (O que mostrar na tela) | Ãudio (O que vocÃª vai falar) |
| :--- | :--- | :--- |
| **ATO 1: O GANCHO** | | |
| 0:00 - 0:10 | (MÃºsica dramÃ¡tica comeÃ§a ALTA. Cortes rÃ¡pidos: CGI do espaÃ§o. Close em uma tÃ¡bua cuneiforme. Olho de uma estÃ¡tua sumÃ©ria. Uma mina de ouro.) | (VOZ SÃRIA E URGENTE) E se tudo o que aprendemos sobre a origem da humanidade... estiver errado? |
| 0:10 - 0:20 | (Corte rÃ¡pido: PirÃ¢mides do Egito. Stonehenge. Linhas de Nazca. De volta para a tÃ¡bua cuneiforme.) | E se os deuses da antiguidade, que adorÃ¡vamos e temÃ­amos... nÃ£o fossem mitos? |
| 0:20 - 0:35 | (A mÃºsica atinge um ÃPICE e para por 1 segundo. Tela preta.) | E se eles fossem seres de carne e osso... de outro planeta? (PAUSA DRAMÃTICA) ...e nÃ³s fomos criados para ser seus escravos. |
| **ATO 2: A PROMESSA** | | |
| 0:35 - 0:50 | (MÃºsica de mistÃ©rio comeÃ§a, mais baixa. Imagens de um mapa antigo da MesopotÃ¢mia. O texto "SumÃ©ria" aparece.) | Esta Ã© a histÃ³ria que nunca nos contaram na escola. A histÃ³ria escondida hÃ¡ mais de 6.000 anos nas tÃ¡buas de argila da SumÃ©ria. |
| 0:50 - 1:05 | (Imagens de estÃ¡tuas Anunnaki, com seus olhos grandes e barbas longas. Close-up em um sÃ­mbolo de disco alado.) | Ã a histÃ³ria dos Anunnaki. (PAUSA) Mas quem eles eram, exatamente? Deuses? Mitos? Ou... astronautas? |
| 1:05 - 1:25 | (CÃ¢mera "viajando" por uma biblioteca de tÃ¡buas de argila. Close no texto cuneiforme.) | Nos prÃ³ximos minutos, vamos abrir os arquivos perdidos da primeira civilizaÃ§Ã£o da Terra para descobrir a verdade. De onde eles vieram? O que eles queriam? E o mais importante: eles ainda estÃ£o aqui? |
| 1:25 - 1:35 | (Tela de tÃ­tulo do seu canal. Ex: "ARQUIVOS ANUNNAKI". E o tÃ­tulo do vÃ­deo.) | (MÃºsica sobe brevemente e desce.) |
| **ATO 3: A JORNADA (BLOCO 1 - A DESCOBERTA)** | | |
| 1:35 - 1:55 | (Mapa do mundo, dando zoom no Iraque moderno. AnimaÃ§Ã£o mostrando os rios Tigre e Eufrates. Texto: "MesopotÃ¢mia: O BerÃ§o da CivilizaÃ§Ã£o".) | Nossa jornada comeÃ§a aqui, na antiga MesopotÃ¢mia, o "berÃ§o da civilizaÃ§Ã£o". Foi aqui, onde hoje Ã© o Iraque, que a primeira sociedade humana complexa surgiu: Os SumÃ©rios. |
| 1:55 - 2:20 | (Imagens de escavaÃ§Ãµes arqueolÃ³gicas do sÃ©culo 19. Fotos de tabletes sendo desenterrados. Imagens do Museu BritÃ¢nico.) | No sÃ©culo 19, arqueÃ³logos desenterraram algo que mudaria a histÃ³ria: centenas de milhares de tÃ¡buas de argila. Eles nÃ£o estavam apenas descobrindo artefatos; estavam descobrindo uma biblioteca inteira. |
| 2:20 - 2:45 | (Close-up extremo em escrita cuneiforme. AnimaÃ§Ã£o simples mostrando um estilete pressionando a argila.) | Escritas na complexa escrita cuneiforme, essas tÃ¡buas detalhavam tudo: leis, comÃ©rcio, astronomia, medicina... e as histÃ³rias de seus deuses. |
| 2:45 - 3:00 | (Imagens da Epopeia de Gilgamesh, do Enuma Elish. Arte sumÃ©ria de deuses e homens.) | Para os sumÃ©rios, essas histÃ³rias nÃ£o eram alegorias. Eram... histÃ³ria. Eles escreviam sobre seus deuses como se fossem pessoas reais, que viviam, brigavam e governavam. |
| **ATO 3: A JORNADA (BLOCO 2 - O TRADUTOR)** | | |
| 3:00 - 3:15 | (MÃºsica fica mais tensa. Imagem de um homem mais velho olhando para textos antigos. Fotos de Zecharia Sitchin.) | Mas foi somente no sÃ©culo 20 que um pesquisador e linguista chamado Zecharia Sitchin... (Texto: Zecharia Sitchin) ...propÃ´s uma teoria explosiva. |
| 3:15 - 3:40 | (Imagens dos livros de Sitchin, como "O 12Âº Planeta". Sitchin dando palestras.) | Sitchin afirmava ser um dos poucos capazes de ler o sumÃ©rio arcaico. E ele chocou o mundo ao declarar: estÃ¡vamos lendo tudo errado. Aquilo nÃ£o era mitologia. Era um relato jornalÃ­stico. |
| 3:40 - 4:00 | (Texto na tela: AN.UNNA.KI. O texto se separa.) | Segundo Sitchin, a prÃ³pria palavra "Anunnaki", que muitos traduziam como "deuses do panteÃ£o", tinha um significado muito mais literal. |
| 4:00 - 4:15 | (Tela preta com texto branco. Pausa na narraÃ§Ã£o para o texto ser lido.) | (Texto na tela: "Aqueles que do CÃ©u para a Terra Vieram".) |
| 4:15 - 4:30 | (MÃºsica sobe com um "boom". Imagens de CGI de naves espaciais, planetas.) | De repente, os "deuses" sumÃ©rios nÃ£o eram mais figuras espirituais. Eram astronautas. |
| **ATO 3: A JORNADA (BLOCO 3 - A HISTÃRIA SECRETA)** | | |
| 4:30 - 4:55 | (AnimaÃ§Ã£o do sistema solar. Um planeta extra, em uma Ã³rbita longa e elÃ­ptica, aparece.) | A teoria de Sitchin, baseada em suas traduÃ§Ãµes, conta esta histÃ³ria: Os Anunnaki vieram de um planeta em nosso prÃ³prio sistema solar... um planeta que os sumÃ©rios conheciam, mas que nossa ciÃªncia moderna chama de "Planeta X" ou "Planeta Nove". |
| 4:55 - 5:10 | (CGI de um planeta vermelho, com atmosfera danificada. Texto: "NIBIRU".) | Os sumÃ©rios o chamavam de Nibiru. Um planeta com uma Ã³rbita imensa de 3.600 anos. |
| 5:10 - 5:40 | (AnimaÃ§Ã£o de um planeta com atmosfera se dissipando. Close em partÃ­culas douradas.) | E Nibiru tinha um problema. Sua atmosfera estava morrendo. Os Anunnaki eram uma civilizaÃ§Ã£o avanÃ§ada, mas estavam desesperados. Seus cientistas descobriram uma soluÃ§Ã£o: suspender partÃ­culas de ouro na sua atmosfera para refletir a luz e salvar seu mundo. |
| 5:40 - 6:00 | (CGI de uma nave espacial viajando da escuridÃ£o do espaÃ§o em direÃ§Ã£o a um planeta azul brilhante. A Terra.) | Eles precisavam de ouro. Muito ouro. E suas sondas espaciais encontraram o Ãºnico lugar no sistema solar com grandes quantidades desse metal precioso... a Terra. |
| 6:00 - 6:30 | (Imagens de minas de ouro na Ãfrica do Sul. Mapas antigos da Ãfrica. Texto: "Abzu".) | Sitchin afirma que as tÃ¡buas descrevem a chegada dos Anunnaki Ã  Terra hÃ¡ cerca de 445.000 anos. Eles pousaram onde hoje Ã© a Ãfrica do Sul e comeÃ§aram a minerar. Eles chamaram essa regiÃ£o de "Abzu". |
| 6:30 - 6:50 | (Arte sumÃ©ria mostrando os deuses principais. Texto na tela identificando cada um: "ANU - O Rei em Nibiru", "ENLIL - O Comandante da MissÃ£o", "ENKI - O Cientista Chefe".) | A missÃ£o era liderada por dois meio-irmÃ£os, filhos do rei Anu. Enlil, o comandante rigoroso, e Enki, o cientista brilhante. |
| 6:50 - 7:15 | (Imagens de mineraÃ§Ã£o (antigas e modernas). Trabalho pesado e exaustivo. Imagens de estÃ¡tuas Anunnaki menores.) | Por milhares de anos, os Anunnaki menores, chamados de "Igigi", fizeram o trabalho pesado. Eles mineraram o ouro nas profundezas da Terra, sob o comando de Enlil. |
| 7:15 - 7:40 | (MÃºsica fica mais tensa e dramÃ¡tica. Imagens de fogo, revolta, caos.) | Mas o trabalho era brutal. E depois de milhares de anos de servidÃ£o, os Igigi fizeram o impensÃ¡vel: eles se rebelaram. |
| 7:40 - 8:00 | (Corte para Enki (arte sumÃ©ria) com um olhar pensativo. AnimaÃ§Ã£o de uma dupla hÃ©lice de DNA.) | A missÃ£o de ouro estava em colapso. Enlil queria punir os rebeldes, mas Enki, o cientista, teve uma ideia... uma soluÃ§Ã£o. |
| 8:00 - 8:15 | (Close-up em estÃ¡tuas de macacos ou hominÃ­deos (Homo Erectus). A cÃ¢mera se move lentamente.) | Ele olhou para as criaturas primitivas que jÃ¡ habitavam a Terra... os hominÃ­deos. Eles eram fortes, adaptados ao planeta... mas nÃ£o eram inteligentes. |
| 8:15 - 8:30 | (MÃºsica para. SilÃªncio por 2 segundos. Em seguida, um som de "batida de coraÃ§Ã£o".) | E se... (PAUSA LONGA) ...e se eles pudessem "aprimorar" essa criatura? |
| **ATO 4: O CLÃMAX** | | |
| 8:30 - 8:50 | (A dupla hÃ©lice de DNA retorna. Uma luz brilhante se funde a ela. Imagem da famosa gravura sumÃ©ria de duas serpentes entrelaÃ§adas - o caduceu.) | A proposta de Enki era chocante: pegar seus prÃ³prios genes Anunnaki... (PAUSA) ...e misturÃ¡-los com o DNA daquele hominÃ­deo primitivo. |
| 8:50 - 9:10 | (Corte para uma arte sumÃ©ria mostrando a "criaÃ§Ã£o do homem" (Adamu) sendo apresentado aos deuses.) | Eles nÃ£o criariam um novo Anunnaki. Eles criariam algo novo. Um "trabalhador primitivo". Um ser inteligente o suficiente para seguir ordens, mas nÃ£o inteligente o suficiente para questionÃ¡-las. |
| 9:10 - 9:30 | (Close-up no "Adamu" na arte sumÃ©ria. Texto na tela: "ADAMU".) | Eles o chamaram de "Adamu". O primeiro homem. Um hÃ­brido, projetado para um Ãºnico propÃ³sito: |
| 9:30 - 9:45 | (MÃºsica atinge o clÃ­max. Cortes rÃ¡pidos: Ouro. MineraÃ§Ã£o. Escravos egÃ­pcios (para efeito visual). De volta Ã s tÃ¡buas sumÃ©rias.) | Miner-ar o ouro para os deuses. |
| 9:45 - 10:10 | (O ritmo desacelera. Imagens da Terra vista do espaÃ§o.) | EntÃ£o, quem eram os Anunnaki? De acordo com essa narrativa extraordinÃ¡ria, escondida nas tÃ¡buas mais antigas da humanidade... eles nÃ£o sÃ£o nossos deuses. (PAUSA) Eles sÃ£o nossos criadores. Nossos mestres. E nossa origem... Ã© um projeto de engenharia genÃ©tica. |
| **ATO 5: CONCLUSÃO E CTA** | | |
| 10:10 - 10:30 | (MÃºsica de mistÃ©rio retorna. Imagens de Sitchin, das tÃ¡buas, das pirÃ¢mides.) | A teoria de Zecharia Sitchin Ã© vasta, complexa e, para muitos, pura fantasia. A ciÃªncia convencional rejeita suas traduÃ§Ãµes. (PAUSA) Mas para outros... ela responde perguntas que a ciÃªncia nÃ£o consegue. |
| 10:30 - 10:45 | (Pergunta aparece na tela.) | O "elo perdido" da evoluÃ§Ã£o humana... o salto repentino em nossa inteligÃªncia... nossa obsessÃ£o inexplicÃ¡vel pelo ouro... |
| 10:45 - 11:00 | (O narrador se dirige diretamente ao espectador. Imagens de comentÃ¡rios do YouTube rolando.) | Mas o que vocÃª acha? Sitchin foi um gÃªnio que descobriu nossa verdadeira origem? Ou o maior contador de histÃ³rias de todos os tempos? Deixe sua teoria nos comentÃ¡rios. |
| 11:00 - 11:15 | (Tela final com botÃ£o de "Inscrever-se" e link para o prÃ³ximo vÃ­deo.) | A histÃ³ria dos Anunnaki nÃ£o termina com a criaÃ§Ã£o do homem. Na verdade, ela apenas comeÃ§a. (PAUSA) A rebeliÃ£o de Enki... o Grande DilÃ­vio... e a guerra entre os deuses. |
| 11:15 - 11:30 | (TEASER FORTE DO PRÃXIMO VÃDEO. Clipes rÃ¡pidos de AdÃ£o e Eva, um dilÃºvio, guerra.) | Se vocÃª quer desvendar o prÃ³ximo capÃ­tulo, inscreva-se e ative as notificaÃ§Ãµes. No prÃ³ximo vÃ­deo: "A CriaÃ§Ã£o de AdÃ£o e a RebeliÃ£o no Ãden". A histÃ³ria que a BÃ­blia nÃ£o contou por inteiro. |
| 11:30 | (MÃºsica termina. Tela preta.) | |
"""


def conectar_db():
    """Cria o banco de dados e garante colunas extras."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS roteiros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL UNIQUE,
            roteiro_completo TEXT,
            status TEXT NOT NULL DEFAULT 'nÃ£o usado',
            criado_em TEXT,
            arquivo_path TEXT
        );
        """)

        _assegurar_colunas(cursor)

        cursor.execute("SELECT COUNT(*) FROM roteiros")
        if cursor.fetchone()[0] == 0:
            try:
                timestamp = datetime.now()
                arquivo_destino = _construir_caminho_arquivo(PRIMEIRO_ROTEIRO_TITULO, timestamp)
                cursor.execute(
                    "INSERT INTO roteiros (titulo, roteiro_completo, status, criado_em, arquivo_path) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (PRIMEIRO_ROTEIRO_TITULO, PRIMEIRO_ROTEIRO_CONTEUDO, 'nÃ£o usado',
                     timestamp.isoformat(), str(arquivo_destino))
                )
                _escrever_arquivo_roteiro(arquivo_destino, PRIMEIRO_ROTEIRO_TITULO,
                                          PRIMEIRO_ROTEIRO_CONTEUDO, timestamp)
            except sqlite3.IntegrityError:
                pass


def adicionar_roteiro(titulo, roteiro_completo):
    """Adiciona um novo roteiro ao banco de dados e salva uma copia em arquivo."""
    timestamp = datetime.now()
    arquivo_destino = _construir_caminho_arquivo(titulo, timestamp)

    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO roteiros (titulo, roteiro_completo, status, criado_em, arquivo_path) "
                "VALUES (?, ?, 'nÃ£o usado', ?, ?)",
                (titulo, roteiro_completo, timestamp.isoformat(), str(arquivo_destino))
            )
    except sqlite3.IntegrityError:
        return False

    _escrever_arquivo_roteiro(arquivo_destino, titulo, roteiro_completo, timestamp)
    return True

def get_roteiros_por_status(status):
    """Retorna os roteiros filtrados por status."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, titulo FROM roteiros WHERE status = ? ORDER BY titulo",
            (status,)
        )
        return cursor.fetchall()

def get_roteiro_completo(roteiro_id):
    """Retorna o roteiro completo usando o ID."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT roteiro_completo FROM roteiros WHERE id = ?",
            (roteiro_id,)
        )
        resultado = cursor.fetchone()
    return resultado[0] if resultado else ""


def get_roteiro_titulo(roteiro_id):
    """Busca apenas o titulo para atualizar a UI."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT titulo FROM roteiros WHERE id = ?",
            (roteiro_id,)
        )
        resultado = cursor.fetchone()
    return resultado[0] if resultado else ""

def atualizar_status(roteiro_id, novo_status):
    """Atualiza o status de um roteiro registrado."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE roteiros SET status = ? WHERE id = ?",
            (novo_status, roteiro_id)
        )


def excluir_roteiro(roteiro_id):
    """Remove um roteiro e o arquivo associado do disco."""
    arquivo_path = None
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT arquivo_path FROM roteiros WHERE id = ?", (roteiro_id,))
        resultado = cursor.fetchone()
        if resultado:
            arquivo_path = resultado[0]
        cursor.execute("DELETE FROM roteiros WHERE id = ?", (roteiro_id,))

    if arquivo_path:
        _remover_arquivo_roteiro(arquivo_path)


# Executa a criacao do banco de dados na primeira importacao
conectar_db()
