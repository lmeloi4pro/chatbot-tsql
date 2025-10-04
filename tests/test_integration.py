"""
Integration tests for the complete Chatbot T-SQL application.
Tests the interaction between all components: API, analyzer, AI, and models.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import json
import tempfile
import os

from src.api.main import create_application
from src.core.tsql_analyzer import TSQLAnalyzer
from src.models.analysis import AnalysisType, AnalysisResult


class TestIntegration:
    """Integration tests for the complete application."""

    @pytest.fixture
    def app(self):
        """Create FastAPI test application."""
        return create_application()

    @pytest.fixture
    def client(self, app):
        """Create test client."""
        from fastapi.testclient import TestClient
        return TestClient(app)

    @pytest.fixture
    def sample_sql_content(self):
        """Sample T-SQL content for testing."""
        return """
        CREATE PROCEDURE [dbo].[TestProcedure]
        (
            @param1 INT,
            @param2 VARCHAR(50) = 'default',
            @output_param INT = NULL OUTPUT
        )
        AS
        BEGIN
            SET NOCOUNT ON

            DECLARE @temp_var INT

            IF @param1 > 0
            BEGIN
                SELECT @temp_var = COUNT(*)
                FROM dbo.TestTable
                WHERE id = @param1

                IF @temp_var > 0
                BEGIN
                    UPDATE dbo.TestTable
                    SET name = @param2
                    WHERE id = @param1

                    SET @output_param = @@ROWCOUNT
                END
            END
        END
        """

    @pytest.fixture
    def complex_sql_content(self):
        """Complex T-SQL content similar to examplesql.sql."""
        return """
        CREATE PROCEDURE [sns].[p_test_complex]
        (
            @id_input INT = NULL,
            @cd_retorno INT = NULL OUTPUT,
            @nm_retorno VARCHAR(255) = NULL OUTPUT
        )
        AS
        BEGIN
            SET NOCOUNT ON

            BEGIN TRY
                DECLARE @temp_id INT

                CREATE TABLE #temp_results (id INT, valor NUMERIC(19,2))

                IF @id_input IS NOT NULL
                BEGIN
                    INSERT INTO #temp_results (id, valor)
                    SELECT id, valor
                    FROM sns.t_main_table
                    WHERE id_tipo = @id_input
                      AND fl_ativo = 1

                    SELECT @cd_retorno = 0,
                           @nm_retorno = 'Processamento realizado com sucesso'
                END
                ELSE
                BEGIN
                    SELECT @cd_retorno = 110000001,
                           @nm_retorno = 'Parâmetro obrigatório não informado'
                END

            END TRY
            BEGIN CATCH
                SELECT @cd_retorno = CASE WHEN ISNULL(@cd_retorno, 0) < 1 THEN 1 ELSE @cd_retorno END,
                       @nm_retorno = 'Erro: ' + ISNULL(ERROR_MESSAGE(), '')
            END CATCH
        END
        """

    @pytest.mark.asyncio
    async def test_tsql_analyzer_basic_functionality(self, sample_sql_content):
        """Test basic T-SQL analyzer functionality."""
        analyzer = TSQLAnalyzer()

        result = await analyzer.analyze_procedure(sample_sql_content)

        # Validate basic result structure
        assert result.procedure_name == "TestProcedure"
        assert result.analysis_type == AnalysisType.FULL
        assert result.total_lines > 0
        assert result.analysis_duration_seconds > 0

        # Validate parameter analysis
        assert len(result.parameters) == 3
        assert len(result.required_parameters) == 2  # param1 and output_param
        assert len(result.optional_parameters) == 1  # param2

        # Validate table analysis
        assert len(result.tables_referenced) > 0
        assert any(table.name == "TestTable" for table in result.tables_referenced)

        # Validate complexity score
        assert result.complexity_score >= 0
        assert result.complexity_score <= 100

    @pytest.mark.asyncio
    async def test_tsql_analyzer_complex_procedure(self, complex_sql_content):
        """Test analyzer with complex procedure similar to examplesql.sql."""
        analyzer = TSQLAnalyzer()

        result = await analyzer.analyze_procedure(complex_sql_content)

        # Validate complex procedure analysis
        assert result.procedure_name == "p_test_complex"
        assert result.total_lines > 20

        # Should detect TRY/CATCH
        assert result.has_try_catch is True

        # Should detect temporary tables
        assert len(result.temporary_tables) > 0
        assert "temp_results" in result.temporary_tables

        # Should detect business rules
        assert len(result.business_rules) > 0

        # Should detect return codes
        assert len(result.return_codes) > 0
        assert "110000001" in result.return_codes

        # Complexity should be higher for complex procedure
        assert result.complexity_score > 5

    def test_api_health_endpoint(self, client):
        """Test API health check endpoint."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert data["service"] == "Chatbot T-SQL I4PRO"
        assert data["version"] == "1.0.0"

    def test_api_analyze_json_endpoint(self, client, sample_sql_content):
        """Test JSON analysis endpoint."""
        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full",
            "include_ai_analysis": False,
            "include_business_context": True,
            "include_performance_analysis": True,
            "include_security_analysis": True
        }

        response = client.post("/api/analyze-json", json=request_data)

        assert response.status_code == 200
        data = response.json()

        # Validate response structure
        assert data["procedure_name"] == "TestProcedure"
        assert data["analysis_type"] == "full"
        assert "parameters" in data
        assert "tables_referenced" in data
        assert "complexity_score" in data
        assert data["total_lines"] > 0

    def test_api_analyze_file_upload(self, client, sample_sql_content):
        """Test file upload analysis endpoint."""
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sql', delete=False) as f:
            f.write(sample_sql_content)
            temp_file_path = f.name

        try:
            with open(temp_file_path, 'rb') as f:
                response = client.post(
                    "/api/analyze",
                    files={"file": ("test.sql", f, "text/plain")}
                )

            assert response.status_code == 200
            data = response.json()

            # Validate response
            assert data["procedure_name"] == "TestProcedure"
            assert "parameters" in data

        finally:
            # Clean up temporary file
            os.unlink(temp_file_path)

    def test_api_invalid_file_type(self, client):
        """Test API with invalid file type."""
        # Create temporary text file (not .sql)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is not SQL content")
            temp_file_path = f.name

        try:
            with open(temp_file_path, 'rb') as f:
                response = client.post(
                    "/api/analyze",
                    files={"file": ("test.txt", f, "text/plain")}
                )

            # Should return 400 for invalid file type
            assert response.status_code == 400

        finally:
            os.unlink(temp_file_path)

    def test_api_empty_content(self, client):
        """Test API with empty content."""
        request_data = {
            "sql_content": "",
            "analysis_type": "full"
        }

        response = client.post("/api/analyze-json", json=request_data)

        # Should return 422 for validation error
        assert response.status_code == 422

    def test_api_large_file(self, client):
        """Test API with file that exceeds size limit."""
        # Create a large SQL file (>5MB)
        large_content = "SELECT * FROM large_table;\n" * 200000  # ~6MB

        with tempfile.NamedTemporaryFile(mode='w', suffix='.sql', delete=False) as f:
            f.write(large_content)
            temp_file_path = f.name

        try:
            with open(temp_file_path, 'rb') as f:
                response = client.post(
                    "/api/analyze",
                    files={"file": ("large.sql", f, "text/plain")}
                )

            # Should handle large files appropriately
            # The exact behavior depends on implementation
            assert response.status_code in [200, 400, 413]

        finally:
            os.unlink(temp_file_path)

    @pytest.mark.asyncio
    async def test_ollama_integration_fallback(self, complex_sql_content):
        """Test Ollama integration with fallback to basic analysis."""
        analyzer = TSQLAnalyzer()

        # Mock Ollama as unavailable
        with patch('src.core.tsql_analyzer.ollama_client') as mock_ollama:
            mock_ollama.check_connection = AsyncMock(return_value=False)

            result = await analyzer.analyze_procedure(complex_sql_content)

            # Should still work with basic analysis
            assert result.procedure_name == "p_test_complex"
            assert result.semantic_summary is not None
            assert len(result.parameters) > 0

    def test_analysis_result_model(self):
        """Test AnalysisResult model creation and validation."""
        result = AnalysisResult(
            procedure_name="TestProcedure",
            analysis_type=AnalysisType.FULL,
            total_lines=50,
            complexity_score=25.5
        )

        # Test model methods
        assert result.get_complexity_level() in ["Baixa", "Média", "Alta", "Muito Alta"]
        assert isinstance(result.get_severity_summary(), dict)

        # Test serialization
        result_dict = result.dict()
        assert result_dict["procedure_name"] == "TestProcedure"
        assert result_dict["complexity_score"] == 25.5

    def test_error_handling_api(self, client):
        """Test error handling in API endpoints."""
        # Test invalid JSON
        response = client.post("/api/analyze-json", data="invalid json")

        assert response.status_code == 422

        # Test missing required fields
        response = client.post("/api/analyze-json", json={})

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_performance_benchmarks(self, sample_sql_content, complex_sql_content):
        """Test performance benchmarks for analysis."""
        import time

        analyzer = TSQLAnalyzer()

        # Test simple procedure performance
        start_time = time.time()
        simple_result = await analyzer.analyze_procedure(sample_sql_content)
        simple_duration = time.time() - start_time

        # Test complex procedure performance
        start_time = time.time()
        complex_result = await analyzer.analyze_procedure(complex_sql_content)
        complex_duration = time.time() - start_time

        # Performance assertions (should be fast enough)
        assert simple_duration < 5.0  # Simple procedure should analyze quickly
        assert complex_duration < 10.0  # Complex procedure should still be reasonable

        # Complex procedure should take longer than simple one
        assert complex_duration > simple_duration

        # Both should have reasonable complexity scores
        assert 0 <= simple_result.complexity_score <= 100
        assert 0 <= complex_result.complexity_score <= 100

    def test_api_stats_endpoint(self, client):
        """Test system stats endpoint."""
        response = client.get("/api/stats")

        assert response.status_code == 200
        data = response.json()

        assert "service" in data
        assert "version" in data
        assert "supported_features" in data
        assert "analysis_capabilities" in data

        # Validate expected capabilities
        capabilities = data["analysis_capabilities"]
        assert capabilities["max_procedure_size"] == "5MB"
        assert "T-SQL stored procedures" in capabilities["supported_sql_types"]

    def test_cross_component_data_flow(self, client, sample_sql_content):
        """Test data flow between all components."""
        # This test validates that data flows correctly from:
        # API -> Models -> Analyzer -> Response

        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full",
            "include_ai_analysis": False
        }

        response = client.post("/api/analyze-json", json=request_data)

        assert response.status_code == 200
        result = response.json()

        # Validate complete data flow
        assert result["procedure_name"] == "TestProcedure"
        assert "parameters" in result
        assert "tables_referenced" in result
        assert "business_rules" in result
        assert "performance_issues" in result
        assert "security_issues" in result
        assert "suggestions" in result

        # Validate parameter information
        parameters = result["parameters"]
        assert len(parameters) > 0

        # Find the output parameter
        output_param = next((p for p in parameters if p["is_output"]), None)
        assert output_param is not None
        assert output_param["name"] == "output_param"

        # Validate table references
        tables = result["tables_referenced"]
        assert len(tables) > 0

        # Validate business context
        assert "return_codes" in result
        assert "business_rules" in result

    @pytest.mark.asyncio
    async def test_memory_usage_with_large_procedures(self, complex_sql_content):
        """Test memory usage with large procedures."""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        analyzer = TSQLAnalyzer()

        # Analyze multiple times to check for memory leaks
        for i in range(3):
            result = await analyzer.analyze_procedure(complex_sql_content)

            # Force garbage collection
            import gc
            gc.collect()

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory

        # Memory increase should be reasonable (less than 50MB for this test)
        assert memory_increase < 50, f"Memory increase too high: {memory_increase}MB"

    def test_concurrent_requests_simulation(self, client, sample_sql_content):
        """Test handling of concurrent requests (simulation)."""
        import concurrent.futures
        import threading

        def make_request(request_id):
            """Make a single analysis request."""
            request_data = {
                "sql_content": sample_sql_content,
                "analysis_type": "full",
                "include_ai_analysis": False
            }

            response = client.post("/api/analyze-json", json=request_data)
            return response.status_code, request_id

        # Simulate concurrent requests
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(make_request, i) for i in range(3)]

            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())

        # All requests should succeed
        for status_code, request_id in results:
            assert status_code == 200, f"Request {request_id} failed with status {status_code}"

    def test_analysis_result_export_functionality(self, client, sample_sql_content):
        """Test analysis result export functionality."""
        # Get analysis result
        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full"
        }

        response = client.post("/api/analyze-json", json=request_data)
        result = response.json()

        # Validate result structure for export
        required_fields = [
            "procedure_name", "analysis_type", "total_lines",
            "parameters", "tables_referenced", "complexity_score",
            "analysis_timestamp", "analysis_duration_seconds"
        ]

        for field in required_fields:
            assert field in result, f"Missing field for export: {field}"

        # Validate JSON serializability
        try:
            json.dumps(result)
        except (TypeError, ValueError) as e:
            pytest.fail(f"Analysis result not JSON serializable: {e}")

    @pytest.mark.asyncio
    async def test_ollama_fallback_behavior(self, complex_sql_content):
        """Test behavior when Ollama is not available."""
        analyzer = TSQLAnalyzer()

        # Mock Ollama as completely unavailable
        with patch('src.core.ollama_client.ollama_client') as mock_ollama:
            mock_ollama.check_connection = AsyncMock(return_value=False)

            # Analysis should still work with fallback
            result = await analyzer.analyze_procedure(complex_sql_content)

            # Basic analysis should still be present
            assert result.procedure_name == "p_test_complex"
            assert result.semantic_summary is not None
            assert len(result.parameters) > 0
            assert len(result.tables_referenced) > 0

            # AI-specific fields should use fallback
            assert "Procedure com" in result.semantic_summary

    def test_api_rate_limiting_simulation(self, client, sample_sql_content):
        """Test API behavior under load (rate limiting simulation)."""
        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full",
            "include_ai_analysis": False
        }

        # Make multiple rapid requests
        responses = []
        for i in range(5):
            response = client.post("/api/analyze-json", json=request_data)
            responses.append(response.status_code)

        # All requests should be handled (no explicit rate limiting yet)
        assert all(status == 200 for status in responses)

    @pytest.mark.asyncio
    async def test_analysis_accuracy_validation(self, sample_sql_content):
        """Test accuracy of analysis results."""
        analyzer = TSQLAnalyzer()

        result = await analyzer.analyze_procedure(sample_sql_content)

        # Validate parameter accuracy
        param_names = [p.name for p in result.parameters]
        assert "param1" in param_names
        assert "param2" in param_names
        assert "output_param" in param_names

        # Validate required parameters
        assert "param1" in result.required_parameters
        assert "output_param" in result.required_parameters
        assert "param2" in result.optional_parameters

        # Validate table references
        table_names = [t.name for t in result.tables_referenced]
        assert "TestTable" in table_names

        # Validate structure detection
        # Should not have transactions in this simple example
        assert result.has_transactions is False
        assert result.transaction_count == 0

        # Should not have TRY/CATCH in this simple example
        assert result.has_try_catch is False

    def test_system_capabilities_endpoint(self, client):
        """Test system capabilities information endpoint."""
        response = client.get("/api/analysis-types")

        assert response.status_code == 200
        data = response.json()

        assert "analysis_types" in data
        assert "description" in data

        # Should include all supported analysis types
        expected_types = ["syntax", "semantic", "business_context", "performance", "security", "full"]
        for analysis_type in expected_types:
            assert analysis_type in data["analysis_types"]

    @pytest.mark.asyncio
    async def test_error_recovery_mechanisms(self, sample_sql_content):
        """Test error recovery mechanisms in the analyzer."""
        analyzer = TSQLAnalyzer()

        # Test with malformed SQL (should not crash)
        malformed_sql = "CREATE PROCEDURE [Test] AS BEGIN SELECT * FROM"

        try:
            result = await analyzer.analyze_procedure(malformed_sql)
            # Should either succeed with partial analysis or fail gracefully
            assert result is not None
        except Exception as e:
            # If it fails, should be a controlled failure
            assert "SQL content" in str(e) or "No valid SQL" in str(e)

    def test_api_response_time(self, client, sample_sql_content):
        """Test API response times."""
        import time

        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full",
            "include_ai_analysis": False  # Disable AI for faster response
        }

        start_time = time.time()
        response = client.post("/api/analyze-json", json=request_data)
        end_time = time.time()

        # API should respond within reasonable time
        response_time = end_time - start_time
        assert response_time < 5.0, f"API response too slow: {response_time}s"

        # Response should be successful
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_complexity_score_calculation(self, sample_sql_content, complex_sql_content):
        """Test complexity score calculation accuracy."""
        analyzer = TSQLAnalyzer()

        # Analyze simple procedure
        simple_result = await analyzer.analyze_procedure(sample_sql_content)

        # Analyze complex procedure
        complex_result = await analyzer.analyze_procedure(complex_sql_content)

        # Complex procedure should have higher complexity score
        assert complex_result.complexity_score > simple_result.complexity_score

        # Both scores should be reasonable
        assert 0 <= simple_result.complexity_score <= 100
        assert 0 <= complex_result.complexity_score <= 100

        # Simple procedure should be "Baixa" or "Média" complexity
        simple_level = simple_result.get_complexity_level()
        assert simple_level in ["Baixa", "Média"]

        # Complex procedure should be "Média" or "Alta" complexity
        complex_level = complex_result.get_complexity_level()
        assert complex_level in ["Média", "Alta", "Muito Alta"]

    def test_end_to_end_workflow(self, client, sample_sql_content):
        """Test complete end-to-end workflow."""
        # 1. Submit analysis request
        request_data = {
            "sql_content": sample_sql_content,
            "analysis_type": "full"
        }

        response = client.post("/api/analyze-json", json=request_data)
        assert response.status_code == 200

        result = response.json()

        # 2. Validate complete result structure
        assert result["procedure_name"] == "TestProcedure"
        assert result["analysis_type"] == "full"
        assert result["total_lines"] > 0

        # 3. Validate all analysis components are present
        required_sections = [
            "parameters", "tables_referenced", "business_rules",
            "performance_issues", "security_issues", "suggestions"
        ]

        for section in required_sections:
            assert section in result, f"Missing section: {section}"

        # 4. Validate data quality
        assert len(result["parameters"]) > 0
        assert isinstance(result["complexity_score"], (int, float))
        assert result["analysis_duration_seconds"] > 0

        # 5. Test result export capability
        try:
            json.dumps(result)  # Should be JSON serializable
        except Exception as e:
            pytest.fail(f"Result not exportable: {e}")