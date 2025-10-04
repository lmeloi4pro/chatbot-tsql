"""
Structured logging configuration for the Chatbot T-SQL application.
"""

import logging
import sys
from typing import Dict, Any

import structlog


def setup_logging(json_format: bool = True) -> None:
    """
    Configure structured logging for the application.

    Args:
        json_format: Whether to use JSON format for logs
    """
    # Configure standard library logging
    if not logging.getLogger().hasHandlers():
        logging.basicConfig(
            level=logging.INFO,
            format="%(message)s",
            stream=sys.stdout,
        )

    # Configure structlog
    if json_format:
        # JSON format for production
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            context_class=dict,
            logger_factory=structlog.WriteLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # Human-readable format for development
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
                structlog.dev.ConsoleRenderer(colors=True),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
            context_class=dict,
            logger_factory=structlog.WriteLoggerFactory(),
            cache_logger_on_first_use=True,
        )


class LoggerMixin:
    """Mixin class to provide structured logging to other classes."""

    @property
    def logger(self) -> structlog.BoundLogger:
        """Get a structured logger instance."""
        class_name = self.__class__.__name__
        return structlog.get_logger(class_name)


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a structured logger instance.

    Args:
        name: Name of the logger (usually __name__ of the module)

    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


def log_function_call(func_name: str, args: Dict[str, Any] = None) -> None:
    """
    Log function call with arguments.

    Args:
        func_name: Name of the function being called
        args: Function arguments
    """
    logger = get_logger("function_calls")
    logger.info(
        "Function called",
        function=func_name,
        arguments=args or {}
    )


def log_performance(func_name: str, duration: float, **kwargs) -> None:
    """
    Log performance metrics.

    Args:
        func_name: Name of the function
        duration: Execution time in seconds
        **kwargs: Additional metrics
    """
    logger = get_logger("performance")
    logger.info(
        "Performance metrics",
        function=func_name,
        duration_seconds=duration,
        **kwargs
    )


def log_error(error: Exception, context: Dict[str, Any] = None) -> None:
    """
    Log error with context.

    Args:
        error: Exception that occurred
        context: Additional context information
    """
    logger = get_logger("errors")
    logger.error(
        "Exception occurred",
        error_type=type(error).__name__,
        error_message=str(error),
        context=context or {}
    )


def log_analysis_result(
    procedure_name: str,
    analysis_type: str,
    success: bool,
    duration: float = None,
    **metrics
) -> None:
    """
    Log T-SQL analysis results.

    Args:
        procedure_name: Name of the analyzed procedure
        analysis_type: Type of analysis performed
        success: Whether analysis was successful
        duration: Analysis duration in seconds
        **metrics: Additional analysis metrics
    """
    logger = get_logger("analysis")
    log_data = {
        "procedure": procedure_name,
        "analysis_type": analysis_type,
        "success": success,
        **metrics
    }

    if duration is not None:
        log_data["duration_seconds"] = duration

    if success:
        logger.info("Analysis completed successfully", **log_data)
    else:
        logger.warning("Analysis completed with issues", **log_data)