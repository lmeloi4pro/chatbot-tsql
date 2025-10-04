# 🤖 Chatbot T-SQL I4PRO

Um analisador avançado de procedures T-SQL desenvolvido especificamente para desenvolvedores de ERP seguros, capaz de analisar código complexo com milhares de linhas, tabelas temporárias, transações avançadas e contexto específico de negócio.

## 🚀 Características Principais

- **Análise Avançada**: Processa procedures T-SQL complexas (>1000 linhas)
- **IA Local Gratuita**: Usa Ollama + CodeLlama (sem custos de API)
- **Contexto de Seguros**: Reconhece padrões específicos do negócio
- **Análise Semântica**: Entende regras de negócio e validações
- **Performance Otimizada**: <10s para análise de procedures grandes
- **Interface Moderna**: FastAPI com upload drag-and-drop

## 🛠️ Instalação

### Pré-requisitos

- Python 3.11+
- Ollama instalado e configurado
- 8GB+ RAM recomendado

### 1. Clone o repositório
```bash
git clone <repository-url>
cd chatbot-tsql
```

### 2. Crie ambiente virtual
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows
```

### 3. Instale dependências
```bash
pip install -r requirements.txt
```

### 4. Configure o Ollama

Baixe o modelo CodeLlama:
```bash
ollama pull codellama:7b
```

Verifique se está funcionando:
```bash
ollama list
ollama serve  # Execute em terminal separado
```

### 5. Execute a aplicação
```bash
python -m src.api.main
```

A aplicação estará disponível em: http://localhost:8000
- Documentação API: http://localhost:8000/docs
- Interface web: Em desenvolvimento

## 📊 Exemplo de Uso

### Análise de Procedure T-SQL

```python
from src.core.tsql_analyzer import TSQLAnalyzer

# Exemplo com procedure de 1.565 linhas (como examplesql.sql)
analyzer = TSQLAnalyzer()

with open('examplesql.sql', 'r', encoding='utf-8') as f:
    sql_content = f.read()

result = await analyzer.analyze_procedure(sql_content)

print(f"Parâmetros obrigatórios: {result.required_parameters}")
print(f"Tabelas temporárias: {result.temporary_tables}")
print(f"Regras de negócio: {result.business_rules}")
print(f"Sugestões: {result.suggestions}")
```

### Via API REST

```bash
# Upload de arquivo SQL
curl -X POST "http://localhost:8000/api/analyze" \
     -F "file=@examplesql.sql" \
     -F "analysis_type=full"

# Análise via texto
curl -X POST "http://localhost:8000/api/analyze" \
     -H "Content-Type: application/json" \
     -d '{"sql_content": "...", "analysis_type": "semantic"}'
```

## 🏗️ Arquitetura

```
chatbot-tsql/
├── src/
│   ├── api/           # FastAPI application
│   ├── core/          # Lógica de negócio
│   │   ├── config.py          # Configurações
│   │   ├── logging_config.py  # Logging estruturado
│   │   └── tsql_analyzer.py   # Analisador T-SQL
│   ├── models/        # Modelos de dados
│   └── utils/         # Utilitários
├── tests/             # Testes automatizados
├── docs/              # Documentação
└── uploads/           # Arquivos temporários
```

## 🔧 Configuração

Edite `config.yaml` para personalizar:

```yaml
# Modelo de IA
ollama:
  model: "codellama:7b"  # Modelo gratuito e eficiente
  timeout: 300           # 5 minutos para procedures grandes

# Análise
analysis:
  enable_semantic_analysis: true
  enable_business_context: true
  insurance_patterns:
    - "id_sinistro_tipo"
    - "@cd_retorno"
    - "t_regra"
```

## 🧪 Testes

```bash
# Executar todos os testes
pytest

# Com cobertura
pytest --cov=src tests/

# Testes específicos
pytest tests/test_tsql_analyzer.py -v

# Performance tests
pytest tests/test_performance.py -v
```

## 📈 Métricas de Sucesso

- **Cobertura de análise**: >90% elementos T-SQL identificados
- **Precisão**: >95% na identificação de parâmetros obrigatórios
- **Performance**: <10s para análise de procedures >1000 linhas
- **Qualidade**: Cobertura de testes >90%

## 🚦 Desenvolvimento

### Estrutura de Branches
- `main`: Código estável em produção
- `develop`: Integração de features
- `feature/*`: Desenvolvimento de novas funcionalidades
- `hotfix/*`: Correções críticas

### Commits
Use conventional commits:
```bash
feat: adiciona análise de tabelas temporárias
fix: corrige parsing de procedures grandes
docs: atualiza documentação da API
```

## 📝 Padrões de Código

- **Formatação**: Black
- **Importação**: isort
- **Tipo**: Type hints obrigatórios
- **Documentação**: Docstrings para funções públicas
- **Testes**: pytest com cobertura mínima 90%

## 🔍 Análise Avançada

O sistema identifica automaticamente:

### Padrões de Complexidade
- ✅ Tabelas temporárias (#tabela, ##tabela global)
- ✅ Tratamento TRY/CATCH avançado
- ✅ Transações com múltiplos pontos de rollback
- ✅ Procedures grandes (>1000 linhas)
- ✅ Relacionamentos complexos entre tabelas

### Contexto de Seguros
- ✅ Tipos de sinistro (id_sinistro_tipo)
- ✅ Códigos de status (cd_status_sistema)
- ✅ Fases de processamento (nr_fase)
- ✅ Regras de empresa (t_regra, t_regra_empresa)
- ✅ Códigos de retorno (@cd_retorno, @nm_retorno)

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto é propriedade da I4PRO. Veja o arquivo `LICENSE` para detalhes.

## 🆘 Suporte

Para suporte técnico, entre em contato com a equipe de desenvolvimento:

- **Email**: dev@i4pro.com.br
- **Slack**: #chatbot-tsql
- **Wiki**: [Confluence](https://i4pro.atlassian.net)

---

**Status do Projeto**: 🚧 Em Desenvolvimento Ativo
**Versão**: 1.0.0
**Última Atualização**: Outubro 2025