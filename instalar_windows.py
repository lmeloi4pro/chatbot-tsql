#!/usr/bin/env python3
"""
Script de instalação simplificado para Windows.
Resolve problemas de compatibilidade e instala dependências essenciais.
"""

import os
import sys
import subprocess
import importlib.util
from pathlib import Path

def instalar_dependencias_basicas():
    """Instala dependências básicas sem problemas de compilação."""
    print("📦 Instalando dependências básicas...")

    # Lista de dependências que funcionam bem no Windows
    dependencias_basicas = [
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0",
        "pydantic==2.4.0",
        "pydantic-settings==2.0.0",
        "sqlparse==0.4.4",
        "pyparsing==3.1.1",
        "requests==2.31.0",
        "aiohttp==3.9.1",
        "python-multipart==0.0.6",
        "python-dotenv==1.0.0",
        "structlog==23.2.0",
        "typer==0.9.0",
        "rich==13.7.0",
        "click==8.1.7"
    ]

    for dep in dependencias_basicas:
        try:
            print(f"   📥 Instalando {dep}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"   ✅ {dep} instalado com sucesso")
        except subprocess.CalledProcessError as e:
            print(f"   ❌ Erro ao instalar {dep}: {e}")
            return False

    return True

def testar_importacoes():
    """Testa se todas as importações básicas funcionam."""
    print("\n🔍 Testando importações...")

    modulos_para_testar = [
        ('fastapi', 'FastAPI'),
        ('uvicorn', 'uvicorn'),
        ('pydantic', 'pydantic'),
        ('sqlparse', 'sqlparse'),
        ('aiohttp', 'aiohttp'),
    ]

    todos_ok = True

    for modulo, nome in modulos_para_testar:
        try:
            __import__(modulo)
            print(f"   ✅ {nome} importado com sucesso")
        except ImportError as e:
            print(f"   ❌ Erro ao importar {nome}: {e}")
            todos_ok = False

    return todos_ok

def testar_aplicacao():
    """Testa se a aplicação funciona."""
    print("\n🚀 Testando aplicação...")

    try:
        # Teste básico de configuração
        sys.path.insert(0, 'src')
        from core.config import settings
        print(f"   ✅ Configuração: {settings.app.name}")

        # Teste básico de modelos
        from models.analysis import AnalysisResult, AnalysisType
        print("   ✅ Modelos Pydantic funcionando")
        # Teste básico do analisador
        from core.tsql_analyzer import TSQLAnalyzer
        print("   ✅ Analisador T-SQL funcionando")
        return True

    except Exception as e:
        print(f"   ❌ Erro na aplicação: {e}")
        return False

def main():
    """Função principal de instalação."""
    print("🚀 INSTALAÇÃO CHATBOT T-SQL I4PRO - WINDOWS")
    print("=" * 60)

    # Verificar Python
    python_version = sys.version_info
    print(f"🐍 Python {python_version.major}.{python_version.minor}.{python_version.micro}")

    if python_version < (3, 11):
        print("❌ Python 3.11+ é necessário!")
        return False

    # Instalar dependências básicas
    if not instalar_dependencias_basicas():
        print("\n❌ Instalação de dependências falhou!")
        print("💡 Tente instalar manualmente: pip install fastapi uvicorn pydantic")
        return False

    # Testar importações
    if not testar_importacoes():
        print("\n❌ Problemas com importações!")
        return False

    # Testar aplicação
    if not testar_aplicacao():
        print("\n❌ Problemas na aplicação!")
        return False

    print("\n" + "=" * 60)
    print("🎉 INSTALAÇÃO BÁSICA CONCLUÍDA COM SUCESSO!")
    print("=" * 60)
    print("\n✅ Dependências essenciais instaladas")
    print("✅ Importações funcionando")
    print("✅ Aplicação básica testada")

    print("\n🚀 PRÓXIMOS PASSOS:")
    print("1. Instalar Ollama (opcional): curl -fsSL https://ollama.ai/install.sh | sh")
    print("2. Baixar modelo: ollama pull codellama:7b")
    print("3. Teste completo: python teste_rapido.py")
    print("4. Interface web: python -m src.api.main")
    print("5. Acessar: http://localhost:8000")

    print("\n💡 Para funcionalidades completas:")
    print("   pip install pytest pytest-asyncio pytest-cov")
    print("   pip install black isort flake8")

    return True

if __name__ == "__main__":
    sucesso = main()
    print(f"\n{'✅ Instalação OK!' if sucesso else '❌ Instalação com problemas!'}")
    sys.exit(0 if sucesso else 1)