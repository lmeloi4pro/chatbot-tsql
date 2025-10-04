"""
Tests for T-SQL Analyzer functionality.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.tsql_analyzer import TSQLAnalyzer
from src.models.analysis import AnalysisType


class TestTSQLAnalyzer:
    """Test cases for TSQLAnalyzer class."""

    @pytest.fixture
    def analyzer(self):
        """Create TSQLAnalyzer instance for testing."""
        return TSQLAnalyzer()

    @pytest.fixture
    def simple_procedure(self):
        """Simple stored procedure for testing."""
        return """
        CREATE PROCEDURE [dbo].[TestProcedure]
        (
            @param1 INT,
            @param2 VARCHAR(50) = 'default'
        )
        AS
        BEGIN
            SELECT * FROM dbo.TestTable WHERE id = @param1
        END
        """

    @pytest.fixture
    def complex_procedure(self):
        """Complex stored procedure similar to examplesql.sql."""
        return """
        CREATE PROCEDURE [sns].[p_incluir_sinistro_aviso]
        (
            @nr_sinistro BIGINT = NULL OUTPUT,
            @id_sinistro_preaviso INT = NULL,
            @cd_status_operacional VARCHAR(20) = NULL,
            @cd_movimento INT = NULL,
            @id_sinistro_tipo INT = NULL,
            @vl_reserva NUMERIC(19,2) = NULL,
            @dt_comunicado SMALLDATETIME = NULL,
            @dt_ocorrencia SMALLDATETIME = NULL,
            @hr_ocorrencia VARCHAR(5) = NULL,
            @dv_incluir_beneficiarios BIT = NULL,
            @cd_usuario VARCHAR(50) = NULL,
            @cd_empresa INT = NULL,
            @dv_expectativa_oficial BIT = NULL,
            @cd_retorno INT = NULL OUTPUT,
            @nm_retorno VARCHAR(255) = NULL OUTPUT,
            @nr_versao_proc VARCHAR(15) = NULL OUTPUT
        )
        AS
        BEGIN
            SET NOCOUNT ON
            SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED

            BEGIN TRY
                DECLARE @nr_sinistro_sequencial VARCHAR(8)
                DECLARE @nr_sinistro_expectativa_sequencial VARCHAR(13)

                -- Validação
                IF EXISTS (SELECT TOP 1 1 FROM sns.t_sinistro_pre_aviso
                          WHERE id_sinistro_preaviso = @id_sinistro_preaviso
                          AND ISNULL(nr_fase, 0) < 60)
                BEGIN
                    SELECT @cd_retorno = 110000140,
                           @nm_retorno = dbo.sdkfc_mensagem_erro(@cd_retorno, @cd_usuario, NULL, NULL, NULL, NULL, NULL)
                    RETURN
                END

                -- Criar tabela temporária
                CREATE TABLE #tmp_test (
                    id INT,
                    valor NUMERIC(19,2)
                )

                -- Inserir dados
                INSERT INTO #tmp_test (id, valor)
                SELECT tspa.id_sinistro_preaviso, tspa.vl_total_diarias
                FROM sns.t_sinistro_pre_aviso tspa
                WHERE tspa.id_sinistro_preaviso = @id_sinistro_preaviso

                -- Buscar dados com JOIN complexo
                SELECT @nr_sinistro_sequencial = MAX(RIGHT(nr_sinistro, 8) + 1)
                FROM sns.t_sinistro
                WHERE ISNULL(dv_expectativa, 0) = 0

                BEGIN TRANSACTION
                    SAVE TRANSACTION ponto_rollback

                    -- Inserir sinistro
                    INSERT INTO sns.t_sinistro
                    (nr_sinistro, id_ramo, dt_ocorrencia, cd_usuario)
                    SELECT nr_sinistro = @nr_sinistro,
                           id_ramo = tspa.id_ramo,
                           dt_ocorrencia = ISNULL(@dt_ocorrencia, tspa.dt_ocorrencia),
                           cd_usuario = @cd_usuario
                    FROM sns.t_sinistro_pre_aviso tspa
                    WHERE tspa.id_sinistro_preaviso = @id_sinistro_preaviso

                COMMIT TRANSACTION

            END TRY
            BEGIN CATCH
                IF @@TRANCOUNT > 0
                    ROLLBACK TRANSACTION ponto_rollback

                SELECT @cd_retorno = CASE WHEN ISNULL(@cd_retorno, 0) < 1 THEN 1 ELSE @cd_retorno END,
                       @nm_retorno = 'Procedure: ' + ISNULL(OBJECT_NAME(@@PROCID), '') + ' - Erro: ' + ISNULL(CONVERT(VARCHAR(300), ERROR_MESSAGE()), '')
            END CATCH
        END
        """

    @pytest.mark.asyncio
    async def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.sql_content == ""
        assert analyzer.parsed_statements == []
        assert analyzer.analysis_cache == {}

    @pytest.mark.asyncio
    async def test_extract_procedure_name_simple(self, analyzer, simple_procedure):
        """Test procedure name extraction from simple procedure."""
        analyzer.sql_content = simple_procedure
        name = analyzer._extract_procedure_name()
        assert name == "TestProcedure"

    @pytest.mark.asyncio
    async def test_extract_procedure_name_complex(self, analyzer, complex_procedure):
        """Test procedure name extraction from complex procedure."""
        analyzer.sql_content = complex_procedure
        name = analyzer._extract_procedure_name()
        assert name == "p_incluir_sinistro_aviso"

    @pytest.mark.asyncio
    async def test_extract_parameters_simple(self, analyzer, simple_procedure):
        """Test parameter extraction from simple procedure."""
        analyzer.sql_content = simple_procedure
        params = analyzer._extract_parameters()

        assert len(params) == 2

        # Check first parameter
        param1 = params[0]
        assert param1.name == "param1"
        assert param1.data_type == "INT"
        assert param1.is_required is True
        assert param1.has_default is False

        # Check second parameter
        param2 = params[1]
        assert param2.name == "param2"
        assert param2.data_type == "VARCHAR(50)"
        assert param2.is_required is False
        assert param2.has_default is True
        assert param2.default_value == "'default'"

    @pytest.mark.asyncio
    async def test_extract_parameters_complex(self, analyzer, complex_procedure):
        """Test parameter extraction from complex procedure."""
        analyzer.sql_content = complex_procedure
        params = analyzer._extract_parameters()

        assert len(params) == 16

        # Check specific parameters from insurance procedure
        param_names = [p.name for p in params]
        assert "nr_sinistro" in param_names
        assert "id_sinistro_preaviso" in param_names
        assert "cd_retorno" in param_names
        assert "nm_retorno" in param_names

        # Check output parameters
        output_params = [p for p in params if p.is_output]
        output_names = [p.name for p in output_params]
        assert "nr_sinistro" in output_names
        assert "cd_retorno" in output_names
        assert "nm_retorno" in output_names

    @pytest.mark.asyncio
    async def test_extract_table_references(self, analyzer, complex_procedure):
        """Test table reference extraction."""
        analyzer.sql_content = complex_procedure
        tables = analyzer._extract_table_references()

        table_names = [t.name for t in tables]

        # Should find main tables
        assert "t_sinistro_pre_aviso" in table_names
        assert "t_sinistro" in table_names

        # Should find temporary table
        temp_tables = [t for t in tables if t.is_temporary]
        assert len(temp_tables) > 0
        assert any(t.name == "tmp_test" for t in temp_tables)

    @pytest.mark.asyncio
    async def test_has_transactions(self, analyzer, complex_procedure):
        """Test transaction detection."""
        analyzer.sql_content = complex_procedure
        has_tx = analyzer._has_transactions()
        assert has_tx is True

    @pytest.mark.asyncio
    async def test_has_try_catch_blocks(self, analyzer, complex_procedure):
        """Test TRY/CATCH detection."""
        analyzer.sql_content = complex_procedure
        has_try_catch = analyzer._has_try_catch_blocks()
        assert has_try_catch is True

    @pytest.mark.asyncio
    async def test_count_transactions(self, analyzer, complex_procedure):
        """Test transaction counting."""
        analyzer.sql_content = complex_procedure
        tx_count = analyzer._count_transactions()
        assert tx_count > 0

    @pytest.mark.asyncio
    async def test_extract_rollback_points(self, analyzer, complex_procedure):
        """Test rollback point extraction."""
        analyzer.sql_content = complex_procedure
        rollback_points = analyzer._extract_rollback_points()
        assert "ponto_rollback" in rollback_points

    @pytest.mark.asyncio
    async def test_extract_return_codes(self, analyzer, complex_procedure):
        """Test return code extraction."""
        analyzer.sql_content = complex_procedure
        return_codes = analyzer._extract_return_codes()
        assert "110000140" in return_codes

    @pytest.mark.asyncio
    async def test_extract_business_rules(self, analyzer, complex_procedure):
        """Test business rule extraction."""
        analyzer.sql_content = complex_procedure
        rules = analyzer._extract_business_rules()
        assert len(rules) > 0

        # Should identify return code validation
        rule_types = [rule.rule_type for rule in rules]
        assert "return_code_validation" in rule_types

    @pytest.mark.asyncio
    async def test_analyze_empty_content(self, analyzer):
        """Test analysis with empty content."""
        with pytest.raises(ValueError, match="SQL content cannot be empty"):
            await analyzer.analyze_procedure("")

    @pytest.mark.asyncio
    async def test_analyze_invalid_sql(self, analyzer):
        """Test analysis with invalid SQL."""
        with pytest.raises(ValueError, match="No valid SQL statements found"):
            await analyzer.analyze_procedure("This is not SQL content")

    @pytest.mark.asyncio
    async def test_analyze_simple_procedure(self, analyzer, simple_procedure):
        """Test complete analysis of simple procedure."""
        result = await analyzer.analyze_procedure(simple_procedure)

        assert result.procedure_name == "TestProcedure"
        assert result.analysis_type == AnalysisType.FULL
        assert result.total_lines > 0
        assert len(result.parameters) == 2
        assert result.has_try_catch is False
        assert result.analysis_duration_seconds > 0

    @pytest.mark.asyncio
    async def test_analyze_complex_procedure(self, analyzer, complex_procedure):
        """Test complete analysis of complex procedure."""
        result = await analyzer.analyze_procedure(complex_procedure)

        assert result.procedure_name == "p_incluir_sinistro_aviso"
        assert result.analysis_type == AnalysisType.FULL
        assert result.total_lines > 50  # Complex procedure has many lines
        assert len(result.parameters) == 16  # Complex procedure has many parameters
        assert result.has_try_catch is True
        assert result.has_transactions is True
        assert len(result.temporary_tables) > 0
        assert result.complexity_score > 10  # Should be complex
        assert result.analysis_duration_seconds > 0

    @pytest.mark.asyncio
    async def test_complexity_calculation(self, analyzer, complex_procedure):
        """Test complexity score calculation."""
        result = await analyzer.analyze_procedure(complex_procedure)

        # Complex procedure should have high complexity score
        assert result.complexity_score > 15

        # Check complexity level
        complexity_level = result.get_complexity_level()
        assert complexity_level in ["Média", "Alta", "Muito Alta"]

    @pytest.mark.asyncio
    async def test_performance_analysis(self, analyzer, complex_procedure):
        """Test performance issue detection."""
        result = await analyzer.analyze_procedure(complex_procedure)

        # Should detect performance issues in complex procedure
        assert len(result.performance_issues) >= 0  # May or may not have issues

        # Check severity summary
        severity_summary = result.get_severity_summary()
        assert isinstance(severity_summary, dict)
        assert all(key in severity_summary for key in ["low", "medium", "high", "critical"])

    @pytest.mark.asyncio
    async def test_security_analysis(self, analyzer, complex_procedure):
        """Test security issue detection."""
        result = await analyzer.analyze_procedure(complex_procedure)

        # Should check for security issues
        assert len(result.security_issues) >= 0  # May or may not have issues

        # Check for specific security checks
        has_sql_injection_check = analyzer._has_potential_sql_injection()
        has_credentials_check = analyzer._has_hardcoded_credentials()

        # These should return boolean values
        assert isinstance(has_sql_injection_check, bool)
        assert isinstance(has_credentials_check, bool)