"""
Advanced T-SQL Analyzer for complex stored procedures.
Handles procedures with thousands of lines, temporary tables, complex transactions,
and business-specific context for insurance ERP systems.
"""

import asyncio
import re
import time
import json
from typing import Dict, List, Optional, Set, Tuple, Any
import sqlparse
from sqlparse import sql, tokens as sql_tokens

from ..models.analysis import (
    AnalysisResult, AnalysisType, ParameterInfo, TableReference,
    BusinessRule, PerformanceIssue, SecurityIssue, AnalysisRequest
)
from .logging_config import get_logger, log_performance, log_analysis_result
from .ollama_client import ollama_client
from .config_simple import settings

logger = get_logger(__name__)


class TSQLAnalyzer:
    """
    Advanced analyzer for T-SQL stored procedures.

    Capable of analyzing:
    - Large procedures (>1000 lines)
    - Temporary tables (#table, ##global_table)
    - Complex transactions with multiple rollback points
    - TRY/CATCH error handling
    - Business context specific to insurance systems
    - Performance and security issues
    """

    def __init__(self):
        """Initialize the T-SQL analyzer."""
        self.sql_content = ""
        self.parsed_statements: List[sql.Statement] = []
        self.analysis_cache: Dict[str, Any] = {}

    async def analyze_procedure(self, sql_content: str) -> AnalysisResult:
        """
        Perform complete analysis of a T-SQL procedure.

        Args:
            sql_content: Raw T-SQL procedure content

        Returns:
            Complete analysis result
        """
        start_time = time.time()

        try:
            # Basic validation and parsing
            self.sql_content = sql_content.strip()
            if not self.sql_content:
                raise ValueError("SQL content cannot be empty")

            # Parse SQL content
            parsed = sqlparse.parse(self.sql_content)
            self.parsed_statements = parsed if parsed else []

            if not self.parsed_statements:
                raise ValueError("No valid SQL statements found")

            # Extract procedure name
            procedure_name = self._extract_procedure_name()

            # Perform comprehensive analysis
            analysis_result = AnalysisResult(
                procedure_name=procedure_name,
                analysis_type=AnalysisType.FULL,
                total_lines=len(self.sql_content.split('\n'))
            )

            # Structure analysis
            await self._analyze_structure(analysis_result)

            # Semantic analysis
            await self._analyze_semantic_context(analysis_result)

            # Business context analysis
            await self._analyze_business_context(analysis_result)

            # Performance analysis
            await self._analyze_performance(analysis_result)

            # Security analysis
            await self._analyze_security(analysis_result)

            # Calculate complexity score
            analysis_result.complexity_score = self._calculate_complexity_score(analysis_result)

            # Record analysis duration
            duration = time.time() - start_time
            analysis_result.analysis_duration_seconds = duration

            # Log results
            log_performance("tsql_analysis", duration,
                          procedure=procedure_name,
                          lines=analysis_result.total_lines,
                          complexity=analysis_result.complexity_score)

            log_analysis_result(
                procedure_name=procedure_name,
                analysis_type="full",
                success=True,
                duration=duration,
                complexity_score=analysis_result.complexity_score
            )

            return analysis_result

        except Exception as e:
            duration = time.time() - start_time
            logger.error("Analysis failed", error=str(e), duration=duration)

            log_analysis_result(
                procedure_name="unknown",
                analysis_type="full",
                success=False,
                duration=duration
            )

            raise

    def _extract_procedure_name(self) -> str:
        """Extract procedure name from SQL content."""
        # Look for CREATE PROCEDURE statement
        create_proc_pattern = r'CREATE\s+PROCEDURE\s+\[?(\w+)\]?'
        match = re.search(create_proc_pattern, self.sql_content, re.IGNORECASE)

        if match:
            return match.group(1)

        # Fallback: look for just PROCEDURE statement
        proc_pattern = r'PROCEDURE\s+\[?(\w+)\]?'
        match = re.search(proc_pattern, self.sql_content, re.IGNORECASE)

        if match:
            return match.group(1)

        return "unknown_procedure"

    async def _analyze_structure(self, result: AnalysisResult) -> None:
        """Analyze basic structure of the procedure."""
        # Extract parameters
        result.parameters = self._extract_parameters()
        result.required_parameters = [p.name for p in result.parameters if p.is_required]
        result.optional_parameters = [p.name for p in result.parameters if not p.is_required]

        # Analyze table references
        result.tables_referenced = self._extract_table_references()

        # Identify temporary tables
        temp_tables = [t for t in result.tables_referenced if t.is_temporary]
        result.temporary_tables = [t.name for t in temp_tables if not t.is_global_temporary]
        result.global_temporary_tables = [t.name for t in temp_tables if t.is_global_temporary]

        # Analyze transaction structure
        result.has_transactions = self._has_transactions()
        result.transaction_count = self._count_transactions()
        result.rollback_points = self._extract_rollback_points()

        # Check for TRY/CATCH blocks
        result.has_try_catch = self._has_try_catch_blocks()

    async def _analyze_semantic_context(self, result: AnalysisResult) -> None:
        """Analyze semantic context using AI."""
        try:
            # Try to use Ollama for semantic analysis if available
            ollama_available = await ollama_client.check_connection()

            if ollama_available and settings.analysis.enable_semantic_analysis:
                logger.info("Performing AI-powered semantic analysis")

                # Get AI analysis
                ai_analysis = await ollama_client.analyze_tsql_semantic(
                    self.sql_content,
                    context={
                        'procedure_name': result.procedure_name,
                        'complexity_score': result.complexity_score,
                        'parameters_count': len(result.parameters),
                        'tables_count': len(result.tables_referenced)
                    }
                )

                # Extract semantic summary from AI response
                if isinstance(ai_analysis, dict) and 'technical_purpose' in ai_analysis:
                    result.semantic_summary = ai_analysis.get('technical_purpose', '')

                    # Add AI-generated suggestions if available
                    if 'improvement_suggestions' in ai_analysis:
                        ai_suggestions = ai_analysis['improvement_suggestions']
                        if isinstance(ai_suggestions, list):
                            result.suggestions.extend(ai_suggestions[:3])  # Limit to 3 AI suggestions
                else:
                    # Fallback to basic analysis
                    result.semantic_summary = self._generate_semantic_summary(result)
            else:
                # Fallback to basic pattern matching
                logger.info("Using basic semantic analysis (Ollama not available)")
                result.semantic_summary = self._generate_semantic_summary(result)

        except Exception as e:
            logger.warning("Semantic analysis failed, using fallback",
                         error=str(e))
            result.semantic_summary = self._generate_semantic_summary(result)

    async def _analyze_business_context(self, result: AnalysisResult) -> None:
        """Analyze business context specific to insurance ERP."""
        # Extract business rules
        result.business_rules = self._extract_business_rules()

        # Identify return codes
        result.return_codes = self._extract_return_codes()

        # Identify status codes
        result.status_codes = self._extract_status_codes()

        # Identify validation patterns
        result.validation_patterns = self._extract_validation_patterns()

    async def _analyze_performance(self, result: AnalysisResult) -> None:
        """Analyze potential performance issues."""
        issues = []

        # Check for missing indexes (basic heuristics)
        if self._has_potential_missing_indexes():
            issues.append(PerformanceIssue(
                issue_type="missing_index",
                severity="medium",
                description="Potential missing indexes on frequently queried columns",
                suggestion="Review query patterns and consider adding appropriate indexes"
            ))

        # Check for large temporary tables
        if len(result.temporary_tables) > 5:
            issues.append(PerformanceIssue(
                issue_type="large_temp_table",
                severity="high" if len(result.temporary_tables) > 10 else "medium",
                description=f"Large number of temporary tables ({len(result.temporary_tables)})",
                suggestion="Consider consolidating temporary tables or using table variables"
            ))

        # Check for complex transactions
        if result.transaction_count > 3:
            issues.append(PerformanceIssue(
                issue_type="complex_transaction",
                severity="medium",
                description=f"Complex transaction with {result.transaction_count} operations",
                suggestion="Review transaction scope and consider breaking into smaller transactions"
            ))

        result.performance_issues = issues

    async def _analyze_security(self, result: AnalysisResult) -> None:
        """Analyze potential security issues."""
        issues = []

        # Check for potential SQL injection (basic check)
        if self._has_potential_sql_injection():
            issues.append(SecurityIssue(
                issue_type="sql_injection",
                severity="high",
                description="Potential SQL injection vulnerability in dynamic SQL",
                suggestion="Use parameterized queries instead of string concatenation"
            ))

        # Check for hardcoded sensitive data
        if self._has_hardcoded_credentials():
            issues.append(SecurityIssue(
                issue_type="hardcoded_credentials",
                severity="critical",
                description="Hardcoded credentials or sensitive data detected",
                suggestion="Move credentials to secure configuration or environment variables"
            ))

        result.security_issues = issues

    def _calculate_complexity_score(self, result: AnalysisResult) -> float:
        """Calculate complexity score based on various factors."""
        score = 0.0

        # Base score from lines of code
        lines_score = min(result.total_lines / 10, 20)  # Max 20 points for 200+ lines

        # Parameter complexity
        param_score = len(result.parameters) * 0.5

        # Table complexity
        table_score = (len(result.tables_referenced) * 0.3 +
                      len(result.temporary_tables) * 0.8 +
                      len(result.global_temporary_tables) * 1.0)

        # Transaction complexity
        transaction_score = result.transaction_count * 1.5

        # Business rule complexity
        rule_score = len(result.business_rules) * 0.7

        # Issue penalty
        issue_penalty = (len(result.performance_issues) * 0.5 +
                        len(result.security_issues) * 1.0)

        total_score = (lines_score + param_score + table_score +
                      transaction_score + rule_score + issue_penalty)

        return round(total_score, 2)

    # Helper methods for analysis
    def _extract_parameters(self) -> List[ParameterInfo]:
        """Extract procedure parameters."""
        parameters = []

        # Regex pattern for parameters in CREATE PROCEDURE statement
        param_pattern = r'@(\w+)\s+(\w+)(?:\s*=\s*([^,\)]+))?(?:|\s+OUTPUT)?'

        # Find all parameters
        matches = re.findall(param_pattern, self.sql_content, re.IGNORECASE)

        for match in matches:
            param_name, data_type, default_value = match

            # Check if it's an output parameter
            param_text = f"@{param_name}"
            is_output = "OUTPUT" in self.sql_content[
                self.sql_content.find(param_text):self.sql_content.find(param_text) + 100
            ].upper()

            parameters.append(ParameterInfo(
                name=param_name,
                data_type=data_type,
                is_output=is_output,
                has_default=default_value is not None,
                default_value=default_value
            ))

        return parameters

    def _extract_table_references(self) -> List[TableReference]:
        """Extract all table references from the procedure."""
        tables = []

        # Patterns for different table reference types
        table_patterns = [
            (r'FROM\s+\[?(\w+)\]?(?:\.\[?(\w+)\]?)?', False, False),  # Regular tables
            (r'INTO\s+\[?(\w+)\]?(?:\.\[?(\w+)\]?)?', False, False),  # INSERT targets
            (r'#(\w+)', True, False),  # Temporary tables
            (r'##(\w+)', True, True),  # Global temporary tables
        ]

        for pattern, is_temp, is_global in table_patterns:
            matches = re.findall(pattern, self.sql_content, re.IGNORECASE)

            for match in matches:
                if isinstance(match, tuple):
                    if len(match) == 2:  # Schema.table format
                        schema, table_name = match
                    else:
                        continue
                else:
                    table_name = match
                    schema = None

                tables.append(TableReference(
                    name=table_name,
                    schema=schema,
                    is_temporary=is_temp,
                    is_global_temporary=is_global
                ))

        return tables

    def _has_transactions(self) -> bool:
        """Check if procedure uses transactions."""
        transaction_keywords = ['BEGIN TRAN', 'COMMIT TRAN', 'ROLLBACK TRAN',
                              'BEGIN TRANSACTION', 'COMMIT TRANSACTION', 'ROLLBACK TRANSACTION']
        return any(keyword.upper() in self.sql_content.upper() for keyword in transaction_keywords)

    def _count_transactions(self) -> int:
        """Count transaction operations."""
        transaction_keywords = ['BEGIN TRAN', 'COMMIT TRAN', 'ROLLBACK TRAN',
                              'BEGIN TRANSACTION', 'COMMIT TRANSACTION', 'ROLLBACK TRANSACTION']
        count = 0
        for keyword in transaction_keywords:
            count += self.sql_content.upper().count(keyword.upper())
        return count

    def _extract_rollback_points(self) -> List[str]:
        """Extract rollback point names."""
        rollback_pattern = r'SAVE\s+TRAN(?:SACTION)?\s+(\w+)'
        matches = re.findall(rollback_pattern, self.sql_content, re.IGNORECASE)
        return matches

    def _has_try_catch_blocks(self) -> bool:
        """Check if procedure has TRY/CATCH blocks."""
        return 'BEGIN TRY' in self.sql_content.upper() and 'BEGIN CATCH' in self.sql_content.upper()

    def _extract_business_rules(self) -> List[BusinessRule]:
        """Extract business rules from procedure."""
        rules = []

        # Look for validation patterns specific to insurance
        validation_patterns = [
            (r'IF.*@cd_retorno\s*[<>]\s*0', 'return_code_validation', 'Validação de código de retorno'),
            (r'IF.*@nm_retorno\s*IS\s*NOT\s*NULL', 'return_message_validation', 'Validação de mensagem de retorno'),
            (r'IF.*@id_sinistro_tipo\s*=', 'sinistro_type_check', 'Verificação de tipo de sinistro'),
            (r'IF.*@cd_status_sistema\s*=', 'status_system_check', 'Verificação de status do sistema'),
            (r'IF.*nr_fase\s*[<>]=', 'phase_validation', 'Validação de fase'),
        ]

        for pattern, rule_type, description in validation_patterns:
            if re.search(pattern, self.sql_content, re.IGNORECASE):
                rules.append(BusinessRule(
                    rule_type=rule_type,
                    description=description,
                    conditions=[pattern]
                ))

        return rules

    def _extract_return_codes(self) -> List[str]:
        """Extract return codes used in the procedure."""
        return_code_pattern = r'@cd_retorno\s*=\s*(\d+)'
        matches = re.findall(return_code_pattern, self.sql_content, re.IGNORECASE)
        return list(set(matches))  # Remove duplicates

    def _extract_status_codes(self) -> List[str]:
        """Extract status codes used in the procedure."""
        status_patterns = [
            r'@cd_status_sistema\s*=\s*(\d+)',
            r'cd_sinistro_status_operacional\s*=\s*(\d+)',
            r'cd_status_operacional\s*=\s*(\d+)',
        ]

        status_codes = []
        for pattern in status_patterns:
            matches = re.findall(pattern, self.sql_content, re.IGNORECASE)
            status_codes.extend(matches)

        return list(set(status_codes))  # Remove duplicates

    def _extract_validation_patterns(self) -> List[str]:
        """Extract validation patterns from the procedure."""
        validations = []

        # Common validation patterns in insurance procedures
        validation_keywords = [
            'dbo.sdkfc_mensagem_erro',
            'ISNULL',
            'EXISTS',
            'TOP 1',
            'COUNT(*)',
            'LEN(',
        ]

        for keyword in validation_keywords:
            if keyword.upper() in self.sql_content.upper():
                validations.append(keyword)

        return validations

    def _has_potential_missing_indexes(self) -> bool:
        """Check for potential missing index issues."""
        # Look for patterns that might indicate missing indexes
        patterns = [
            r'WHERE.*\w+\s*=\s*@\w+',  # Parameter equality in WHERE
            r'JOIN.*ON.*\w+\s*=\s*@\w+',  # Parameter equality in JOIN
        ]

        for pattern in patterns:
            if re.search(pattern, self.sql_content, re.IGNORECASE):
                return True

        return False

    def _has_potential_sql_injection(self) -> bool:
        """Check for potential SQL injection vulnerabilities."""
        # Look for dynamic SQL patterns
        dangerous_patterns = [
            r"EXEC\s*\(\s*['\"].*\+.*@\w+",  # String concatenation in EXEC
            r"EXEC\s*\(\s*@\w+\s*\+\s*['\"]",  # String concatenation in EXEC
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, self.sql_content, re.IGNORECASE):
                return True

        return False

    def _has_hardcoded_credentials(self) -> bool:
        """Check for hardcoded credentials or sensitive data."""
        # Look for potential hardcoded sensitive data patterns
        sensitive_patterns = [
            r'password\s*=\s*[\'"][^\'"]+[\'"]',
            r'senha\s*=\s*[\'"][^\'"]+[\'"]',
            r'pwd\s*=\s*[\'"][^\'"]+[\'"]',
        ]

        for pattern in sensitive_patterns:
            if re.search(pattern, self.sql_content, re.IGNORECASE):
                return True

        return False

    def _generate_semantic_summary(self, result: AnalysisResult) -> str:
        """Generate semantic summary of the procedure."""
        summary_parts = [
            f"Procedure com {result.total_lines} linhas",
            f"{len(result.parameters)} parâmetros ({len(result.required_parameters)} obrigatórios)",
            f"{len(result.tables_referenced)} tabelas referenciadas",
        ]

        if result.temporary_tables:
            summary_parts.append(f"{len(result.temporary_tables)} tabelas temporárias")

        if result.has_transactions:
            summary_parts.append("Usa transações")

        if result.has_try_catch:
            summary_parts.append("Tratamento avançado de erros (TRY/CATCH)")

        return ". ".join(summary_parts)

    async def analyze_with_ai_enhancement(
        self,
        analysis_result: AnalysisResult,
        include_business_context: bool = True,
        include_suggestions: bool = True
    ) -> AnalysisResult:
        """
        Enhance analysis result with AI-powered insights.

        Args:
            analysis_result: Base analysis result
            include_business_context: Whether to generate business context
            include_suggestions: Whether to generate AI suggestions

        Returns:
            Enhanced analysis result
        """
        start_time = time.time()

        try:
            logger.info("Starting AI enhancement",
                      procedure=analysis_result.procedure_name,
                      business_context=include_business_context,
                      suggestions=include_suggestions)

            # Check if Ollama is available
            ollama_available = await ollama_client.check_connection()

            if not ollama_available:
                logger.warning("Ollama not available for AI enhancement")
                return analysis_result

            # Generate business context if requested
            if include_business_context and settings.analysis.enable_business_context:
                try:
                    business_context = await ollama_client.generate_business_context(analysis_result)
                    analysis_result.business_context_summary = business_context
                    logger.info("Business context generated successfully")
                except Exception as e:
                    logger.warning("Failed to generate business context", error=str(e))

            # Generate AI suggestions if requested
            if include_suggestions:
                try:
                    ai_suggestions = await ollama_client.generate_suggestions(
                        analysis_result,
                        suggestion_type="general"
                    )

                    # Add AI suggestions to existing suggestions
                    analysis_result.suggestions.extend(ai_suggestions[:5])  # Limit to 5 AI suggestions

                    # Remove duplicates while preserving order
                    seen = set()
                    unique_suggestions = []
                    for suggestion in analysis_result.suggestions:
                        if suggestion not in seen:
                            seen.add(suggestion)
                            unique_suggestions.append(suggestion)

                    analysis_result.suggestions = unique_suggestions[:10]  # Limit total to 10

                    logger.info("AI suggestions generated",
                              count=len(ai_suggestions))
                except Exception as e:
                    logger.warning("Failed to generate AI suggestions", error=str(e))

            duration = time.time() - start_time
            log_performance("ai_enhancement", duration,
                          procedure=analysis_result.procedure_name)

            logger.info("AI enhancement completed",
                      duration_seconds=duration,
                      procedure=analysis_result.procedure_name)

            return analysis_result

        except Exception as e:
            duration = time.time() - start_time
            logger.error("AI enhancement failed",
                        error=str(e),
                        duration_seconds=duration)
            return analysis_result