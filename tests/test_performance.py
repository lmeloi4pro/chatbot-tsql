"""
Performance tests for the Chatbot T-SQL application.
Validates performance requirements and identifies bottlenecks.
"""

import pytest
import asyncio
import time
import psutil
import os
from unittest.mock import AsyncMock, patch

from src.core.tsql_analyzer import TSQLAnalyzer


class TestPerformance:
    """Performance test cases."""

    @pytest.fixture
    def large_procedure_content(self):
        """Generate a large T-SQL procedure for performance testing."""
        # Generate a procedure with ~500 lines
        lines = []

        # Header
        lines.append("CREATE PROCEDURE [dbo].[p_large_test_procedure]")
        lines.append("(")

        # Generate many parameters
        for i in range(50):
            param_line = f"    @param_{i:02d} INT = {i}"
            if i < 49:
                param_line += ","
            lines.append(param_line)

        lines.append(")")
        lines.append("AS")
        lines.append("BEGIN")
        lines.append("    SET NOCOUNT ON")

        # Generate many variables
        for i in range(100):
            lines.append(f"    DECLARE @var_{i:03d} INT")

        # Generate complex logic with temporary tables
        for table_num in range(10):
            table_name = f"#temp_table_{table_num}"

            lines.append(f"    IF OBJECT_ID('tempdb..{table_name}', 'U') IS NOT NULL")
            lines.append(f"        DROP TABLE {table_name}")

            lines.append(f"    CREATE TABLE {table_name} (")
            for col_num in range(5):
                col_line = f"        col_{col_num} INT"
                if col_num < 4:
                    col_line += ","
                lines.append(col_line)
            lines.append("    )")

            # Insert data
            lines.append(f"    INSERT INTO {table_name} (col_0, col_1, col_2, col_3, col_4)")
            lines.append("    SELECT")
            for col_num in range(5):
                select_line = f"        @param_{col_num:02d}"
                if col_num < 4:
                    select_line += ","
                lines.append(select_line)

        # Generate complex queries
        for query_num in range(20):
            lines.append(f"    SELECT @var_{query_num:03d} = COUNT(*)")
            lines.append("    FROM #temp_table_0 t0")
            lines.append("    INNER JOIN #temp_table_1 t1 ON t0.col_0 = t1.col_0")
            # Add more JOINs
            for join_num in range(2, 5):
                lines.append(f"    INNER JOIN #temp_table_{join_num} t{join_num} ON t0.col_0 = t{join_num}.col_0")

            lines.append(f"    WHERE t0.col_1 = @param_{query_num:02d}")

        # Generate TRY/CATCH with multiple error handlers
        lines.append("    BEGIN TRY")
        lines.append("        BEGIN TRANSACTION large_transaction")

        for trans_num in range(5):
            lines.append(f"        SAVE TRANSACTION save_point_{trans_num}")
            lines.append("        -- Complex transaction logic here")
            lines.append(f"        SELECT @var_{trans_num:03d} = @var_{trans_num:03d} + 1")

        lines.append("        COMMIT TRANSACTION large_transaction")

        lines.append("    END TRY")
        lines.append("    BEGIN CATCH")
        lines.append("        IF @@TRANCOUNT > 0")
        lines.append("        BEGIN")
        lines.append("            ROLLBACK TRANSACTION large_transaction")
        lines.append("        END")

        lines.append("        SELECT @cd_retorno = CASE WHEN ISNULL(@cd_retorno, 0) < 1 THEN 1 ELSE @cd_retorno END,")
        lines.append("               @nm_retorno = 'Erro: ' + ISNULL(ERROR_MESSAGE(), '')")
        lines.append("    END CATCH")

        lines.append("END")

        return "\n".join(lines)

    @pytest.fixture
    def memory_intensive_procedure(self):
        """Generate a procedure that uses a lot of memory."""
        lines = []

        # Create procedure with many large temporary tables
        lines.append("CREATE PROCEDURE [dbo].[p_memory_test]")
        lines.append("AS")
        lines.append("BEGIN")
        lines.append("    SET NOCOUNT ON")

        # Create many large temporary tables
        for i in range(20):
            lines.append(f"    CREATE TABLE #large_temp_{i} (")

            # Many columns with large data types
            for col in range(20):
                lines.append(f"        col_{col} VARCHAR(1000)")

            lines.append("    )")

            # Insert many rows
            lines.append(f"    INSERT INTO #large_temp_{i}")
            lines.append("    SELECT")
            for col in range(20):
                col_value = f"REPLICATE('Data{col}', 100)"  # 100 chars per column
                if col < 19:
                    col_value += ","
                lines.append(f"        {col_value}")

            # Generate many rows
            lines.append(f"    FROM (SELECT TOP 1000 ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) as rn")
            lines.append(f"          FROM master..spt_values a")
            lines.append(f"          CROSS JOIN master..spt_values b) numbers")

        lines.append("    -- Complex cross joins between all temporary tables")
        lines.append("    SELECT COUNT(*)")
        lines.append("    FROM #large_temp_0 t0")

        for i in range(1, 5):  # Join first 5 tables
            lines.append(f"    CROSS JOIN #large_temp_{i} t{i}")

        lines.append("END")

        return "\n".join(lines)

    @pytest.mark.asyncio
    async def test_analysis_speed_simple_procedure(self):
        """Test analysis speed for simple procedures."""
        simple_sql = """
        CREATE PROCEDURE [dbo].[SimpleTest]
        (
            @id INT
        )
        AS
        BEGIN
            SELECT * FROM Users WHERE id = @id
        END
        """

        analyzer = TSQLAnalyzer()

        start_time = time.time()
        result = await analyzer.analyze_procedure(simple_sql)
        duration = time.time() - start_time

        # Simple procedure should analyze very quickly
        assert duration < 1.0, f"Simple procedure analysis too slow: {duration}s"
        assert result.total_lines < 10
        assert result.complexity_score < 10

    @pytest.mark.asyncio
    async def test_analysis_speed_large_procedure(self, large_procedure_content):
        """Test analysis speed for large procedures."""
        analyzer = TSQLAnalyzer()

        start_time = time.time()
        result = await analyzer.analyze_procedure(large_procedure_content)
        duration = time.time() - start_time

        # Large procedure should still analyze within reasonable time
        assert duration < 10.0, f"Large procedure analysis too slow: {duration}s"

        # Should detect complexity
        assert result.total_lines > 400
        assert result.complexity_score > 20
        assert len(result.parameters) == 50
        assert len(result.temporary_tables) >= 10

    @pytest.mark.asyncio
    async def test_memory_usage_during_analysis(self, large_procedure_content):
        """Test memory usage during analysis."""
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        analyzer = TSQLAnalyzer()

        # Analyze large procedure
        result = await analyzer.analyze_procedure(large_procedure_content)

        # Force garbage collection
        import gc
        gc.collect()

        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_used = final_memory - initial_memory

        # Memory usage should be reasonable (< 100MB for this test)
        assert memory_used < 100, f"Memory usage too high: {memory_used}MB"

        # Verify analysis completed successfully
        assert result.procedure_name == "p_large_test_procedure"
        assert result.total_lines > 400

    @pytest.mark.asyncio
    async def test_concurrent_analysis_performance(self, large_procedure_content):
        """Test performance with concurrent analyses."""
        async def analyze_once():
            analyzer = TSQLAnalyzer()
            start_time = time.time()
            result = await analyzer.analyze_procedure(large_procedure_content)
            duration = time.time() - start_time
            return duration, result

        # Run multiple analyses concurrently
        tasks = [analyze_once() for _ in range(3)]
        results = await asyncio.gather(*tasks)

        # All analyses should complete within reasonable time
        for duration, result in results:
            assert duration < 15.0, f"Concurrent analysis too slow: {duration}s"
            assert result.total_lines > 400
            assert result.complexity_score > 20

    @pytest.mark.asyncio
    async def test_ollama_timeout_handling(self):
        """Test handling of Ollama timeouts."""
        analyzer = TSQLAnalyzer()

        # Mock Ollama to simulate timeout
        with patch('src.core.ollama_client.ollama_client') as mock_ollama:
            mock_ollama.check_connection = AsyncMock(return_value=True)

            # Mock generate_completion to raise timeout
            mock_ollama.generate_completion = AsyncMock(
                side_effect=asyncio.TimeoutError("Ollama timeout")
            )

            simple_sql = "CREATE PROCEDURE [dbo].[Test] AS SELECT 1"

            # Should handle timeout gracefully and fallback to basic analysis
            result = await analyzer.analyze_procedure(simple_sql)

            # Basic analysis should still work
            assert result.procedure_name == "Test"
            assert result.semantic_summary is not None

    @pytest.mark.asyncio
    async def test_analysis_caching_effectiveness(self, large_procedure_content):
        """Test that analysis caching improves performance."""
        analyzer = TSQLAnalyzer()

        # First analysis (cache miss)
        start_time = time.time()
        result1 = await analyzer.analyze_procedure(large_procedure_content)
        first_duration = time.time() - start_time

        # Second analysis (should potentially use cache)
        start_time = time.time()
        result2 = await analyzer.analyze_procedure(large_procedure_content)
        second_duration = time.time() - start_time

        # Results should be consistent
        assert result1.procedure_name == result2.procedure_name
        assert result1.total_lines == result2.total_lines
        assert result1.complexity_score == result2.complexity_score

        # Both should complete within reasonable time
        assert first_duration < 10.0
        assert second_duration < 10.0

    def test_api_response_time_requirements(self):
        """Test API response time requirements."""
        from fastapi.testclient import TestClient
        from src.api.main import create_application

        app = create_application()
        client = TestClient(app)

        simple_sql = """
        CREATE PROCEDURE [dbo].[PerformanceTest]
        (
            @id INT
        )
        AS
        BEGIN
            SELECT * FROM Users WHERE id = @id
        END
        """

        # Test multiple requests for average response time
        response_times = []

        for _ in range(5):
            start_time = time.time()
            response = client.post("/api/analyze-json", json={
                "sql_content": simple_sql,
                "analysis_type": "full",
                "include_ai_analysis": False
            })
            end_time = time.time()

            assert response.status_code == 200
            response_times.append(end_time - start_time)

        # Calculate average response time
        avg_response_time = sum(response_times) / len(response_times)

        # Average should be under 2 seconds for simple procedures
        assert avg_response_time < 2.0, f"Average response time too slow: {avg_response_time}s"

        # All individual requests should be reasonably fast
        for response_time in response_times:
            assert response_time < 3.0, f"Individual response too slow: {response_time}s"

    @pytest.mark.asyncio
    async def test_scalability_with_procedure_size(self):
        """Test scalability as procedure size increases."""
        analyzer = TSQLAnalyzer()

        # Test different sizes
        sizes_and_durations = []

        for size_multiplier in [1, 5, 10]:
            # Generate procedure of different sizes
            sql_content = "CREATE PROCEDURE [dbo].[Test] AS BEGIN\n"

            # Add multiple similar blocks
            for i in range(size_multiplier * 10):
                sql_content += f"    SELECT {i} as number\n"

            sql_content += "END"

            # Measure analysis time
            start_time = time.time()
            result = await analyzer.analyze_procedure(sql_content)
            duration = time.time() - start_time

            sizes_and_durations.append((len(sql_content), duration))

            # Each analysis should complete
            assert result.procedure_name == "Test"
            assert result.total_lines > 0

        # Verify that larger procedures take proportionally longer
        # (but not exponentially longer, indicating good scalability)
        small_size, small_duration = sizes_and_durations[0]
        large_size, large_duration = sizes_and_durations[-1]

        size_ratio = large_size / small_size
        duration_ratio = large_duration / small_duration

        # Duration should not grow faster than O(n) where n is size
        # Allow some tolerance for overhead
        assert duration_ratio < size_ratio * 3, (
            f"Poor scalability: {duration_ratio}x duration for {size_ratio}x size"
        )

    @pytest.mark.asyncio
    async def test_cpu_usage_during_analysis(self, memory_intensive_procedure):
        """Test CPU usage during intensive analysis."""
        process = psutil.Process(os.getpid())

        # Get initial CPU times
        initial_cpu_times = process.cpu_times()

        # Run intensive analysis
        analyzer = TSQLAnalyzer()
        result = await analyzer.analyze_procedure(memory_intensive_procedure)

        # Get final CPU times
        final_cpu_times = process.cpu_times()

        # Calculate CPU usage
        user_cpu = final_cpu_times.user - initial_cpu_times.user
        system_cpu = final_cpu_times.system - initial_cpu_times.system
        total_cpu = user_cpu + system_cpu

        # CPU usage should be reasonable (less than 10 seconds of CPU time)
        assert total_cpu < 10.0, f"CPU usage too high: {total_cpu}s"

        # Analysis should complete successfully
        assert result.procedure_name == "p_memory_test"
        assert len(result.temporary_tables) >= 15  # Should detect many temp tables

    @pytest.mark.asyncio
    async def test_memory_efficiency_with_multiple_analyses(self, large_procedure_content):
        """Test memory efficiency when running multiple analyses."""
        process = psutil.Process(os.getpid())

        analyzer = TSQLAnalyzer()

        # Track memory usage across multiple analyses
        memory_snapshots = []

        for i in range(5):
            # Get memory before analysis
            memory_before = process.memory_info().rss / 1024 / 1024  # MB

            # Run analysis
            result = await analyzer.analyze_procedure(large_procedure_content)

            # Get memory after analysis
            memory_after = process.memory_info().rss / 1024 / 1024  # MB

            memory_snapshots.append((memory_before, memory_after))

            # Force garbage collection
            import gc
            gc.collect()

            # Verify each analysis completes
            assert result.total_lines > 400

        # Check for memory leaks
        # Memory shouldn't grow continuously across analyses
        initial_memory = memory_snapshots[0][0]
        final_memory = memory_snapshots[-1][1]
        memory_growth = final_memory - initial_memory

        # Memory growth should be reasonable (< 50MB)
        assert memory_growth < 50, f"Potential memory leak: {memory_growth}MB growth"

    def test_api_throughput_requirements(self):
        """Test API throughput requirements."""
        from fastapi.testclient import TestClient
        from src.api.main import create_application

        app = create_application()
        client = TestClient(app)

        # Simple SQL for fast testing
        simple_sql = "CREATE PROCEDURE [dbo].[ThroughputTest] AS SELECT 1"

        # Test multiple rapid requests
        start_time = time.time()
        responses = []

        for i in range(10):  # 10 requests
            response = client.post("/api/analyze-json", json={
                "sql_content": simple_sql,
                "analysis_type": "syntax",  # Fastest analysis type
                "include_ai_analysis": False
            })
            responses.append(response.status_code)

        total_time = time.time() - start_time

        # All requests should succeed
        assert all(status == 200 for status in responses)

        # Should handle 10 requests reasonably quickly
        assert total_time < 10.0, f"Throughput test too slow: {total_time}s for 10 requests"

        # Calculate requests per second
        rps = 10 / total_time
        assert rps > 0.5, f"Too low throughput: {rps} RPS"

    @pytest.mark.asyncio
    async def test_analysis_consistency_across_runs(self, large_procedure_content):
        """Test that analysis results are consistent across multiple runs."""
        analyzer = TSQLAnalyzer()

        # Run analysis multiple times
        results = []
        for i in range(3):
            result = await analyzer.analyze_procedure(large_procedure_content)
            results.append(result)

        # All results should be consistent
        first_result = results[0]

        for result in results[1:]:
            assert result.procedure_name == first_result.procedure_name
            assert result.total_lines == first_result.total_lines
            assert result.complexity_score == first_result.complexity_score
            assert len(result.parameters) == len(first_result.parameters)
            assert len(result.tables_referenced) == len(first_result.tables_referenced)

        # Performance should also be consistent
        durations = []
        for result in results:
            # Re-run analysis to measure duration
            start_time = time.time()
            await analyzer.analyze_procedure(large_procedure_content)
            duration = time.time() - start_time
            durations.append(duration)

        # Durations should be reasonably consistent
        avg_duration = sum(durations) / len(durations)
        for duration in durations:
            # Allow 50% variance from average
            assert abs(duration - avg_duration) / avg_duration < 0.5

    @pytest.mark.asyncio
    async def test_performance_with_ai_disabled(self, large_procedure_content):
        """Test performance when AI analysis is disabled."""
        analyzer = TSQLAnalyzer()

        # Mock Ollama as unavailable to force fallback to basic analysis
        with patch('src.core.ollama_client.ollama_client') as mock_ollama:
            mock_ollama.check_connection = AsyncMock(return_value=False)

            start_time = time.time()
            result = await analyzer.analyze_procedure(large_procedure_content)
            duration = time.time() - start_time

            # Should be faster without AI analysis
            assert duration < 5.0, f"Analysis with AI disabled too slow: {duration}s"

            # Basic analysis should still work
            assert result.procedure_name == "p_large_test_procedure"
            assert result.total_lines > 400
            assert result.semantic_summary is not None

    @pytest.mark.asyncio
    async def test_resource_cleanup_verification(self, large_procedure_content):
        """Test that resources are properly cleaned up after analysis."""
        analyzer = TSQLAnalyzer()

        # Get initial object count
        import gc
        gc.collect()
        initial_objects = len(gc.get_objects())

        # Run multiple analyses
        for i in range(3):
            result = await analyzer.analyze_procedure(large_procedure_content)

            # Clear analyzer state
            analyzer.sql_content = ""
            analyzer.parsed_statements = []
            analyzer.analysis_cache.clear()

        # Force garbage collection
        gc.collect()

        # Check for object leaks
        final_objects = len(gc.get_objects())
        object_growth = final_objects - initial_objects

        # Object growth should be minimal
        assert object_growth < 1000, f"Potential object leak: {object_growth} new objects"