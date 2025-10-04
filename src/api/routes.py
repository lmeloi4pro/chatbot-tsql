"""
API routes for the Chatbot T-SQL application.
"""

from typing import Dict, Any, List
import time

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from ..models.analysis import (
    AnalysisRequest, AnalysisResult, FileUploadRequest,
    HealthCheck, ErrorResponse, AnalysisType
)
from ..core.tsql_analyzer import TSQLAnalyzer
from ..core.logging_config import get_logger, log_function_call

logger = get_logger(__name__)

# Create router
api_router = APIRouter()

# Initialize analyzer
tsql_analyzer = TSQLAnalyzer()


@api_router.get("/", tags=["Root"])
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {"message": "Chatbot T-SQL I4PRO API", "status": "running"}


@api_router.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check() -> HealthCheck:
    """Health check endpoint."""
    return HealthCheck(
        status="healthy",
        service="Chatbot T-SQL I4PRO",
        version="1.0.0"
    )


@api_router.post("/analyze", response_model=AnalysisResult, tags=["Analysis"])
async def analyze_sql(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(None),
    sql_content: str = Form(None),
    analysis_type: str = Form("full"),
    include_ai_analysis: bool = Form(True),
    include_business_context: bool = Form(True),
    include_performance_analysis: bool = Form(True),
    include_security_analysis: bool = Form(True)
) -> AnalysisResult:
    """
    Analyze T-SQL procedure from uploaded file or text content.

    Args:
        file: SQL file to analyze (optional if sql_content provided)
        sql_content: SQL content as text (optional if file provided)
        analysis_type: Type of analysis to perform
        include_ai_analysis: Whether to include AI analysis
        include_business_context: Whether to include business context analysis
        include_performance_analysis: Whether to include performance analysis
        include_security_analysis: Whether to include security analysis

    Returns:
        Complete analysis result
    """
    start_time = time.time()
    request_id = f"req_{int(start_time * 1000)}"

    try:
        # Log function call
        log_function_call("analyze_sql", {
            "has_file": file is not None,
            "has_content": sql_content is not None,
            "analysis_type": analysis_type,
            "request_id": request_id
        })

        # Validate input
        if not file and not sql_content:
            raise HTTPException(
                status_code=400,
                detail="Either file or sql_content must be provided"
            )

        # Get SQL content
        if file:
            # Validate file
            if not file.filename.endswith('.sql'):
                raise HTTPException(
                    status_code=400,
                    detail="Only .sql files are allowed"
                )

            # Read file content
            content = await file.read()
            sql_content = content.decode('utf-8')

        # Validate SQL content
        if not sql_content.strip():
            raise HTTPException(
                status_code=400,
                detail="SQL content cannot be empty"
            )

        # Parse analysis type
        try:
            analysis_type_enum = AnalysisType(analysis_type.lower())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid analysis type. Must be one of: {[t.value for t in AnalysisType]}"
            )

        # Perform analysis
        logger.info("Starting T-SQL analysis", request_id=request_id)

        analysis_result = await tsql_analyzer.analyze_procedure(sql_content)

        # Update analysis type based on request
        analysis_result.analysis_type = analysis_type_enum

        # Log success
        duration = time.time() - start_time
        logger.info(
            "Analysis completed successfully",
            request_id=request_id,
            duration_seconds=duration,
            procedure_name=analysis_result.procedure_name,
            complexity_score=analysis_result.complexity_score
        )

        return analysis_result

    except HTTPException:
        raise
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            "Analysis failed",
            request_id=request_id,
            error=str(e),
            duration_seconds=duration
        )

        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@api_router.post("/analyze-json", response_model=AnalysisResult, tags=["Analysis"])
async def analyze_sql_json(request: AnalysisRequest) -> AnalysisResult:
    """
    Analyze T-SQL procedure from JSON request.

    This endpoint provides more detailed control over analysis parameters.
    """
    start_time = time.time()
    request_id = f"req_{int(start_time * 1000)}"

    try:
        log_function_call("analyze_sql_json", {
            "analysis_type": request.analysis_type.value,
            "include_ai": request.include_ai_analysis,
            "request_id": request_id
        })

        logger.info("Starting JSON T-SQL analysis", request_id=request_id)

        analysis_result = await tsql_analyzer.analyze_procedure(request.sql_content)

        # Update analysis type based on request
        analysis_result.analysis_type = request.analysis_type

        duration = time.time() - start_time
        logger.info(
            "JSON analysis completed",
            request_id=request_id,
            duration_seconds=duration
        )

        return analysis_result

    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            "JSON analysis failed",
            request_id=request_id,
            error=str(e),
            duration_seconds=duration
        )

        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@api_router.get("/analysis-types", tags=["Info"])
async def get_analysis_types() -> Dict[str, List[str]]:
    """Get available analysis types."""
    return {
        "analysis_types": [analysis_type.value for analysis_type in AnalysisType],
        "description": "Available types of T-SQL analysis"
    }


@api_router.get("/stats", tags=["Info"])
async def get_system_stats() -> Dict[str, Any]:
    """Get system statistics."""
    return {
        "service": "Chatbot T-SQL I4PRO",
        "version": "1.0.0",
        "supported_features": [
            "Large procedure analysis (>1000 lines)",
            "Temporary table detection",
            "Transaction analysis",
            "Business context recognition",
            "Performance issue detection",
            "Security vulnerability scanning"
        ],
        "analysis_capabilities": {
            "max_procedure_size": "5MB",
            "supported_sql_types": ["T-SQL stored procedures"],
            "ai_integration": "Ollama + CodeLlama",
            "business_context": "Insurance ERP specific"
        }
    }


# Error handlers (to be added to main app, not router)
def get_exception_handlers():
    """Return exception handlers for the main app."""

    async def http_exception_handler(request, exc):
        """Handle HTTP exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                detail=exc.detail,
                error_type="HTTPException"
            ).dict()
        )

    async def general_exception_handler(request, exc):
        """Handle general exceptions."""
        logger.error("Unhandled exception", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                detail="Internal server error",
                error_type="InternalServerError"
            ).dict()
        )

    return {
        HTTPException: http_exception_handler,
        Exception: general_exception_handler
    }