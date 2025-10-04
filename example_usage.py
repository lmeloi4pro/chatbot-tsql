#!/usr/bin/env python3
"""
Exemplo prático de uso do Chatbot T-SQL com o arquivo examplesql.sql fornecido.

Este script demonstra como usar o analisador T-SQL para examinar
a procedure complexa de 1.565 linhas do ERP de seguros.
"""

import asyncio
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from core.tsql_analyzer import TSQLAnalyzer
from core.logging_config import setup_logging


async def main():
    """Exemplo principal de análise da procedure complexa."""
    # Setup logging
    setup_logging(json_format=False)  # Human-readable format

    print("🤖 Chatbot T-SQL I4PRO - Exemplo de Uso")
    print("=" * 50)

    # Initialize analyzer
    analyzer = TSQLAnalyzer()

    # Read the example SQL file
    example_file = "examplesql.sql"

    if not os.path.exists(example_file):
        print(f"❌ Arquivo {example_file} não encontrado!")
        print("Certifique-se de que o arquivo examplesql.sql está no diretório raiz.")
        return

    try:
        with open(example_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()

        print(f"📄 Arquivo carregado: {len(sql_content)} caracteres")
        print(f"📊 Linhas de código: {len(sql_content.split(chr(10)))}")

        # Perform analysis
        print("\n🔍 Iniciando análise avançada...")
        print("Isso pode levar alguns segundos para procedures grandes...")

        result = await analyzer.analyze_procedure(sql_content)

        # Display results
        print("\n" + "=" * 50)
        print("📋 RESULTADOS DA ANÁLISE")
        print("=" * 50)

        print(f"🏷️  Nome da procedure: {result.procedure_name}")
        print(f"📏 Total de linhas: {result.total_lines}")
        print(f"🎯 Complexidade: {result.complexity_score}/100 ({result.get_complexity_level()})")
        print(f"⏱️  Tempo de análise: {result.analysis_duration_seconds:.2f}s")

        print("\n📝 PARÂMETROS:")
        print(f"   • Total: {len(result.parameters)}")
        print(f"   • Obrigatórios: {len(result.required_parameters)}")
        print(f"   • Opcionais: {len(result.optional_parameters)}")

        if result.parameters:
            print("   • Lista de parâmetros:")
            for param in result.parameters[:5]:  # Show first 5
                req_status = "obrigatório" if param.is_required else "opcional"
                output_status = " (OUTPUT)" if param.is_output else ""
                print(f"     - @{param.name} ({param.data_type}) - {req_status}{output_status}")

            if len(result.parameters) > 5:
                print(f"     ... e mais {len(result.parameters) - 5} parâmetros")

        print("\n🗂️  TABELAS:")
        print(f"   • Tabelas referenciadas: {len(result.tables_referenced)}")
        print(f"   • Tabelas temporárias: {len(result.temporary_tables)}")
        print(f"   • Tabelas globais temporárias: {len(result.global_temporary_tables)}")

        if result.tables_referenced:
            print("   • Principais tabelas:")
            for table in result.tables_referenced[:3]:  # Show first 3
                temp_status = " (temporária)" if table.is_temporary else ""
                global_status = " (global)" if table.is_global_temporary else ""
                schema = f"{table.schema}." if table.schema else ""
                print(f"     - {schema}{table.name}{temp_status}{global_status}")

        print("\n⚙️  ESTRUTURA:")
        print(f"   • Usa transações: {'Sim' if result.has_transactions else 'Não'}")
        print(f"   • Número de operações de transação: {result.transaction_count}")
        print(f"   • Pontos de rollback: {len(result.rollback_points)}")
        print(f"   • Tratamento TRY/CATCH: {'Sim' if result.has_try_catch else 'Não'}")

        if result.rollback_points:
            print(f"   • Pontos de rollback identificados: {', '.join(result.rollback_points)}")

        print("\n🏢 CONTEXTO DE NEGÓCIO:")
        print(f"   • Regras de negócio identificadas: {len(result.business_rules)}")
        print(f"   • Códigos de retorno: {len(result.return_codes)}")
        print(f"   • Códigos de status: {len(result.status_codes)}")

        if result.return_codes:
            print(f"   • Códigos de retorno encontrados: {', '.join(result.return_codes[:5])}")

        print("\n🚨 ANÁLISE DE PROBLEMAS:")
        print(f"   • Issues de performance: {len(result.performance_issues)}")
        print(f"   • Issues de segurança: {len(result.security_issues)}")

        # Show performance issues if any
        if result.performance_issues:
            print("   • Issues de performance encontradas:")
            for issue in result.performance_issues[:3]:  # Show first 3
                print(f"     - [{issue.severity.upper()}] {issue.description}")

        # Show security issues if any
        if result.security_issues:
            print("   • Issues de segurança encontradas:")
            for issue in result.security_issues[:3]:  # Show first 3
                print(f"     - [{issue.severity.upper()}] {issue.description}")

        print("\n💡 SUGESTÕES:")
        print(f"   • Número de sugestões: {len(result.suggestions)}")

        if result.suggestions:
            print("   • Principais sugestões:")
            for suggestion in result.suggestions[:3]:  # Show first 3
                print(f"     - {suggestion}")

        print("\n🤖 ANÁLISE SEMÂNTICA:")
        if result.semantic_summary:
            print(f"   • Resumo: {result.semantic_summary}")

        # Summary
        print("\n" + "=" * 50)
        print("✅ ANÁLISE CONCLUÍDA COM SUCESSO!")
        print("=" * 50)

        # Complexity assessment
        if result.complexity_score > 50:
            print("🔴 Procedure MUITO complexa - considere refatoração")
        elif result.complexity_score > 25:
            print("🟡 Procedure complexa - revisão recomendada")
        else:
            print("🟢 Procedure com complexidade aceitável")

        # Performance assessment
        if result.analysis_duration_seconds > 10:
            print("🐌 Análise lenta - otimização pode ser necessária para procedures maiores")
        else:
            print("⚡ Análise com boa performance")

        print(f"\n📈 Pontuação geral: {result.complexity_score:.1f}/100")

    except Exception as e:
        print(f"\n❌ Erro durante análise: {str(e)}")
        print("Verifique se o arquivo examplesql.sql contém SQL válido.")
        return 1

    return 0


def show_usage():
    """Show usage instructions."""
    print("Uso: python example_usage.py")
    print("\nPré-requisitos:")
    print("1. Arquivo examplesql.sql deve estar no diretório raiz")
    print("2. Todas as dependências instaladas (pip install -r requirements.txt)")
    print("3. Ollama configurado (opcional para análise básica)")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] in ['-h', '--help']:
            show_usage()
            sys.exit(0)

    # Run the example
    exit_code = asyncio.run(main())
    sys.exit(exit_code)