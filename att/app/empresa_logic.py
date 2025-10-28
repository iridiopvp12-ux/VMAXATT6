# att/app/empresa_logic.py

import sqlite3
import json
import os
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional 

# --- Lógica de descoberta de caminho REMOVIDA daqui ---
# O caminho do DB_FILE será passado como argumento nas funções.


def inicializar_banco(db_path: Path): 
    """Cria a tabela de empresas se ela não existir."""
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"[DEBUG] Tentando conectar/criar DB em: {db_path}")
        conn = sqlite3.connect(db_path) 
        cursor = conn.cursor()
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS empresas (
            cnpj TEXT PRIMARY KEY,
            razao_social TEXT NOT NULL,
            regras_automacao TEXT
        )
        ''')
        conn.commit()
        conn.close()
        print(f"[DEBUG] Banco inicializado com sucesso.")
    except Exception as e:
        print(f"Erro CRÍTICO ao inicializar banco de dados em {db_path}: {e}")
        raise


def salvar_empresa(db_path: Path, cnpj: str, razao_social: str, regras_dict: Dict[str, Any]): 
    """Salva ou atualiza uma empresa (INSERT OR REPLACE)."""
    try:
        conn = sqlite3.connect(db_path) 
        cursor = conn.cursor()
        regras_json = json.dumps(regras_dict)
        cursor.execute('''
        INSERT OR REPLACE INTO empresas (cnpj, razao_social, regras_automacao)
        VALUES (?, ?, ?)
        ''', (cnpj, razao_social, regras_json))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Erro ao salvar empresa no DB: {e}")
        raise 

def obter_regras_empresa(db_path: Path, cnpj: str) -> Optional[Dict[str, Any]]: 
    """Busca as regras de automação para um CNPJ específico."""
    try:
        conn = sqlite3.connect(db_path) 
        cursor = conn.cursor()
        cursor.execute("SELECT regras_automacao FROM empresas WHERE cnpj = ?", (cnpj,))
        resultado = cursor.fetchone()
        conn.close()
        if resultado and resultado[0]:
            try:
                regras_dict = json.loads(resultado[0])
                return regras_dict
            except json.JSONDecodeError as json_err:
                print(f"Erro ao decodificar JSON das regras para CNPJ {cnpj}: {json_err}")
                print(f"Conteúdo inválido: {resultado[0]}")
                return {} 
        else:
            return None 
    except Exception as e:
        print(f"Erro ao obter regras da empresa no DB: {e}")
        return None

# <-- ALTERAÇÃO: Função atualizada para aceitar um termo de busca -->
def listar_todas_empresas(db_path: Path, search_term: str = "") -> List[Tuple[str, str]]:
    """Retorna lista de (cnpj, razao_social), opcionalmente filtrada."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        if not search_term:
            # Busca todos se o termo de busca estiver vazio
            cursor.execute("SELECT cnpj, razao_social FROM empresas ORDER BY razao_social")
        else:
            # Busca por CNPJ ou Razão Social
            term = f"%{search_term}%"
            cursor.execute("SELECT cnpj, razao_social FROM empresas WHERE cnpj LIKE ? OR razao_social LIKE ? ORDER BY razao_social", (term, term))
        
        empresas = cursor.fetchall()
        conn.close()
        return empresas
    except Exception as e:
        print(f"Erro ao listar empresas do DB: {e}")
        return []

# <-- ALTERAÇÃO: Nova função para excluir -->
def delete_empresa(db_path: Path, cnpj: str):
    """Exclui uma empresa do banco de dados pelo CNPJ."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM empresas WHERE cnpj = ?", (cnpj,))
        conn.commit()
        conn.close()
        if cursor.rowcount == 0:
            print(f"Aviso: Nenhuma empresa encontrada com o CNPJ {cnpj} para excluir.")
    except Exception as e:
        print(f"Erro ao excluir empresa do DB: {e}")
        raise # Re-levanta a exceção para a UI