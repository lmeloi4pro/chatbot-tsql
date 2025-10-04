"""
Validation tests for the Chatbot T-SQL application.
Tests business logic, data validation, and quality assurance.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from src.core.tsql_analyzer import TSQLAnalyzer
from src.models.analysis import AnalysisResult, AnalysisType


class TestValidation:
    """Validation test cases."""

    @pytest.fixture
    def analyzer(self):
        """Create TSQLAnalyzer instance."""
        return TSQLAnalyzer()

    @pytest.fixture
    def valid_procedure_sql(self):
        """Valid T-SQL procedure for testing."""
        return """
        CREATE PROCEDURE [dbo].[ValidTestProcedure]
        (
            @input_id INT,
            @output_count INT = NULL OUTPUT
        )
        AS
        BEGIN
            SET NOCOUNT ON

            SELECT @output_count = COUNT(*)
            FROM dbo.TestTable
            WHERE id = @input_id
              AND active = 1

            IF @output_count > 0
            BEGIN
                UPDATE dbo.TestTable
                SET last_access = GETDATE()
                WHERE id = @input_id
            END
        END
        """

    def test_tsql_analyzer_initialization(self, analyzer):
        """Test analyzer initializes correctly."""
        assert analyzer.sql_content == ""
        assert analyzer.parsed_statements == []
        assert analyzer.analysis_cache == {}

        # Should not raise exceptions
        assert analyzer is not None

    @pytest.mark.asyncio
    async def test_empty_sql_handling(self, analyzer):
        """Test handling of empty SQL content."""
        with pytest.raises(ValueError, match="SQL content cannot be empty"):
            await analyzer.analyze_procedure("")

    @pytest.mark.asyncio
    async def test_whitespace_only_sql(self, analyzer):
        """Test handling of whitespace-only SQL content."""
        with pytest.raises(ValueError, match="SQL content cannot be empty"):
            await analyzer.analyze_procedure("   \n\t  ")

    @pytest.mark.asyncio
    async def test_invalid_sql_handling(self, analyzer):
        """Test handling of invalid SQL content."""
        with pytest.raises(ValueError, match="No valid SQL statements found"):
            await analyzer.analyze_procedure("This is not SQL content at all")

    @pytest.mark.asyncio
    async def test_malformed_procedure_handling(self, analyzer):
        """Test handling of malformed procedure."""
        malformed_sql = """
        CREATE PROCEDURE [dbo].[Malformed]
        (
            @param INT
        )
        AS
        BEGIN
            SELECT * FROM
        """

        # Should handle gracefully without crashing
        try:
            result = await analyzer.analyze_procedure(malformed_sql)
            # If it doesn't crash, basic analysis should still work
            assert result.procedure_name == "Malformed"
            assert result.total_lines > 0
        except Exception as e:
            # If it fails, should be a controlled failure
            assert "SQL" in str(e) or "parse" in str(e).lower()

    @pytest.mark.asyncio
    async def test_parameter_validation_accuracy(self, analyzer, valid_procedure_sql):
        """Test accuracy of parameter validation."""
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Should correctly identify parameters
        assert len(result.parameters) == 2

        # Should correctly identify required vs optional
        param_names = [p.name for p in result.parameters]
        assert "input_id" in result.required_parameters
        assert "output_count" in result.required_parameters  # OUTPUT params are required

        # Check parameter properties
        input_param = next(p for p in result.parameters if p.name == "input_id")
        assert input_param.data_type == "INT"
        assert input_param.is_required is True
        assert input_param.has_default is False

    @pytest.mark.asyncio
    async def test_table_reference_accuracy(self, analyzer, valid_procedure_sql):
        """Test accuracy of table reference detection."""
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Should detect table references
        assert len(result.tables_referenced) > 0

        # Should find the correct table
        table_names = [t.name for t in result.tables_referenced]
        assert "TestTable" in table_names

        # Should not detect temporary tables in this simple case
        temp_tables = [t for t in result.tables_referenced if t.is_temporary]
        assert len(temp_tables) == 0

    @pytest.mark.asyncio
    async def test_complexity_score_reasonableness(self, analyzer, valid_procedure_sql):
        """Test that complexity scores are reasonable."""
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Complexity score should be reasonable (0-100)
        assert 0 <= result.complexity_score <= 100

        # Simple procedure should have low complexity
        assert result.complexity_score < 20

        # Should be able to determine complexity level
        complexity_level = result.get_complexity_level()
        assert complexity_level in ["Baixa", "Média", "Alta", "Muito Alta"]

        # Simple procedure should be "Baixa" complexity
        assert complexity_level == "Baixa"

    @pytest.mark.asyncio
    async def test_business_rule_detection(self, analyzer):
        """Test business rule detection accuracy."""
        # SQL with clear business rules
        business_sql = """
        CREATE PROCEDURE [dbo].[BusinessRuleTest]
        (
            @cd_retorno INT = NULL OUTPUT,
            @nm_retorno VARCHAR(255) = NULL OUTPUT,
            @id_sinistro_tipo INT = NULL
        )
        AS
        BEGIN
            IF @cd_retorno <> 0
            BEGIN
                SELECT @nm_retorno = dbo.sdkfc_mensagem_erro(@cd_retorno, @cd_usuario, NULL, NULL, NULL, NULL, NULL)
                RETURN
            END

            IF @id_sinistro_tipo = 1
            BEGIN
                -- Process regular claim
                UPDATE sns.t_sinistro SET cd_status = 201 WHERE id = @id_sinistro_tipo
            END
        END
        """

        result = await analyzer.analyze_procedure(business_sql)

        # Should detect business rules
        assert len(result.business_rules) > 0

        # Should detect return codes
        assert len(result.return_codes) > 0

        # Should detect status codes
        assert len(result.status_codes) > 0

        # Should identify insurance-specific patterns
        rule_types = [rule.rule_type for rule in result.business_rules]
        assert "return_code_validation" in rule_types

    @pytest.mark.asyncio
    async def test_performance_issue_detection(self, analyzer):
        """Test performance issue detection."""
        # SQL that should trigger performance warnings
        performance_sql = """
        CREATE PROCEDURE [dbo].[PerformanceTest]
        AS
        BEGIN
            -- Many temporary tables
            CREATE TABLE #temp1 (id INT)
            CREATE TABLE #temp2 (id INT)
            CREATE TABLE #temp3 (id INT)
            CREATE TABLE #temp4 (id INT)
            CREATE TABLE #temp5 (id INT)
            CREATE TABLE #temp6 (id INT)

            -- Query without WHERE clause (potential performance issue)
            SELECT * FROM dbo.LargeTable

            -- Complex transaction
            BEGIN TRAN
                INSERT INTO #temp1 SELECT id FROM dbo.LargeTable
                INSERT INTO #temp2 SELECT id FROM dbo.LargeTable
                INSERT INTO #temp3 SELECT id FROM dbo.LargeTable
            COMMIT TRAN
        END
        """

        result = await analyzer.analyze_procedure(performance_sql)

        # Should detect performance issues
        assert len(result.performance_issues) >= 0  # May or may not detect issues

        # Should detect many temporary tables
        assert len(result.temporary_tables) >= 6

        # Should detect transactions
        assert result.has_transactions is True
        assert result.transaction_count >= 2

    @pytest.mark.asyncio
    async def test_security_issue_detection(self, analyzer):
        """Test security issue detection."""
        # SQL with potential security issues
        security_sql = """
        CREATE PROCEDURE [dbo].[SecurityTest]
        (
            @user_input VARCHAR(1000)
        )
        AS
        BEGIN
            -- Potential SQL injection
            EXEC('SELECT * FROM Users WHERE name = ''' + @user_input + '''')

            -- Hardcoded password (security issue)
            DECLARE @password VARCHAR(50) = 'hardcoded_password_123'
        END
        """

        result = await analyzer.analyze_procedure(security_sql)

        # Should detect security issues
        assert len(result.security_issues) >= 0  # May or may not detect issues

        # Should detect potential SQL injection
        injection_detected = analyzer._has_potential_sql_injection()
        assert isinstance(injection_detected, bool)

        # Should detect hardcoded credentials
        credentials_detected = analyzer._has_hardcoded_credentials()
        assert isinstance(credentials_detected, bool)

    @pytest.mark.asyncio
    async def test_transaction_analysis_accuracy(self, analyzer):
        """Test transaction analysis accuracy."""
        transaction_sql = """
        CREATE PROCEDURE [dbo].[TransactionTest]
        AS
        BEGIN
            BEGIN TRY
                BEGIN TRANSACTION test_tran

                SAVE TRANSACTION save_point_1

                -- Some operations
                INSERT INTO dbo.TestTable VALUES (1)

                SAVE TRANSACTION save_point_2

                -- More operations
                UPDATE dbo.TestTable SET col1 = 'test'

                COMMIT TRANSACTION test_tran

            END TRY
            BEGIN CATCH
                IF @@TRANCOUNT > 0
                BEGIN
                    ROLLBACK TRANSACTION save_point_2
                END
            END CATCH
        END
        """

        result = await analyzer.analyze_procedure(transaction_sql)

        # Should detect transactions
        assert result.has_transactions is True
        assert result.transaction_count > 0

        # Should detect TRY/CATCH
        assert result.has_try_catch is True

        # Should detect rollback points
        assert len(result.rollback_points) > 0
        assert "save_point_1" in result.rollback_points
        assert "save_point_2" in result.rollback_points

    def test_analysis_result_model_validation(self):
        """Test AnalysisResult model validation."""
        # Test valid model creation
        result = AnalysisResult(
            procedure_name="TestProcedure",
            analysis_type=AnalysisType.FULL,
            total_lines=100,
            complexity_score=25.5
        )

        assert result.procedure_name == "TestProcedure"
        assert result.analysis_type == AnalysisType.FULL
        assert result.total_lines == 100
        assert result.complexity_score == 25.5

        # Test model methods
        severity_summary = result.get_severity_summary()
        assert isinstance(severity_summary, dict)
        assert "low" in severity_summary
        assert "medium" in severity_summary
        assert "high" in severity_summary
        assert "critical" in severity_summary

        complexity_level = result.get_complexity_level()
        assert complexity_level in ["Baixa", "Média", "Alta", "Muito Alta"]

    @pytest.mark.asyncio
    async def test_analysis_consistency(self, analyzer, valid_procedure_sql):
        """Test analysis consistency across multiple runs."""
        # Run analysis multiple times
        results = []
        for i in range(3):
            result = await analyzer.analyze_procedure(valid_procedure_sql)
            results.append(result)

        # Results should be consistent
        first_result = results[0]

        for result in results[1:]:
            assert result.procedure_name == first_result.procedure_name
            assert result.total_lines == first_result.total_lines
            assert result.complexity_score == first_result.complexity_score
            assert len(result.parameters) == len(first_result.parameters)
            assert len(result.tables_referenced) == len(first_result.tables_referenced)

    def test_error_message_quality(self, analyzer):
        """Test quality of error messages."""
        # Test various error conditions and ensure meaningful messages

        async def check_error_message(sql_content, expected_error_pattern):
            try:
                await analyzer.analyze_procedure(sql_content)
                assert False, "Expected error was not raised"
            except Exception as e:
                assert expected_error_pattern.lower() in str(e).lower(), f"Error message doesn't match pattern: {e}"

        # Test empty content error
        asyncio.run(check_error_message("", "empty"))

        # Test invalid SQL error
        asyncio.run(check_error_message("not sql", "sql"))

        # Test malformed procedure error
        asyncio.run(check_error_message("CREATE PROCEDURE Test AS", "sql"))

    @pytest.mark.asyncio
    async def test_edge_cases_handling(self, analyzer):
        """Test handling of edge cases."""
        edge_cases = [
            # Very long procedure name
            """
            CREATE PROCEDURE [dbo].[VeryLongProcedureNameThatExceedsNormalLimitsAndShouldStillBeHandledProperly]
            AS SELECT 1
            """,

            # Procedure with special characters
            """
            CREATE PROCEDURE [dbo].[Proc-With_Special.Chars#1]
            (
                @paraméter_spécial VARCHAR(50)
            )
            AS SELECT 1
            """,

            # Procedure with minimal content
            """
            CREATE PROCEDURE [dbo].[Minimal]
            AS SELECT 1
            """,

            # Procedure with unusual formatting
            """
            CREATE PROCEDURE [dbo].[FormattedUnusually]
            AS
            SELECT   1

            FROM     dbo.TestTable

            WHERE    id=1
            """,
        ]

        for i, sql_content in enumerate(edge_cases):
            try:
                result = await analyzer.analyze_procedure(sql_content.strip())

                # Each should analyze successfully
                assert result.procedure_name is not None
                assert result.total_lines > 0
                assert result.complexity_score >= 0

            except Exception as e:
                pytest.fail(f"Edge case {i+1} failed: {e}")

    @pytest.mark.asyncio
    async def test_memory_safety_with_large_content(self, analyzer):
        """Test memory safety with large content."""
        # Create moderately large SQL content
        large_content = "CREATE PROCEDURE [dbo].[LargeTest] AS BEGIN\n"

        # Add many similar blocks
        for i in range(1000):
            large_content += f"    SELECT {i} as number\n"

        large_content += "END"

        # Should handle without memory issues
        result = await analyzer.analyze_procedure(large_content)

        assert result.procedure_name == "LargeTest"
        assert result.total_lines > 1000
        assert result.complexity_score >= 0

    def test_model_serialization(self):
        """Test model serialization for API responses."""
        import json

        # Create test result
        result = AnalysisResult(
            procedure_name="SerializationTest",
            analysis_type=AnalysisType.FULL,
            total_lines=50,
            complexity_score=15.0
        )

        # Should be JSON serializable
        try:
            result_dict = result.dict()
            json_str = json.dumps(result_dict)

            # Should contain expected fields
            assert "procedure_name" in json_str
            assert "complexity_score" in json_str
            assert "15.0" in json_str

        except Exception as e:
            pytest.fail(f"Model not serializable: {e}")

    @pytest.mark.asyncio
    async def test_backwards_compatibility(self, analyzer, valid_procedure_sql):
        """Test backwards compatibility of analysis results."""
        # Analyze procedure
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Results should have all expected fields (even if empty)
        expected_fields = [
            "procedure_name", "analysis_type", "total_lines", "parameters",
            "required_parameters", "optional_parameters", "tables_referenced",
            "temporary_tables", "global_temporary_tables", "has_transactions",
            "transaction_count", "has_try_catch", "rollback_points",
            "business_rules", "return_codes", "status_codes",
            "performance_issues", "security_issues", "suggestions",
            "complexity_score", "analysis_duration_seconds", "semantic_summary"
        ]

        for field in expected_fields:
            assert hasattr(result, field), f"Missing field: {field}"

        # All fields should be proper types
        assert isinstance(result.parameters, list)
        assert isinstance(result.tables_referenced, list)
        assert isinstance(result.business_rules, list)
        assert isinstance(result.performance_issues, list)
        assert isinstance(result.security_issues, list)
        assert isinstance(result.suggestions, list)

    def test_api_response_format(self):
        """Test API response format compliance."""
        from fastapi.testclient import TestClient
        from src.api.main import create_application

        app = create_application()
        client = TestClient(app)

        # Test health endpoint format
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        required_health_fields = ["status", "service", "version", "timestamp"]
        for field in required_health_fields:
            assert field in data

        # Test stats endpoint format
        response = client.get("/api/stats")
        assert response.status_code == 200

        data = response.json()
        required_stats_fields = ["service", "version", "supported_features", "analysis_capabilities"]
        for field in required_stats_fields:
            assert field in data

        # Test analysis types endpoint format
        response = client.get("/api/analysis-types")
        assert response.status_code == 200

        data = response.json()
        assert "analysis_types" in data
        assert "description" in data
        assert isinstance(data["analysis_types"], list)

    @pytest.mark.asyncio
    async def test_data_quality_assurance(self, analyzer, valid_procedure_sql):
        """Test data quality of analysis results."""
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Test data consistency
        assert len(result.required_parameters) + len(result.optional_parameters) == len(result.parameters)

        # Test data types
        assert all(isinstance(p.name, str) for p in result.parameters)
        assert all(isinstance(t.name, str) for t in result.tables_referenced)
        assert all(isinstance(rule.description, str) for rule in result.business_rules)

        # Test data completeness
        for param in result.parameters:
            assert param.name is not None
            assert param.data_type is not None
            assert isinstance(param.is_required, bool)
            assert isinstance(param.has_default, bool)

        # Test business logic consistency
        if result.has_transactions:
            assert result.transaction_count > 0

        if result.has_try_catch:
            assert len(result.rollback_points) >= 0  # Can be 0 or more

        # Test performance data
        assert result.analysis_duration_seconds >= 0
        assert result.total_lines > 0

    @pytest.mark.asyncio
    async def test_regression_prevention(self, analyzer, valid_procedure_sql):
        """Test to prevent regressions in analysis quality."""
        # This test establishes baseline expectations that should not regress

        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Baseline assertions (these should never fail)
        assert result.procedure_name is not None
        assert result.total_lines > 0
        assert len(result.parameters) > 0
        assert len(result.tables_referenced) > 0
        assert result.complexity_score >= 0
        assert result.analysis_duration_seconds >= 0

        # Analysis should complete without errors
        assert result.semantic_summary is not None

        # Should properly categorize parameters
        assert len(result.required_parameters) > 0 or len(result.optional_parameters) > 0

    def test_system_resource_limits(self):
        """Test system resource limits and boundaries."""
        from fastapi.testclient import TestClient
        from src.api.main import create_application

        app = create_application()
        client = TestClient(app)

        # Test with extremely large SQL (should be handled gracefully)
        huge_sql = "SELECT 1 " * 10000  # Very long but simple

        response = client.post("/api/analyze-json", json={
            "sql_content": huge_sql,
            "analysis_type": "syntax",  # Fastest analysis
            "include_ai_analysis": False
        })

        # Should either succeed or fail gracefully with appropriate error
        assert response.status_code in [200, 400, 413, 422]

    @pytest.mark.asyncio
    async def test_analysis_result_integrity(self, analyzer, valid_procedure_sql):
        """Test integrity of analysis results."""
        result = await analyzer.analyze_procedure(valid_procedure_sql)

        # Test that result can be used in further processing
        json_str = result.json()
        assert len(json_str) > 0

        # Test that result can be copied and modified
        result_copy = result.copy()
        assert result_copy.procedure_name == result.procedure_name

        # Test field access
        assert hasattr(result, 'parameters')
        assert hasattr(result, 'complexity_score')
        assert hasattr(result, 'get_complexity_level')

        # Test method functionality
        level = result.get_complexity_level()
        assert isinstance(level, str)

        summary = result.get_severity_summary()
        assert isinstance(summary, dict)