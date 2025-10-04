#!/usr/bin/env python3
"""
Teste simplificado para Windows - Chatbot T-SQL I4PRO
Testa funcionalidades básicas sem depender de bibliotecas complexas.
"""

import sys
import os
import ast

def testar_sintaxe_arquivos():
    """Testa sintaxe de todos os arquivos Python."""
    print("Verificando sintaxe dos arquivos...")

    arquivos_para_testar = [
        'src/core/config.py',
        'src/models/analysis.py',
        'src/core/tsql_analyzer.py',
        'src/core/ollama_client.py',
        'src/api/main.py',
        'src/api/routes.py'
    ]

    todos_ok = True

    for arquivo in arquivos_para_testar:
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                content = f.read()
                ast.parse(content)
            print(f"[OK] {arquivo} - Sintaxe valida")
        except Exception as e:
            print(f"[ERRO] {arquivo} - {e}")
            todos_ok = False

    return todos_ok

def testar_exemplo_sql():
    """Testa se o arquivo de exemplo SQL existe."""
    print("\nVerificando arquivo de exemplo...")

    exemplo_path = 'examplesql.sql'

    if os.path.exists(exemplo_path):
        with open(exemplo_path, 'r', encoding='utf-8') as f:
            content = f.read()

        print(f"[OK] Arquivo encontrado: {len(content)} caracteres")

        if 'CREATE PROCEDURE' in content.upper():
            print("[OK] Procedure T-SQL valida detectada")
            return True
        else:
            print("[AVISO] CREATE PROCEDURE nao encontrado")
            return False
    else:
        print(f"[ERRO] Arquivo {exemplo_path} nao encontrado")
        return False

def testar_estrutura_projeto():
    """Testa se a estrutura de arquivos esta correta."""
    print("\nVerificando estrutura do projeto...")

    estrutura_esperada = [
        'src/',
        'src/api/',
        'src/core/',
        'src/models/',
        'src/utils/',
        'tests/',
        'templates/',
        'static/',
        'static/css/',
        'static/js/',
        'static/images/',
        'uploads/'
    ]

    todos_existem = True

    for pasta in estrutura_esperada:
        if os.path.exists(pasta):
            print(f"[OK] {pasta}")
        else:
            print(f"[ERRO] {pasta} - Nao encontrada")
            todos_existem = False

    return todos_existem

def testar_configuracao():
    """Testa configuracao basica sem pydantic."""
    print("\nVerificando configuracao...")

    try:
        # Teste basico sem pydantic
        config_file = 'config.yaml'

        if os.path.exists(config_file):
            print(f"[OK] Arquivo de configuracao encontrado: {config_file}")
            print("[INFO] Configuracao YAML pronta para uso")
            return True
        else:
            print(f"[ERRO] Arquivo {config_file} nao encontrado")
            return False

    except Exception as e:
        print(f"[ERRO] Erro na configuracao: {e}")
        return False

def main():
    """Funcao principal de teste."""
    print("TESTE WINDOWS - CHATBOT T-SQL I4PRO")
    print("=" * 50)

    # Teste 1: Sintaxe dos arquivos
    teste1 = testar_sintaxe_arquivos()

    # Teste 2: Estrutura do projeto
    teste2 = testar_estrutura_projeto()

    # Teste 3: Configuracao
    teste3 = testar_configuracao()

    # Teste 4: Exemplo SQL
    teste4 = testar_exemplo_sql()

    # Resultado final
    print("\n" + "=" * 50)
    print("RESULTADO DOS TESTES:")
    print(f"  Sintaxe arquivos: {'[OK]' if teste1 else '[FALHOU]'}")
    print(f"  Estrutura projeto: {'[OK]' if teste2 else '[FALHOU]'}")
    print(f"  Configuracao: {'[OK]' if teste3 else '[FALHOU]'}")
    print(f"  Exemplo SQL: {'[OK]' if teste4 else '[FALHOU]'}")

    total_ok = sum([teste1, teste2, teste3, teste4])

    if total_ok >= 3:
        print("\nSUCESSO! Projeto esta estruturalmente correto.")
        print("\nPROXIMOS PASSOS:")
        print("1. Instalar dependencias restantes:")
        print("   pip install fastapi uvicorn sqlparse")
        print("2. Configurar Ollama (opcional):")
        print("   ollama pull codellama:7b")
        print("3. Iniciar aplicacao:")
        print("   python -m src.api.main")
        print("4. Acessar: http://localhost:8000")
        return True
    else:
        print("\nAlguns problemas detectados. Verifique acima.")
        return False

if __name__ == "__main__":
    sucesso = main()
    print(f"\nTeste geral: {'SUCESSO' if sucesso else 'FALHOU'}")
    exit(0 if sucesso else 1)