# att/app/automacao_logic.py (SEM CORREÇÕES NESTE ARQUIVO)

import logging
import time
import os
import shutil
from pathlib import Path
from typing import Tuple
# from app.utils import resource_path # Não utilizado neste arquivo
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.keys import Keys

# --- CONSTANTES GLOBAIS ---
URL_LOGIN = "https://notafiscal.linhares.es.gov.br/#/login"
URL_SELECAO_CONTRIBUINTE = "https://notafiscal.linhares.es.gov.br/#/selecaoEmpresa"
TIMEOUT_PRINCIPAL = 25
TIMEOUT_DOWNLOAD = 120

# --- FUNÇÕES DE APOIO ---

def setup_driver(download_path: str) -> webdriver.Chrome:
    """Configura e inicia o driver do Chrome."""
    logging.info(">>> Configurando o driver do Chrome...")
    options = webdriver.ChromeOptions()
    prefs = {
        "download.default_directory": download_path,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True
    }
    options.add_experimental_option("prefs", prefs)

    try:
        service = ChromeService(executable_path=ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    except Exception as e:
        logging.error(f"Falha ao instalar/iniciar o ChromeDriver: {e}")
        logging.error("Certifique-se de que o Chrome está instalado e que não há problemas de rede/permissão.")
        raise

    driver.maximize_window()
    logging.info(">>> Driver configurado!")
    return driver

def wait_and_rename_download(download_path: str, dest_folder: str, new_base_name: str) -> bool:
    """Espera por um download, renomeia e move o arquivo."""
    logging.info(f"     - Monitorando downloads para '{new_base_name}'...")
    start_time = time.time()
    while time.time() - start_time < TIMEOUT_DOWNLOAD:
        files = [os.path.join(download_path, f) for f in os.listdir(download_path) if not f.endswith(('.crdownload', '.tmp'))]
        if files:
            latest_file = max(files, key=os.path.getctime)
            time.sleep(2)
            try:
                _, extension = os.path.splitext(latest_file)
                new_filename = f"{new_base_name}{extension}"
                destination_path = os.path.join(dest_folder, new_filename)

                os.makedirs(os.path.dirname(destination_path), exist_ok=True)

                shutil.move(latest_file, destination_path)
                logging.info(f"       - SUCESSO: Arquivo salvo como '{new_filename}'")
                return True
            except Exception as e:
                logging.warning(f"       - Aviso: Falha ao mover o arquivo (tentando novamente). Erro: {e}")
                time.sleep(3)
        time.sleep(1)
    logging.error(f"       - ERRO: Timeout no download.")
    return False

def force_set_date(driver: webdriver.Chrome, locator: Tuple[str, str], date_value: str) -> None:
    """Força a inserção de data em campos de calendário usando JavaScript."""
    try:
        date_element = WebDriverWait(driver, 5).until(EC.presence_of_element_located(locator))
        driver.execute_script(
            "arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('input')); arguments[0].dispatchEvent(new Event('change'));",
            date_element, date_value
        )
    except TimeoutException:
        logging.error(f"     - ERRO: Não foi possível encontrar o campo de data: {locator}")
        raise

# --- LÓGICA DA AUTOMAÇÃO ---

def login(driver: webdriver.Chrome, wait: WebDriverWait, user: str, password: str) -> None:
    """Executa o login no portal."""
    logging.info("1. Realizando login...")
    driver.get(URL_LOGIN)
    wait.until(EC.visibility_of_element_located((By.ID, "usuario"))).send_keys(user)
    driver.find_element(By.ID, "senha").send_keys(password)
    driver.find_element(By.XPATH, "//button[normalize-space()='Entrar']").click()
    wait.until(EC.url_to_be(URL_SELECAO_CONTRIBUINTE))
    logging.info("     - Login realizado com sucesso!")


# ==============================================================================
# =================== FUNÇÃO PRINCIPAL CORRIGIDA ===============================
# (Esta função agora deve digitar e clicar corretamente)
# ==============================================================================
def selecionar_contribuinte(driver: webdriver.Chrome, wait: WebDriverWait, cnpj_numeros: str, cnpj_formatado: str) -> bool:
    """Busca e seleciona o contribuinte na lista."""
    logging.info(f"2. Selecionando contribuinte: {cnpj_formatado}")

    loader_locator = (By.CSS_SELECTOR, "div.p-datatable-loading-overlay")

    # --- INÍCIO DA CORREÇÃO ---

    # Este é o localizador CORRETO para o botão de pesquisa (ícone de lupa)
    # Ele encontra o botão que é "irmão" (sibling) e vem logo após o input "Filtro"
    pesquisar_button_locator = (By.XPATH, "//input[@placeholder='Filtro']/following-sibling::button")
    campo_busca_locator = (By.XPATH, "//input[@placeholder='Filtro']")

    # --- FIM DA CORREÇÃO ---

    campo_busca = None

    try:
        # Garante que o painel de seleção do contribuinte está carregado e estável.
        wait.until(EC.visibility_of_element_located((By.XPATH, "//div[contains(text(), 'Selecione o Contribuinte para acesso.')]")))
        time.sleep(1) # Pausa para garantir estabilidade de menus

        # Garante que o campo de busca está visível e INTERATIVO
        logging.info("     - Localizando campo 'Filtro'...")
        campo_busca = wait.until(EC.element_to_be_clickable(campo_busca_locator))

        # Limpa o campo e envia a nova busca.
        campo_busca.clear()
        campo_busca.send_keys(cnpj_formatado)
        logging.info(f"     - CNPJ {cnpj_formatado} digitado.")
        time.sleep(0.5) # Pausa para o JS da página registrar o valor

        # --- CORREÇÃO 2: Usar o localizador correto e clique normal ---
        logging.info("     - Acionando a pesquisa...")
        pesquisar_button = wait.until(EC.element_to_be_clickable(pesquisar_button_locator))

        # Usa um clique normal, que é mais confiável que o JS
        pesquisar_button.click()
        logging.info("     - Clique de pesquisa enviado.")

        # --- FIM DA CORREÇÃO 2 ---

        # Espera pela pesquisa (lógica de loader que adicionei antes)
        logging.info("     - Aguardando início da busca (loader aparecer)...")
        try:
            # 2. Espera o loader APARECER (com um timeout curto)
            WebDriverWait(driver, 5).until(EC.visibility_of_element_located(loader_locator))
            logging.info("     - Loader detectado. Aguardando busca finalizar...")
        except TimeoutException:
            # Se o loader for rápido demais ou não aparecer, apenas registra um aviso
            logging.warning("     - Aviso: Loader não foi detectado rapidamente (ou não apareceu).")

        # 3. Espera o loader DESAPARECER (com o timeout principal)
        wait.until(EC.invisibility_of_element_located(loader_locator))
        logging.info("     - Busca finalizada (loader desapareceu).")

        # Pequena pausa para garantir que o DOM foi redesenhado após o loader sumir
        time.sleep(0.5)

        # 4. Agora sim, procura a linha do resultado com segurança
        resultado_xpath = f"//td[contains(., '{cnpj_formatado}')]"
        wait.until(EC.visibility_of_element_located((By.XPATH, resultado_xpath)))

        logging.info("     - Contribuinte encontrado.")

        # 5. Executa o clique para seleção
        selecionar_button_xpath = f"//tr[.//td[contains(., '{cnpj_formatado}')]]//button[1]"

        logging.info("     - Tentando clicar no botão 'Selecionar'...")

        # Tenta o clique normal primeiro, que é mais seguro
        try:
            botao_selecionar = wait.until(EC.element_to_be_clickable((By.XPATH, selecionar_button_xpath)))
            botao_selecionar.click()
        except Exception as e:
            # Se o clique normal falhar (ex: "outro elemento receberia o clique")
            logging.warning(f"     - Clique normal falhou ({e}). Tentando clique forçado via JS...")
            botao_selecionar = wait.until(EC.presence_of_element_located((By.XPATH, selecionar_button_xpath)))
            driver.execute_script("arguments[0].click();", botao_selecionar)

        logging.info("     - Comando de clique enviado.")

        # Espera a mudança de URL para a tela principal do contribuinte
        wait.until(EC.url_changes(URL_SELECAO_CONTRIBUINTE))

        logging.info("     - Painel do contribuinte carregado (URL confirmada).")
        return True

    except TimeoutException:
        logging.error(f"     - ERRO: Contribuinte {cnpj_formatado} não encontrado ou a lista demorou muito para carregar. PULANDO.")
        driver.save_screenshot(f"ERRO_TIMEOUT_SELECAO_{cnpj_numeros}.png")
        return False
    except Exception as e:
        logging.error(f"     - ERRO CRÍTICO ao tentar selecionar o CNPJ {cnpj_formatado}.")
        logging.error(f"     - Erro: {e}")
        driver.save_screenshot(f"ERRO_CRITICO_SELECAO_{cnpj_numeros}.png")
        return False
    finally:
        # Garante o reset do filtro após cada tentativa (sucesso ou falha)
        if campo_busca:
             try:
                campo_busca.clear()

                # --- CORREÇÃO 3: Usar o localizador correto no reset também ---
                pesquisar_button = wait.until(EC.element_to_be_clickable(pesquisar_button_locator))
                pesquisar_button.click()

                # Adiciona a mesma lógica de espera do loader aqui
                try:
                    WebDriverWait(driver, 3).until(EC.visibility_of_element_located(loader_locator))
                except TimeoutException:
                    pass # Não há problema se não aparecer
                wait.until(EC.invisibility_of_element_located(loader_locator))

                logging.info("     - Filtro de contribuinte resetado.")
             except Exception as e:
                logging.warning(f"     - Aviso: Não foi possível resetar o filtro após a tentativa. Erro: {e}")

# ==============================================================================
# =================== FIM DA FUNÇÃO CORRIGIDA ==================================
# ==============================================================================


def navegar_para_consulta(driver: webdriver.Chrome, wait: WebDriverWait) -> bool:
    """Navega pelos menus até a tela de consulta de notas."""
    logging.info("3. Navegando para a tela de consulta...")
    try:
        # Tenta o caminho Nota Fiscal -> Consulta
        menu_nota_fiscal = wait.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(., 'Nota Fiscal')]")))
        driver.execute_script("arguments[0].click();", menu_nota_fiscal)
        # Uma pequena pausa para o menu dropdown abrir
        time.sleep(0.5)
        submenu_consulta = wait.until(EC.element_to_be_clickable((By.XPATH, "//a[text()='Consulta']")))
        driver.execute_script("arguments[0].click();", submenu_consulta)
        wait.until(EC.visibility_of_element_located((By.XPATH, "//*[contains(text(), 'Consulta e gerenciamento')]")))
        logging.info("     - Navegação concluída.")
        return True
    except TimeoutException:
        logging.error("     - ERRO: Não foi possível encontrar o link para a página de Consulta.")
        return False

# ==============================================================================
# =================== FUNÇÃO DO MODAL CORRIGIDA ================================
# ==============================================================================
def baixar_documentos(driver: webdriver.Chrome, wait: WebDriverWait, data_inicio: str, data_fim: str, pasta_download: str, pasta_destino: str, cnpj_numeros: str) -> None:
    """Preenche as datas, busca e baixa o Livro Fiscal e os XMLs."""
    logging.info(f"4. Preenchendo datas e baixando arquivos de {data_inicio} a {data_fim}...")
    try:
        data_inicial_locator = (By.XPATH, "//div[@id='dataIni']/input")
        data_final_locator = (By.XPATH, "//div[@id='dataFim']/input")

        # 4.1. Preenche datas e pesquisa na tela de consulta
        force_set_date(driver, data_inicial_locator, data_inicio)
        force_set_date(driver, data_final_locator, data_fim)

        # Clica no botão Pesquisar
        driver.find_element(By.XPATH, "//button/span[text()='Pesquisar']/..").click()

        # Aguarda a tabela ou a mensagem de "nenhum resultado"
        wait.until(EC.any_of(
            EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'p-datatable-wrapper')]//tr[1]")),
            EC.presence_of_element_located((By.XPATH, "//td[contains(text(), 'Nenhum resultado encontrado')]"))
        ))

        # Espera genérica para estabilidade após a busca
        time.sleep(2)

        if driver.find_elements(By.XPATH, "//td[contains(text(), 'Nenhum resultado encontrado')]"):
            logging.warning("     - AVISO: Nenhuma nota fiscal encontrada no período.")
            return

        # 4.2. Download do Livro Fiscal (PDF)
        logging.info("     - Notas encontradas. Iniciando download do Livro Fiscal...")

        # Clique em Imprimir para abrir o submenu
        imprimir_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Imprimir']]")))
        driver.execute_script("arguments[0].click();", imprimir_button)
        time.sleep(1) # Pausa para o menu aparecer

        # Clique no botão "Livro Fiscal" dentro do submenu
        livro_fiscal_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Livro Fiscal')]")))
        driver.execute_script("arguments[0].click();", livro_fiscal_button)

        wait_and_rename_download(pasta_download, pasta_destino, f"{cnpj_numeros}_Livro_Fiscal")

        # 4.3. Download dos XMLs (Exportar Notas Fiscais)
        logging.info("     - Iniciando download dos XMLs...")

        # Clica no botão "Exportar Notas Fiscais" que abre o modal
        exportar_nf_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[span[text()='Exportar Notas Fiscais']]")))
        driver.execute_script("arguments[0].click();", exportar_nf_button)

        # Espera o modal de exportação aparecer
        modal = wait.until(EC.visibility_of_element_located((By.XPATH, "//div[@role='dialog'][.//span[text()='Exportar Notas Fiscais']]")))
        time.sleep(1)

        # --- INÍCIO DA CORREÇÃO ---

        # Preenche as datas DENTRO DO MODAL usando os placeholders
        data_inicial_modal_locator = (By.XPATH, "//div[@role='dialog']//input[@placeholder='Data Inicial*']")
        data_final_modal_locator = (By.XPATH, "//div[@role='dialog']//input[@placeholder='Data Final*']")

        force_set_date(driver, data_inicial_modal_locator, data_inicio)
        force_set_date(driver, data_final_modal_locator, data_fim)

        # Seleciona a situação "Todos" no dropdown
        # 1. Clica no dropdown de SITUAÇÃO (corrigido para ser específico)
        dropdown_situacao_locator = (By.XPATH, "//div[@role='dialog']//span[text()='Selecione uma Situação']/ancestor::div[contains(@class, 'p-dropdown')][1]")
        wait.until(EC.element_to_be_clickable(dropdown_situacao_locator)).click()

        # 2. Clica na opção "Todos"
        opcao_todos_locator = (By.XPATH, "//li[@aria-label='Todos']")
        wait.until(EC.element_to_be_clickable(opcao_todos_locator)).click()

        # --- FIM DA CORREÇÃO ---

        # 3. Clica no botão de exportar dentro do modal (o verde)
        botao_exportar_final = modal.find_element(By.XPATH, ".//button[span[text()='Exportar Notas Fiscais']]")
        driver.execute_script("arguments[0].click();", botao_exportar_final)

        # Aguarda o download e renomeia
        wait_and_rename_download(pasta_download, pasta_destino, f"{cnpj_numeros}_XML_Notas")

        # Tenta fechar o modal
        try:
            modal.find_element(By.XPATH, ".//button[span[text()='Fechar']]").click()
        except Exception:
            logging.warning("     - Aviso: Não foi possível fechar o modal de exportação.")

        logging.info("     - Downloads concluídos para este CNPJ.")

    except Exception as e:
        logging.error(f"     - ERRO ao tentar baixar os documentos: {e}")
        raise
# ==============================================================================
# =================== FIM DA FUNÇÃO CORRIGIDA ==================================
# ==============================================================================


# --- FUNÇÃO DE PROCESSAMENTO (