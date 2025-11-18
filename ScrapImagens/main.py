import tkinter as tk
from tkinter import ttk, messagebox, filedialog  # <--- NOVA IMPORTAÇÃO
import threading
import os
import json
import time
import requests
import io
import hashlib
from PIL import Image
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# --- Controle de hashes persistentes ---

def load_downloaded_hashes(file_path):
    """
    Le hashes previamente salvos para evitar downloads repetidos entre execucoes.
    """
    if not os.path.exists(file_path):
        return set()

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return set(data)
    except Exception as e:
        print(f"Nao foi possivel ler o arquivo de hashes '{file_path}': {e}")

    return set()


def persist_downloaded_hashes(file_path, hashes):
    """
    Grava os hashes das imagens realmente salvas para reutilizar em execucoes futuras.
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(sorted(hashes), f)
    except Exception as e:
        print(f"Nao foi possivel salvar o arquivo de hashes '{file_path}': {e}")


# --- Lógica de Scraping e Download (em uma thread separada) ---

def start_scraping(search_term, num_images_to_download, is_highest, save_path, status_label, progress_bar,
                   download_button):
    """
    Função principal que executa o scraping e o download.
    Recebe o 'save_path' da GUI.
    """

    # --- Funções auxiliares para atualizar a GUI de forma segura ---
    def update_status(text):
        root.after(0, lambda: status_label.config(text=text))

    def update_progress(value, maximum=None):
        if maximum is not None:
            root.after(0, lambda: progress_bar.config(maximum=maximum))
        root.after(0, lambda: progress_bar.config(value=value))

    def re_enable_button():
        root.after(0, lambda: download_button.config(state="normal"))

    # --- Início do Processo ---
    try:
        if not search_term:
            update_status("Erro: Termo de busca não pode ser vazio.")
            messagebox.showerror("Erro", "Por favor, digite um termo de busca.")
            return


        # *** NOVA LÓGICA DE PASTA ***
        # Cria um nome de pasta seguro a partir do termo de busca
        search_folder_name = search_term.replace(" ", "_").lower().strip()
        # Combina o caminho escolhido pelo usuário com o nome da pasta de busca
        save_dir = os.path.join(save_path, search_folder_name)

        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        hashes_file = os.path.join(save_dir, "downloaded_hashes.json")

        update_status("Configurando o WebDriver...")
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--start-maximized")
        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--ignore-ssl-errors')
        options.add_argument("log-level=3")

        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        if is_highest:
            min_dimension = 1080
            filter_str = "filterui:imagesize-wallpaper"
            status_text = f"Buscando por '{search_term}' (Qualidade Máxima >=1080p)..."
        else:
            min_dimension = 480
            filter_str = "filterui:imagesize-large"
            status_text = f"Buscando por '{search_term}' (Imagens Grandes)..."


        update_status(status_text)
        url = f"https://www.bing.com/images/search?q={search_term}&qft=+{filter_str}"
        driver.get(url)

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a.iusc"))
        )

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)

        image_elements = driver.find_elements(By.CSS_SELECTOR, "a.iusc")[:num_images_to_download]

        if not image_elements:
            update_status("Nenhuma imagem encontrada para este termo.")
            driver.quit()
            return

        image_urls = []
        for el in image_elements:
            m_data = el.get_attribute('m')
            if m_data:
                try:
                    m_json = json.loads(m_data)
                    img_url = m_json.get('murl')
                    if img_url and img_url not in image_urls:
                        image_urls.append(img_url)
                except Exception:
                    continue

        driver.quit()

        if not image_urls:
            update_status("Não foi possível extrair as URLs das imagens.")
            return

        update_status(f"Encontradas {len(image_urls)} URLs. Verificando (mín. {min_dimension}p)...")
        update_progress(0, len(image_urls))

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

        saved_count = 0
        downloaded_hashes = load_downloaded_hashes(hashes_file)
        seen_image_hashes = set(downloaded_hashes)

        for i, url in enumerate(image_urls):
            try:
                update_status(f"Processando imagem {i + 1}/{len(image_urls)}...")
                update_progress(i + 1)

                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()

                if response.status_code == 200:
                    image_data = response.content

                    file_hash = hashlib.md5(image_data).hexdigest()
                    if file_hash in seen_image_hashes:
                        print(f"Pulando imagem (duplicata de conteúdo): {url}")
                        continue

                    seen_image_hashes.add(file_hash)

                    img_stream = io.BytesIO(image_data)

                    try:
                        img = Image.open(img_stream)
                    except Exception:
                        print(f"Não foi possível ler a imagem (pode estar corrompida): {url}")
                        continue

                    width, height = img.size
                    largest_side = max(width, height)

                    if largest_side >= min_dimension:
                        saved_count += 1
                        ext = img.format.lower()
                        if ext not in ['jpeg', 'png', 'webp']:
                            ext = 'jpg'
                        if ext == 'jpeg':
                            ext = 'jpg'

                        # O 'save_dir' agora é o caminho completo
                        filename = os.path.join(save_dir, f"{search_folder_name}_{saved_count}.{ext}")

                        with open(filename, 'wb') as f:
                            f.write(image_data)

                        downloaded_hashes.add(file_hash)
                        persist_downloaded_hashes(hashes_file, downloaded_hashes)
                    else:
                        print(f"Pulando imagem (resolução: {width}x{height}): {url}")
                        pass

            except Exception as e:
                print(f"Erro ao baixar ou processar {url}: {e}")
                continue

            time.sleep(0.05)

        update_status(f"Concluído! {saved_count} imagens salvas em '{save_dir}'")
        update_progress(0)

    except Exception as e:
        print(f"Erro principal: {e}")
        update_status(f"Erro: {str(e)}")

    finally:
        re_enable_button()


# --- Funções da GUI ---

def choose_directory():
    """
    Abre o seletor de pastas e atualiza a variável 'save_path_var'.
    """
    path = filedialog.askdirectory(title="Escolha onde salvar a pasta de imagens")
    if path:  # 'path' só terá valor se o usuário clicar "OK"
        save_path_var.set(path)


def run_scraping_thread():
    """
    Pega todos os dados da GUI e inicia a thread de scraping.
    """
    search_term = search_entry.get()
    is_highest = is_highest_quality_var.get()
    save_path = save_path_var.get()

    try:
        num_to_download = int(num_images_entry.get())
        if num_to_download <= 0:
            messagebox.showerror("Erro", "O número de imagens deve ser maior que 0.")
            return
        if num_to_download > 100:
            messagebox.showwarning("Aviso", "Para evitar bloqueios, o limite foi definido para 100 imagens.")
            num_to_download = 100
            num_images_entry.delete(0, tk.END)
            num_images_entry.insert(0, "100")

    except ValueError:
        messagebox.showerror("Erro", "Número de imagens inválido. Use um número (ex: 30).")
        return

    if not search_term:
        messagebox.showerror("Erro", "Por favor, digite um termo de busca.")
        return

    if not save_path:
        messagebox.showerror("Erro", "Por favor, escolha uma pasta para salvar as imagens.")
        return

    download_button.config(state="disabled")

    thread = threading.Thread(
        target=start_scraping,
        args=(search_term, num_to_download, is_highest, save_path, status_label, progress_bar, download_button),
        daemon=True
    )
    thread.start()


# --- Configuração da Interface Gráfica (GUI) ---

root = tk.Tk()
root.title("Image Scraper v1.4 (Seleção de Pasta)")
root.geometry("500x320")  # <--- Aumentei a altura

main_frame = ttk.Frame(root, padding="20")
main_frame.pack(fill="both", expand=True)

# Linha 1: Termo de Busca
search_frame = ttk.Frame(main_frame)
search_frame.pack(fill="x", pady=5)

ttk.Label(search_frame, text="Termo de Busca:").pack(side="left", padx=5)
search_entry = ttk.Entry(search_frame, width=40)
search_entry.pack(side="left", fill="x", expand=True)
search_entry.insert(0, "Anunnaki")

# Linha 2: Opções (Nº Imagens + Checkbox)
options_frame = ttk.Frame(main_frame)
options_frame.pack(fill="x", pady=5, anchor="w")

num_frame = ttk.Frame(options_frame)
num_frame.pack(side="left")
ttk.Label(num_frame, text="Nº de Imagens:").pack(side="left", padx=5)
num_images_entry = ttk.Entry(num_frame, width=5)
num_images_entry.insert(0, "30")
num_images_entry.pack(side="left")

check_frame = ttk.Frame(options_frame)
check_frame.pack(side="left", padx=(20, 0))
is_highest_quality_var = tk.BooleanVar()
highest_quality_check = ttk.Checkbutton(
    check_frame,
    text="Qualidade Máxima (min. 1080p / tipo 'Wallpaper')",
    variable=is_highest_quality_var
)
highest_quality_check.pack(side="left")

# --- NOVA LINHA: Seleção de Pasta ---
save_frame = ttk.Frame(main_frame)
save_frame.pack(fill="x", pady=5)

ttk.Label(save_frame, text="Salvar em:").pack(side="left", padx=5)

# Variável para guardar o caminho
save_path_var = tk.StringVar()
# Define o padrão como a pasta atual
save_path_var.set(os.getcwd())

# Entry (Caixa de texto) para mostrar o caminho (apenas leitura)
save_path_entry = ttk.Entry(save_frame, textvariable=save_path_var, state="readonly")
save_path_entry.pack(side="left", fill="x", expand=True)

# Botão para escolher a pasta
choose_dir_button = ttk.Button(save_frame, text="Escolher...", command=choose_directory)
choose_dir_button.pack(side="left", padx=(5, 0))
# --- Fim da Nova Linha ---

# Linha 4: Botão de Download
download_button = ttk.Button(
    main_frame,
    text="Baixar Imagens (Mín. 480p)",
    command=run_scraping_thread
)
download_button.pack(fill="x", pady=10)

# Linha 5: Barra de Progresso
progress_bar = ttk.Progressbar(main_frame, mode="determinate")
progress_bar.pack(fill="x", pady=5)

# Linha 6: Label de Status
status_label = ttk.Label(main_frame, text="Pronto para buscar.")
status_label.pack(fill="x", pady=5)

root.mainloop()
