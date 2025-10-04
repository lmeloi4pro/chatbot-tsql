#!/usr/bin/env python3
"""
Monitoring script for Chatbot T-SQL I4PRO production deployment.
Provides health checks, metrics collection, and maintenance operations.
"""

import asyncio
import json
import time
import psutil
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import argparse


class ProductionMonitor:
    """Monitors the Chatbot T-SQL application in production."""

    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.metrics_file = Path("logs/metrics.jsonl")
        self.metrics_file.parent.mkdir(exist_ok=True)

    def check_application_health(self) -> Dict[str, Any]:
        """Check application health status."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            response.raise_for_status()

            data = response.json()
            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "response_time": response.elapsed.total_seconds(),
                "data": data
            }

        except requests.exceptions.RequestException as e:
            return {
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "error_type": type(e).__name__
            }

    def check_ollama_status(self) -> Dict[str, Any]:
        """Check Ollama service status."""
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=5)
            response.raise_for_status()

            data = response.json()
            models = data.get("models", [])

            # Check if CodeLlama is available
            codellama_available = any(model.get("name") == "codellama:7b" for model in models)

            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "models_count": len(models),
                "codellama_available": codellama_available,
                "models": [model.get("name") for model in models]
            }

        except requests.exceptions.RequestException as e:
            return {
                "status": "unhealthy",
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "error_type": type(e).__name__
            }

    def collect_system_metrics(self) -> Dict[str, Any]:
        """Collect system-level metrics."""
        try:
            # Process metrics
            process = psutil.Process()
            memory_info = process.memory_info()
            cpu_times = process.cpu_times()

            # System metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                "timestamp": datetime.now().isoformat(),
                "process": {
                    "memory_rss_mb": memory_info.rss / 1024 / 1024,
                    "memory_vms_mb": memory_info.vms / 1024 / 1024,
                    "cpu_percent": process.cpu_percent(),
                    "cpu_user": cpu_times.user,
                    "cpu_system": cpu_times.system,
                    "threads": process.num_threads(),
                    "open_files": len(process.open_files())
                },
                "system": {
                    "cpu_percent": cpu_percent,
                    "memory_total_gb": memory.total / 1024 / 1024 / 1024,
                    "memory_used_gb": memory.used / 1024 / 1024 / 1024,
                    "memory_percent": memory.percent,
                    "disk_total_gb": disk.total / 1024 / 1024 / 1024,
                    "disk_used_gb": disk.used / 1024 / 1024 / 1024,
                    "disk_percent": disk.percent
                }
            }

        except Exception as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "error_type": type(e).__name__
            }

    def analyze_log_files(self) -> Dict[str, Any]:
        """Analyze application log files."""
        try:
            log_file = Path("logs/chatbot.log")

            if not log_file.exists():
                return {
                    "timestamp": datetime.now().isoformat(),
                    "error": "Log file not found"
                }

            # Read last 1000 lines
            with open(log_file, 'r') as f:
                lines = f.readlines()[-1000:]

            # Basic analysis
            error_count = sum(1 for line in lines if 'ERROR' in line.upper())
            warning_count = sum(1 for line in lines if 'WARNING' in line.upper())
            info_count = sum(1 for line in lines if 'INFO' in line.upper())

            # Recent activity (last 5 minutes)
            five_minutes_ago = datetime.now() - timedelta(minutes=5)
            recent_lines = [
                line for line in lines
                if datetime.fromisoformat(line.split('[')[1].split(']')[0]) > five_minutes_ago
            ]

            return {
                "timestamp": datetime.now().isoformat(),
                "log_file_size_mb": log_file.stat().st_size / 1024 / 1024,
                "total_lines_analyzed": len(lines),
                "error_count": error_count,
                "warning_count": warning_count,
                "info_count": info_count,
                "recent_activity_count": len(recent_lines),
                "log_file_path": str(log_file)
            }

        except Exception as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "error_type": type(e).__name__
            }

    def check_upload_directory(self) -> Dict[str, Any]:
        """Check upload directory status."""
        try:
            uploads_dir = Path("uploads")

            if not uploads_dir.exists():
                return {
                    "timestamp": datetime.now().isoformat(),
                    "error": "Uploads directory not found"
                }

            # Get all files in uploads directory
            files = list(uploads_dir.rglob("*"))
            files = [f for f in files if f.is_file()]

            # Calculate total size
            total_size = sum(f.stat().st_size for f in files)

            # Find old files (>1 hour)
            one_hour_ago = datetime.now() - timedelta(hours=1)
            old_files = [
                f for f in files
                if datetime.fromtimestamp(f.stat().st_mtime) < one_hour_ago
            ]

            return {
                "timestamp": datetime.now().isoformat(),
                "total_files": len(files),
                "total_size_mb": total_size / 1024 / 1024,
                "old_files_count": len(old_files),
                "old_files_size_mb": sum(f.stat().st_size for f in old_files) / 1024 / 1024,
                "uploads_dir_path": str(uploads_dir)
            }

        except Exception as e:
            return {
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "error_type": type(e).__name__
            }

    def collect_all_metrics(self) -> Dict[str, Any]:
        """Collect all monitoring metrics."""
        return {
            "collection_timestamp": datetime.now().isoformat(),
            "application": self.check_application_health(),
            "ollama": self.check_ollama_status(),
            "system": self.collect_system_metrics(),
            "logs": self.analyze_log_files(),
            "uploads": self.check_upload_directory()
        }

    def save_metrics(self, metrics: Dict[str, Any]):
        """Save metrics to file."""
        try:
            with open(self.metrics_file, 'a') as f:
                f.write(json.dumps(metrics) + '\n')
        except Exception as e:
            print(f"Failed to save metrics: {e}")

    def display_status_report(self):
        """Display comprehensive status report."""
        metrics = self.collect_all_metrics()

        print("\n" + "="*70)
        print("📊 CHATBOT T-SQL I4PRO - PRODUCTION MONITORING REPORT")
        print("="*70)
        print(f"Report Time: {metrics['collection_timestamp']}")
        print()

        # Application Status
        app_status = metrics["application"]
        print("APLICATION STATUS:")
        print(f"   Status: {'HEALTHY' if app_status['status'] == 'healthy' else 'UNHEALTHY'}")
        if app_status['status'] == 'healthy':
            print(f"   Response Time: {app_status['response_time']".3f"}s")
            if 'data' in app_status:
                print(f"   Service: {app_status['data'].get('service', 'Unknown')}")
                print(f"   Version: {app_status['data'].get('version', 'Unknown')}")
        else:
            print(f"   Error: {app_status.get('error', 'Unknown error')}")
        print()

        # Ollama Status
        ollama_status = metrics["ollama"]
        print("🤖 OLLAMA STATUS:"        print(f"   Status: {'✅ HEALTHY' if ollama_status['status'] == 'healthy' else '❌ UNHEALTHY'}")
        if ollama_status['status'] == 'healthy':
            print(f"   Models Available: {ollama_status['models_count']}")
            print(f"   CodeLlama Ready: {'✅ YES' if ollama_status['codellama_available'] else '❌ NO'}")
        else:
            print(f"   Error: {ollama_status.get('error', 'Unknown error')}")
        print()

        # System Resources
        system_metrics = metrics["system"]
        if 'error' not in system_metrics:
            print("💻 SYSTEM RESOURCES:"            print(f"   CPU Usage: {system_metrics['system']['cpu_percent']".1f"}%")
            print(f"   Memory Used: {system_metrics['system']['memory_used_gb']".2f"}GB / {system_metrics['system']['memory_total_gb']".2f"}GB")
            print(f"   Disk Used: {system_metrics['system']['disk_used_gb']".2f"}GB / {system_metrics['system']['disk_total_gb']".2f"}GB")
            print()

            process_metrics = system_metrics['process']
            print("🔧 PROCESS METRICS:"            print(f"   Process Memory: {process_metrics['memory_rss_mb']".2f"}MB")
            print(f"   Threads: {process_metrics['threads']}")
            print(f"   Open Files: {process_metrics['open_files']}")
            print()

        # Logs Analysis
        logs_metrics = metrics["logs"]
        if 'error' not in logs_metrics:
            print("📝 LOGS ANALYSIS:"            print(f"   Log File Size: {logs_metrics['log_file_size_mb']".2f"}MB")
            print(f"   Recent Activity: {logs_metrics['recent_activity_count']} entries (5min)")
            print(f"   Errors: {logs_metrics['error_count']}")
            print(f"   Warnings: {logs_metrics['warning_count']}")
            print()

        # Uploads Directory
        uploads_metrics = metrics["uploads"]
        if 'error' not in uploads_metrics:
            print("📁 UPLOADS DIRECTORY:"            print(f"   Total Files: {uploads_metrics['total_files']}")
            print(f"   Total Size: {uploads_metrics['total_size_mb']".2f"}MB")
            print(f"   Old Files: {uploads_metrics['old_files_count']} (>1h)")
            print()

        # Overall Assessment
        print("🎯 OVERALL ASSESSMENT:")

        issues = []

        if app_status['status'] != 'healthy':
            issues.append("❌ Application not responding")
        elif app_status['response_time'] > 5.0:
            issues.append(f"⚠️  Slow response time: {app_status['response_time']".2f"}s")

        if ollama_status['status'] != 'healthy':
            issues.append("❌ Ollama service not available")
        elif not ollama_status['codellama_available']:
            issues.append("⚠️  CodeLlama model not available")

        if 'error' not in system_metrics:
            if system_metrics['system']['memory_percent'] > 80:
                issues.append(f"⚠️  High memory usage: {system_metrics['system']['memory_percent']".1f"}%")
            if system_metrics['system']['cpu_percent'] > 70:
                issues.append(f"⚠️  High CPU usage: {system_metrics['system']['cpu_percent']".1f"}%")

        if 'error' not in logs_metrics:
            if logs_metrics['error_count'] > 10:
                issues.append(f"⚠️  High error count: {logs_metrics['error_count']} errors")

        if 'error' not in uploads_metrics:
            if uploads_metrics['old_files_count'] > 50:
                issues.append(f"⚠️  Many old files: {uploads_metrics['old_files_count']} files")

        if not issues:
            print("   ✅ ALL SYSTEMS OPERATIONAL")
        else:
            print(f"   ⚠️  {len(issues)} ISSUES DETECTED:")
            for issue in issues:
                print(f"      {issue}")

        print("\n" + "="*70)

        return len(issues) == 0

    async def continuous_monitoring(self, interval=60, duration=3600):
        """Run continuous monitoring for specified duration."""
        print(f"🔄 Starting continuous monitoring (interval: {interval}s, duration: {duration}s)")

        start_time = time.time()
        end_time = start_time + duration

        while time.time() < end_time:
            try:
                metrics = self.collect_all_metrics()
                self.save_metrics(metrics)

                # Display status every 10 intervals
                if int(time.time() - start_time) % (interval * 10) < interval:
                    self.display_status_report()

                await asyncio.sleep(interval)

            except KeyboardInterrupt:
                print("\n🛑 Monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                await asyncio.sleep(interval)

        print("✅ Continuous monitoring completed")

    def cleanup_old_files(self, max_age_hours=24):
        """Clean up old files from uploads directory."""
        try:
            uploads_dir = Path("uploads")
            cutoff_time = datetime.now() - timedelta(hours=max_age_hours)

            cleaned_files = []
            total_size_freed = 0

            for file_path in uploads_dir.rglob("*"):
                if file_path.is_file():
                    file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)

                    if file_mtime < cutoff_time:
                        size = file_path.stat().st_size
                        file_path.unlink()
                        cleaned_files.append(str(file_path))
                        total_size_freed += size

            print(f"🧹 Cleaned up {len(cleaned_files)} old files")
            print(f"💾 Freed {total_size_freed / 1024 / 1024:.2f}MB of disk space")

            return len(cleaned_files), total_size_freed

        except Exception as e:
            print(f"❌ Cleanup failed: {e}")
            return 0, 0

    def generate_performance_report(self, hours=24):
        """Generate performance report for the last N hours."""
        try:
            # Read metrics from file
            if not self.metrics_file.exists():
                print("❌ No metrics file found")
                return

            metrics_data = []
            cutoff_time = datetime.now() - timedelta(hours=hours)

            with open(self.metrics_file, 'r') as f:
                for line in f:
                    try:
                        metric = json.loads(line.strip())
                        collection_time = datetime.fromisoformat(metric["collection_timestamp"])

                        if collection_time > cutoff_time:
                            metrics_data.append(metric)
                    except json.JSONDecodeError:
                        continue

            if not metrics_data:
                print(f"❌ No metrics found for the last {hours} hours")
                return

            print(f"\n📈 PERFORMANCE REPORT (Last {hours} hours)")
            print("="*50)
            print(f"📊 Total Metrics Collected: {len(metrics_data)}")
            print(f"⏰ Time Range: {metrics_data[0]['collection_timestamp']} to {metrics_data[-1]['collection_timestamp']}")
            print()

            # Analyze application health
            app_statuses = [m["application"]["status"] for m in metrics_data]
            healthy_count = sum(1 for status in app_statuses if status == "healthy")
            uptime_percent = (healthy_count / len(app_statuses)) * 100

            print("🏥 APPLICATION:"            print(f"   Uptime: {uptime_percent".1f"}%")
            print(f"   Total Checks: {len(app_statuses)}")
            print(f"   Healthy: {healthy_count}")
            print(f"   Unhealthy: {len(app_statuses) - healthy_count}")

            # Analyze response times
            response_times = [
                m["application"].get("response_time", 0)
                for m in metrics_data
                if m["application"]["status"] == "healthy"
            ]

            if response_times:
                avg_response = sum(response_times) / len(response_times)
                max_response = max(response_times)
                print(f"   Avg Response Time: {avg_response".3f"}s")
                print(f"   Max Response Time: {max_response".3f"}s")
            print()

            # Analyze system resources
            system_data = [m["system"] for m in metrics_data if "error" not in m["system"]]

            if system_data:
                cpu_usage = [s["system"]["cpu_percent"] for s in system_data]
                memory_usage = [s["system"]["memory_percent"] for s in system_data]

                print("💻 SYSTEM RESOURCES:"                print(f"   Avg CPU Usage: {sum(cpu_usage) / len(cpu_usage)".1f"}%")
                print(f"   Max CPU Usage: {max(cpu_usage)".1f"}%")
                print(f"   Avg Memory Usage: {sum(memory_usage) / len(memory_usage)".1f"}%")
                print(f"   Max Memory Usage: {max(memory_usage)".1f"}%")
                print()

            print("="*50)

        except Exception as e:
            print(f"❌ Failed to generate report: {e}")


def main():
    """Main monitoring function."""
    parser = argparse.ArgumentParser(description="Monitor Chatbot T-SQL I4PRO")
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="Application base URL"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run continuous monitoring"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Monitoring interval in seconds"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=3600,
        help="Monitoring duration in seconds"
    )
    parser.add_argument(
        "--report",
        type=int,
        metavar="HOURS",
        help="Generate performance report for last N hours"
    )
    parser.add_argument(
        "--cleanup",
        type=int,
        metavar="HOURS",
        help="Clean up files older than N hours"
    )

    args = parser.parse_args()

    monitor = ProductionMonitor(base_url=args.url)

    if args.report:
        monitor.generate_performance_report(hours=args.report)
    elif args.cleanup:
        cleaned_count, freed_size = monitor.cleanup_old_files(max_age_hours=args.cleanup)
        print(f"✅ Cleanup completed: {cleaned_count} files, {freed_size / 1024 / 1024:.2".2f"")
    elif args.continuous:
        asyncio.run(monitor.continuous_monitoring(interval=args.interval, duration=args.duration))
    else:
        # Single status check
        monitor.display_status_report()


if __name__ == "__main__":
    main()