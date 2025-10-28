# att/main.py

import sys
import os
import FreeSimpleGUI as sg
from pathlib import Path
import json
import traceback

# --- DEBUG 1 ---
print("DEBUG: Iniciando main.py...")

def get_base_path() -> Path:
    """
    Retorna o caminho raiz do projeto, funcionando em dev e no PyInstaller.
    """
    print("DEBUG: Entrando em get_base_path()") # Debug
    if getattr(sys, 'frozen', False):
        print("DEBUG: Modo Frozen (EXE)") # Debug
        base = Path(sys.executable).parent
    else:
        print("DEBUG: Modo Script (.py)") # Debug
        base = Path(__file__).resolve().parent
    print(f"DEBUG: get_base_path() retornou: {base}") # Debug
    return base


def resource_path(base_path: Path, relative_path: str) -> Path:
    """
    Retorna o caminho absoluto para um recurso, dado o caminho base e o relativo.
    """
    return base_path / relative_path

# --- DEBUG 2 ---
print("DEBUG: Definindo BASE_PATH...")
BASE_PATH = get_base_path()
print(f"DEBUG: BASE_PATH definido como: {BASE_PATH}")

# --- DEBUG 3 ---
print("DEBUG: Adicionando caminhos ao sys.path...")
sys.path.insert(0, str(BASE_PATH))
print(f"DEBUG: sys.path atualizado: {sys.path[:3]}...") # Mostra os primeiros caminhos

# Verifica se a pasta 'app' existe
app_dir = BASE_PATH / 'app'
print(f"DEBUG: Verificando existência de: {app_dir}") # Debug
if not app_dir.is_dir():
     sg.popup_error(f"Erro Crítico: A pasta 'app' não foi encontrada em:\n{BASE_PATH}\n\nVerifique a estrutura do projeto. O aplicativo será encerrado.", title="Erro de Estrutura")
     sys.exit(1)
print("DEBUG: Pasta 'app' encontrada.") # Debug

# --- DEBUG 4 ---
print("DEBUG: Tentando importar AppController e ConfigLoader...")
try:
    from app.app_controller import AppController
    from app.config import ConfigLoader
    print("DEBUG: Importações de AppController e ConfigLoader bem-sucedidas.") # Debug
except ImportError as e:
    sg.popup_error(f"Erro fatal: Não foi possível importar os módulos principais.\n"
                       f"Verifique se a estrutura de pastas 'app/' está correta e se todas as dependências estão instaladas (veja requirements.txt).\n\n"
                       f"Caminho base detectado: {BASE_PATH}\n"
                       f"Python Path: {sys.path}\n\n"
                       f"Detalhe do erro: {e}\n{traceback.format_exc()}",
                       title="Erro de Importação")
    sys.exit(1)
except Exception as import_err:
    sg.popup_error(f"Erro inesperado durante importações:\n{import_err}\n{traceback.format_exc()}", title="Erro de Importação")
    sys.exit(1)


if __name__ == "__main__":
    # --- DEBUG 5 ---
    print("DEBUG: Entrando no bloco if __name__ == '__main__':")
    config = None
    try:
        config_path = resource_path(BASE_PATH, 'config.json')
        db_usuarios_path = resource_path(BASE_PATH, 'database_usuarios.json') # <-- Nome da variável mudado
        db_empresas_path = resource_path(BASE_PATH, 'database.db')         # <-- Adicionado caminho para o DB SQLite
        icons_path = None 
        
        print(f"DEBUG: Caminho config: {config_path}") # Debug
        print(f"DEBUG: Caminho DB usuários: {db_usuarios_path}") # Debug
        print(f"DEBUG: Caminho DB empresas: {db_empresas_path}") # <-- Log do novo caminho

        # --- DEBUG 6 ---
        print("DEBUG: Instanciando ConfigLoader...")
        # <-- Passa o novo caminho db_empresas_path para o ConfigLoader
        config = ConfigLoader(config_path, db_usuarios_path, icons_path, BASE_PATH, db_empresas_path) 
        print("DEBUG: ConfigLoader instanciado com sucesso.") # Debug

        # --- DEBUG 7 ---
        print("DEBUG: Aplicando tema...")
        theme_def = config.theme_definition
        if theme_def and isinstance(theme_def, dict):
            sg.theme_add_new(config.theme_name, theme_def)
            sg.theme(config.theme_name)
            print(f"DEBUG: Tema '{config.theme_name}' aplicado.") # Debug
        else:
             print(f"Aviso: Definição do tema '{config.theme_name}' inválida ou ausente no config.json. Usando tema padrão.")
        
        # --- DEBUG 8 ---
        print("DEBUG: Instanciando AppController...")
        controller = AppController(config)
        print("DEBUG: AppController instanciado com sucesso.") # Debug

        # --- DEBUG 9 ---
        print("DEBUG: Chamando controller.run()...")
        controller.run()
        print("DEBUG: controller.run() finalizado.") # Debug

    except FileNotFoundError as e:
        sg.popup_error(f"Erro fatal: Arquivo essencial não encontrado:\n{e}\nVerifique se 'config.json', 'database_usuarios.json' e 'database.db' existem em:\n{BASE_PATH}\n\nO aplicativo será encerrado.", title="Erro de Arquivo")
        print(traceback.format_exc())
        sys.exit(1)
    except json.JSONDecodeError as e:
        config_file = config.config_path if config else BASE_PATH / 'config.json'
        sg.popup_error(f"Erro fatal ao ler o arquivo JSON:\n{config_file}\n\nVerifique se o JSON está formatado corretamente.\nDetalhe: {e}\n\nO aplicativo será encerrado.", title="Erro de Configuração")
        print(traceback.format_exc())
        sys.exit(1)
    except ImportError as e:
         sg.popup_error(f"Erro de importação. Verifique se todas as bibliotecas (listadas em requirements.txt) estão instaladas:\n{e}\n\n{traceback.format_exc()}", title="Erro de Dependência")
         print(traceback.format_exc())
         sys.exit(1)
    except Exception as e:
        sg.popup_error(f"Erro inesperado na inicialização:\n{e}\n\n{traceback.format_exc()}", title="Erro Fatal")
        print(traceback.format_exc())
        sys.exit(1)

    # --- DEBUG 10 ---
    print("DEBUG: Fim do script main.py.")