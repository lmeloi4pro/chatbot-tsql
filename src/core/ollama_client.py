"""
Cliente para integração com Ollama (IA local gratuita).
Implementa comunicação com modelos CodeLlama para análise semântica avançada de T-SQL.
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Union
import aiohttp
import structlog

from ..models.analysis import AnalysisResult
from .logging_config import get_logger, log_performance
from .config_simple import settings

logger = get_logger(__name__)


class OllamaClient:
    """
    Cliente para comunicação com Ollama API local.

    Fornece métodos para análise semântica de T-SQL usando modelos locais gratuitos.
    """

    def __init__(self):
        """Inicializa o cliente Ollama."""
        self.base_url = settings.ollama.base_url
        self.model = settings.ollama.model
        self.timeout = aiohttp.ClientTimeout(total=settings.ollama.timeout)
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """Contexto de entrada para uso com async with."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Contexto de saída para limpeza."""
        await self.close()

    async def initialize(self):
        """Inicializa a sessão HTTP."""
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=self.timeout)
            logger.info("Ollama client initialized", base_url=self.base_url, model=self.model)

    async def close(self):
        """Fecha a sessão HTTP."""
        if self.session:
            await self.session.close()
            self.session = None
            logger.info("Ollama client closed")

    async def check_connection(self) -> bool:
        """
        Verifica se o Ollama está rodando e o modelo está disponível.

        Returns:
            True se conexão OK, False caso contrário
        """
        try:
            await self.initialize()

            # Verificar se o serviço está rodando
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                if response.status != 200:
                    logger.warning("Ollama service not responding", status=response.status)
                    return False

                data = await response.json()

                # Verificar se o modelo está disponível
                available_models = [model.get('name') for model in data.get('models', [])]
                if self.model not in available_models:
                    logger.warning("Model not available",
                                 requested_model=self.model,
                                 available_models=available_models)
                    return False

                logger.info("Ollama connection verified",
                          model=self.model,
                          available_models=len(available_models))
                return True

        except Exception as e:
            logger.error("Failed to connect to Ollama", error=str(e))
            return False

    async def generate_completion(
        self,
        prompt: str,
        system_message: str = "",
        max_tokens: int = None,
        temperature: float = None
    ) -> str:
        """
        Gera completion usando Ollama.

        Args:
            prompt: Prompt do usuário
            system_message: Mensagem de sistema (contexto)
            max_tokens: Máximo de tokens na resposta
            temperature: Controle de criatividade (0.0 = determinístico)

        Returns:
            Texto gerado pelo modelo
        """
        start_time = time.time()

        try:
            await self.initialize()

            # Preparar payload
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature or settings.ollama.temperature,
                    "num_predict": max_tokens or settings.ollama.max_tokens,
                }
            }

            if system_message:
                payload["system"] = system_message

            # Fazer requisição
            async with self.session.post(
                f"{self.base_url}/api/generate",
                json=payload
            ) as response:

                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Ollama API error: {response.status} - {error_text}")

                result = await response.json()

                if 'response' not in result:
                    raise Exception("Invalid response from Ollama API")

                generated_text = result['response'].strip()

                # Log performance
                duration = time.time() - start_time
                log_performance("ollama_completion", duration,
                              tokens=len(generated_text.split()),
                              model=self.model)

                logger.info("Ollama completion generated",
                          duration_seconds=duration,
                          tokens=len(generated_text.split()))

                return generated_text

        except Exception as e:
            duration = time.time() - start_time
            logger.error("Ollama completion failed",
                        error=str(e),
                        duration_seconds=duration)
            raise

    async def analyze_tsql_semantic(
        self,
        sql_content: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Analisa T-SQL usando IA para extrair contexto semântico.

        Args:
            sql_content: Conteúdo T-SQL a ser analisado
            context: Contexto adicional da análise estrutural

        Returns:
            Análise semântica do código
        """
        start_time = time.time()

        try:
            # Preparar contexto
            base_context = context or {}
            procedure_name = base_context.get('procedure_name', 'unknown')
            complexity_score = base_context.get('complexity_score', 0)

            # Criar prompt específico para análise T-SQL
            system_message = self._create_tsql_analysis_prompt()

            user_prompt = f"""
Analise o seguinte código T-SQL e forneça insights semânticos:

**Nome da Procedure:** {procedure_name}
**Complexidade:** {complexity_score}/100
**Linhas de Código:** {len(sql_content.split(chr(10)))}

**Código T-SQL:**
```sql
{sql_content[:4000]}{"..." if len(sql_content) > 4000 else ""}
```

Forneça análise focando em:
1. Propósito geral da procedure
2. Regras de negócio identificadas
3. Padrões específicos de seguros
4. Possíveis melhorias ou problemas
5. Sugestões de refatoração

Responda em formato JSON estruturado.
"""

            # Gerar análise
            response = await self.generate_completion(
                prompt=user_prompt,
                system_message=system_message,
                temperature=0.1  # Baixa temperatura para análise técnica precisa
            )

            # Tentar fazer parse do JSON
            try:
                # Extrair JSON da resposta (pode conter texto adicional)
                json_start = response.find('{')
                json_end = response.rfind('}') + 1

                if json_start >= 0 and json_end > json_start:
                    json_text = response[json_start:json_end]
                    analysis_result = json.loads(json_text)

                    # Adicionar metadados
                    analysis_result['_metadata'] = {
                        'model_used': self.model,
                        'analysis_timestamp': time.time(),
                        'input_length': len(sql_content),
                        'complexity_score': complexity_score
                    }

                    duration = time.time() - start_time
                    logger.info("T-SQL semantic analysis completed",
                              duration_seconds=duration,
                              procedure_name=procedure_name)

                    return analysis_result

                else:
                    # Fallback: retornar resposta como texto
                    logger.warning("Could not parse JSON response from Ollama")
                    return {
                        'raw_analysis': response,
                        'analysis_type': 'text_fallback',
                        '_metadata': {
                            'model_used': self.model,
                            'parse_error': 'JSON not found in response'
                        }
                    }

            except json.JSONDecodeError as e:
                logger.warning("JSON decode error in Ollama response", error=str(e))
                return {
                    'raw_analysis': response,
                    'parse_error': str(e),
                    '_metadata': {
                        'model_used': self.model,
                        'parse_error': 'JSON decode failed'
                    }
                }

        except Exception as e:
            duration = time.time() - start_time
            logger.error("Semantic analysis failed",
                        error=str(e),
                        duration_seconds=duration)
            raise

    async def generate_business_context(
        self,
        analysis_result: AnalysisResult
    ) -> str:
        """
        Gera contexto de negócio específico para procedures de seguros.

        Args:
            analysis_result: Resultado da análise estrutural

        Returns:
            Contexto de negócio gerado pela IA
        """
        start_time = time.time()

        try:
            # Preparar dados da análise
            context_data = {
                'procedure_name': analysis_result.procedure_name,
                'parameters': [p.name for p in analysis_result.parameters],
                'required_parameters': analysis_result.required_parameters,
                'tables': [t.name for t in analysis_result.tables_referenced],
                'temporary_tables': analysis_result.temporary_tables,
                'return_codes': analysis_result.return_codes,
                'business_rules_count': len(analysis_result.business_rules)
            }

            system_message = """Você é um especialista em sistemas ERP de seguros.
Analise procedures T-SQL e forneça contexto de negócio específico do setor."""

            user_prompt = f"""
Como especialista em ERP de seguros, analise esta procedure T-SQL:

**Dados da Análise:**
{json.dumps(context_data, indent=2, ensure_ascii=False)}

**Códigos de Retorno Encontrados:** {', '.join(analysis_result.return_codes)}

Forneça contexto de negócio específico focando em:
1. Qual é o propósito desta procedure no contexto de seguros?
2. Quais processos de negócio ela apoia?
3. Quais são as regras de negócio mais importantes?
4. Há padrões específicos do setor sendo implementados?

Seja específico e use terminologia técnica apropriada para sistemas de seguros.
"""

            response = await self.generate_completion(
                prompt=user_prompt,
                system_message=system_message,
                temperature=0.2
            )

            duration = time.time() - start_time
            log_performance("business_context_generation", duration,
                          procedure=analysis_result.procedure_name)

            logger.info("Business context generated",
                      duration_seconds=duration,
                      procedure=analysis_result.procedure_name)

            return response.strip()

        except Exception as e:
            duration = time.time() - start_time
            logger.error("Business context generation failed",
                        error=str(e),
                        duration_seconds=duration)
            return f"Erro ao gerar contexto de negócio: {str(e)}"

    async def generate_suggestions(
        self,
        analysis_result: AnalysisResult,
        suggestion_type: str = "general"
    ) -> List[str]:
        """
        Gera sugestões de melhoria baseadas na análise.

        Args:
            analysis_result: Resultado da análise
            suggestion_type: Tipo de sugestão (general, performance, security, refactoring)

        Returns:
            Lista de sugestões
        """
        start_time = time.time()

        try:
            # Preparar contexto para sugestões
            context = {
                'procedure_name': analysis_result.procedure_name,
                'complexity_score': analysis_result.complexity_score,
                'performance_issues': len(analysis_result.performance_issues),
                'security_issues': len(analysis_result.security_issues),
                'temporary_tables': len(analysis_result.temporary_tables),
                'transaction_count': analysis_result.transaction_count
            }

            # Prompts específicos por tipo de sugestão
            prompts = {
                'general': self._create_general_suggestions_prompt(),
                'performance': self._create_performance_suggestions_prompt(),
                'security': self._create_security_suggestions_prompt(),
                'refactoring': self._create_refactoring_suggestions_prompt()
            }

            system_message = prompts.get(suggestion_type, prompts['general'])

            user_prompt = f"""
Gere sugestões de melhoria para esta procedure T-SQL:

**Dados da Procedure:**
{json.dumps(context, indent=2, ensure_ascii=False)}

**Issues de Performance:** {len(analysis_result.performance_issues)}
**Issues de Segurança:** {len(analysis_result.security_issues)}

Liste sugestões específicas e acionáveis.
"""

            response = await self.generate_completion(
                prompt=user_prompt,
                system_message=system_message,
                temperature=0.3
            )

            # Processar resposta em lista de sugestões
            suggestions = self._parse_suggestions_from_response(response)

            duration = time.time() - start_time
            log_performance("suggestions_generation", duration,
                          suggestion_type=suggestion_type,
                          count=len(suggestions))

            logger.info("Suggestions generated",
                      duration_seconds=duration,
                      suggestion_type=suggestion_type,
                      count=len(suggestions))

            return suggestions

        except Exception as e:
            duration = time.time() - start_time
            logger.error("Suggestions generation failed",
                        error=str(e),
                        duration_seconds=duration)
            return [f"Erro ao gerar sugestões: {str(e)}"]

    def _create_tsql_analysis_prompt(self) -> str:
        """Cria prompt específico para análise T-SQL."""
        return """
Você é um especialista em análise de código T-SQL para sistemas ERP de seguros.

Sua tarefa é analisar procedures T-SQL e fornecer insights técnicos e de negócio.

**Diretrizes:**
1. Foque em aspectos técnicos: estrutura, performance, segurança
2. Identifique padrões específicos de sistemas de seguros
3. Considere contexto de negócio: sinistro, apólice, beneficiários
4. Seja específico e técnico em suas análises
5. Responda sempre em formato JSON estruturado

**Formato de Resposta JSON:**
{
  "technical_purpose": "Descrição técnica do propósito",
  "business_context": "Contexto de negócio específico",
  "key_patterns": ["padrão1", "padrão2"],
  "complexity_assessment": "Análise de complexidade",
  "potential_issues": ["issue1", "issue2"],
  "improvement_suggestions": ["sugestão1", "sugestão2"]
}
"""

    def _create_general_suggestions_prompt(self) -> str:
        """Cria prompt para sugestões gerais."""
        return """
Você é um especialista em desenvolvimento T-SQL e sistemas ERP.

Gere sugestões práticas e acionáveis para melhorar procedures T-SQL.

**Foque em:**
1. Melhores práticas de desenvolvimento
2. Performance e otimização
3. Manutenibilidade e legibilidade
4. Padrões específicos de seguros
5. Segurança e robustez

Liste cada sugestão claramente e justifique brevemente.
"""

    def _create_performance_suggestions_prompt(self) -> str:
        """Cria prompt para sugestões de performance."""
        return """
Você é um especialista em performance de banco de dados SQL Server.

Analise procedures T-SQL e identifique oportunidades de otimização de performance.

**Aspectos a considerar:**
1. Uso eficiente de índices
2. Otimização de consultas complexas
3. Gerenciamento de tabelas temporárias
4. Estrutura de transações
5. Uso de recursos (CPU, memória, I/O)

Forneça sugestões específicas e mensuráveis.
"""

    def _create_security_suggestions_prompt(self) -> str:
        """Cria prompt para sugestões de segurança."""
        return """
Você é um especialista em segurança de aplicações e banco de dados.

Analise procedures T-SQL sob perspectiva de segurança e compliance.

**Aspectos críticos:**
1. Prevenção de SQL injection
2. Controle de acesso e permissões
3. Tratamento seguro de dados sensíveis
4. Validação de entrada de dados
5. Auditoria e logging de segurança

Identifique vulnerabilidades e sugira correções específicas.
"""

    def _create_refactoring_suggestions_prompt(self) -> str:
        """Cria prompt para sugestões de refatoração."""
        return """
Você é um especialista em refatoração e design de código T-SQL.

Analise procedures complexas e sugira melhorias estruturais.

**Foque em:**
1. Separação de responsabilidades
2. Redução de complexidade ciclomática
3. Melhoria de legibilidade
4. Facilitação de manutenção
5. Reutilização de código

Sugira refatorações práticas e graduais.
"""

    def _parse_suggestions_from_response(self, response: str) -> List[str]:
        """Faz parse da resposta da IA em lista de sugestões."""
        suggestions = []

        # Tentar dividir por linhas ou números
        lines = response.split('\n')

        for line in lines:
            line = line.strip()
            # Procurar por padrões de lista: números, bullets, etc.
            if (line.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.'))
                or line.startswith(('-', '•', '*'))
                or line.startswith(('Sugestão', 'Recomendação', 'Dica'))):

                # Limpar marcadores
                clean_line = re.sub(r'^[\d\.\-\•\*\s]*', '', line)
                clean_line = re.sub(r'^(Sugestão|Recomendação|Dica)[:\s]*', '', clean_line, flags=re.IGNORECASE)

                if clean_line and len(clean_line) > 10:  # Sugestões significativas
                    suggestions.append(clean_line.strip())

        # Se não encontrou sugestões estruturadas, dividir por sentenças
        if not suggestions:
            sentences = re.split(r'[.!?]+', response)
            for sentence in sentences:
                sentence = sentence.strip()
                if (len(sentence) > 20 and
                    any(word in sentence.lower() for word in ['suger', 'recomend', 'melhor', 'otimiz', 'refator'])):
                    suggestions.append(sentence)

        return suggestions[:10]  # Limitar a 10 sugestões

    async def get_model_info(self) -> Dict[str, Any]:
        """Obtém informações sobre o modelo carregado."""
        try:
            await self.initialize()

            async with self.session.get(f"{self.base_url}/api/show") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return {"error": f"Failed to get model info: {response.status}"}

        except Exception as e:
            logger.error("Failed to get model info", error=str(e))
            return {"error": str(e)}


# Instância global do cliente
ollama_client = OllamaClient()