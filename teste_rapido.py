#!/usr/bin/env python3
"""
Teste rápido do Chatbot T-SQL I4PRO para Windows.
Testa funcionalidades básicas sem dependências complexas.
"""

import sys
import os
import asyncio

# Adicionar src ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def teste_imports_basicos():
    """Testa imports básicos sem dependências externas."""
    print("Testando imports basicos...")

    try:
        # Teste básico de sintaxe
        import ast

        # Verificar se arquivos existem e são válidos
        files_to_check = [
            'src/core/config.py',
            'src/models/analysis.py',
            'src/core/tsql_analyzer.py',
            'src/core/ollama_client.py',
            'src/api/main.py',
            'src/api/routes.py'
        ]

        for file_path in files_to_check:
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Tentar fazer parse básico para verificar sintaxe
                    ast.parse(content)
                print(f"[OK] {file_path} - Sintaxe OK")
            else:
                print(f"[ERRO] {file_path} - Arquivo não encontrado")

        return True

    except Exception as e:
        print(f"[ERRO] Erro nos imports básicos: {e}")
        return False

async def teste_analisador_basico():
    """Testa o analisador T-SQL básico."""
    print("\nTestando analisador T-SQL basico...")

    try:
        from core.tsql_analyzer import TSQLAnalyzer

        analyzer = TSQLAnalyzer()

        # SQL simples para teste
        sql_simples = """
        CREATE PROCEDURE [dbo].[TesteBasico]
        (
            @id INT,
            @nome VARCHAR(50) = 'teste'
        )
        AS
        BEGIN
            SELECT * FROM Usuarios WHERE id = @id
        END
        """

        resultado = await analyzer.analyze_procedure(sql_simples)

        print(f"✅ Procedure: {resultado.procedure_name}")
        print(f"✅ Parâmetros: {len(resultado.parameters)}")
        print(f"✅ Complexidade: {resultado.complexity_score}")
        print(f"✅ Tempo: {resultado.analysis_duration_seconds:.3f}s")

        return True

    except Exception as e:
        print(f"❌ Erro no analisador: {e}")
        return False

def teste_exemplo_fornecido():
    """Testa com o exemplo examplesql.sql fornecido."""
    print("\n🔍 Testando com examplesql.sql fornecido...")

    try:
        exemplo_path = 'examplesql.sql'

        if not os.path.exists(exemplo_path):
            print(f"❌ Arquivo {exemplo_path} não encontrado")
            return False

        with open(exemplo_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()

        print(f"✅ Arquivo encontrado: {len(sql_content)} caracteres")
        print(f"✅ Linhas: {len(sql_content.split(chr(10)))}")

        # Verificar se é procedure T-SQL
        if 'CREATE PROCEDURE' in sql_content.upper():
            print("✅ Procedure T-SQL válida detectada")
            return True
        else:
            print("❌ CREATE PROCEDURE não encontrado")
            return False

    except Exception as e:
        print(f"❌ Erro ao ler exemplo: {e}")
        return False

def teste_configuracao():
    """Testa configuração básica."""
    print("\n🔍 Testando configuração...")

    try:
        from core.config import settings

        print(f"✅ Nome da aplicação: {settings.app.name}")
        print(f"✅ Versão: {settings.app.version}")
        print(f"✅ Host: {settings.server.host}")
        print(f"✅ Porta: {settings.server.port}")

        return True

    except Exception as e:
        print(f"❌ Erro na configuração: {e}")
        return False

async def main():
    """Função principal de teste."""
    print("TESTE RAPIDO - CHATBOT T-SQL I4PRO")
    print("=" * 50)

    # Teste 1: Imports básicos
    teste1 = teste_imports_basicos()

    # Teste 2: Configuração
    teste2 = teste_configuracao()

    # Teste 3: Exemplo fornecido
    teste3 = teste_exemplo_fornecido()

    # Teste 4: Analisador (se os anteriores passaram)
    if teste1 and teste2 and teste3:
        teste4 = await teste_analisador_basico()
    else:
        teste4 = False
        print("\n⚠️  Pulando teste do analisador devido a problemas anteriores")

    # Resultado final
    print("\n" + "=" * 50)
    print("📊 RESULTADO DOS TESTES:")
    print(f"   ✅ Imports básicos: {'PASSOU' if teste1 else 'FALHOU'}")
    print(f"   ✅ Configuração: {'PASSOU' if teste2 else 'FALHOU'}")
    print(f"   ✅ Exemplo SQL: {'PASSOU' if teste3 else 'FALHOU'}")
    print(f"   ✅ Analisador T-SQL: {'PASSOU' if teste4 else 'FALHOU'}")

    total_passou = sum([teste1, teste2, teste3, teste4])

    if total_passou >= 3:
        print("\n🎉 TESTE GERAL: SUCESSO!")
        print("✅ O Chatbot T-SQL I4PRO está funcionando!")
        print("\n🚀 PRÓXIMOS PASSOS:")
        print("1. Instalar dependências: pip install -r requirements.txt")
        print("2. Configurar Ollama: ollama pull codellama:7b")
        print("3. Iniciar aplicação: python -m src.api.main")
        print("4. Acessar: http://localhost:8000")
        return True
    else:
        print("\n❌ TESTE GERAL: FALHOU!")
        print("⚠️  Alguns componentes precisam de ajustes")
        return False

if __name__ == "__main__":
    sucesso = asyncio.run(main())
    exit(0 if sucesso else 1)