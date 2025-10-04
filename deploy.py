#!/usr/bin/env python3
"""
Deploy script for Chatbot T-SQL I4PRO.
Handles deployment to production environment with proper configuration.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
import argparse


class DeployManager:
    """Manages deployment of the Chatbot T-SQL application."""

    def __init__(self, environment="production"):
        self.environment = environment
        self.project_root = Path(__file__).parent
        self.requirements_file = self.project_root / "requirements.txt"

    def check_prerequisites(self):
        """Check if all prerequisites are met for deployment."""
        print("🔍 Checking deployment prerequisites...")

        # Check Python version
        python_version = sys.version_info
        if python_version < (3, 11):
            raise RuntimeError(f"Python 3.11+ required, found {python_version.major}.{python_version.minor}")

        print(f"✅ Python {sys.version}")

        # Check if virtual environment exists
        venv_path = self.project_root / "venv"
        if not venv_path.exists():
            print("📦 Creating virtual environment...")
            subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)

        print("✅ Virtual environment ready")

    def install_dependencies(self):
        """Install/update dependencies."""
        print("📦 Installing dependencies...")

        # Detect platform and set correct pip path
        if os.name == 'nt':  # Windows
            pip_cmd = [str(self.project_root / "venv" / "Scripts" / "pip")]
        else:  # Linux/Mac
            pip_cmd = [str(self.project_root / "venv" / "bin" / "pip")]

        # Upgrade pip first
        subprocess.run(pip_cmd + ["install", "--upgrade", "pip"], check=True)

        # Install requirements
        if self.requirements_file.exists():
            subprocess.run(pip_cmd + ["install", "-r", str(self.requirements_file)], check=True)

        print("✅ Dependencies installed")

    def setup_ollama(self):
        """Setup Ollama for production."""
        print("🤖 Setting up Ollama...")

        try:
            # Check if Ollama is installed
            result = subprocess.run(["ollama", "--version"],
                                  capture_output=True, text=True)

            if result.returncode != 0:
                print("⚠️  Ollama not found. Please install Ollama first:")
                print("   curl -fsSL https://ollama.ai/install.sh | sh")
                return False

            print(f"✅ Ollama {result.stdout.strip()}")

            # Pull the required model
            print("⬇️  Downloading CodeLlama model...")
            subprocess.run(["ollama", "pull", "codellama:7b"], check=True)

            # Verify model is available
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
            if "codellama:7b" in result.stdout:
                print("✅ CodeLlama model ready")
                return True
            else:
                print("❌ Failed to download CodeLlama model")
                return False

        except subprocess.CalledProcessError as e:
            print(f"❌ Ollama setup failed: {e}")
            return False

    def create_production_config(self):
        """Create production-optimized configuration."""
        print("⚙️  Creating production configuration...")

        config_content = f"""
# Production Configuration - Chatbot T-SQL I4PRO
# Generated on: {__import__('datetime').datetime.now().isoformat()}

app:
  name: "Chatbot T-SQL I4PRO"
  version: "1.0.0"
  description: "Analisador avançado de procedures T-SQL para desenvolvedores ERP seguros"

# Production server settings
server:
  host: "0.0.0.0"
  port: 8000
  debug: false
  reload: false
  workers: 4

# File upload settings
upload:
  max_file_size: 5242880  # 5MB
  allowed_extensions: [".sql", ".txt"]
  upload_dir: "uploads"
  temp_dir: "temp"
  cleanup_interval: 3600

# Ollama settings (production)
ollama:
  base_url: "http://localhost:11434"
  model: "codellama:7b"
  timeout: 300
  max_tokens: 2048
  temperature: 0.1

# Analysis settings
analysis:
  max_procedure_size: 5242880  # 5MB
  enable_semantic_analysis: true
  enable_business_context: true
  enable_performance_analysis: true
  enable_security_analysis: true

# Cache settings (Redis for production)
cache:
  type: "redis"
  redis_url: "redis://localhost:6379/0"
  ttl: 3600
  max_memory: "100mb"

# Logging (production)
logging:
  level: "WARNING"
  format: "json"
  file: "logs/chatbot.log"
  max_size: "50 MB"
  backup_count: 10

# Monitoring (production)
monitoring:
  enable_sentry: true
  sentry_dsn: "{os.getenv('SENTRY_DSN', 'YOUR_SENTRY_DSN_HERE')}"
  enable_metrics: true
  metrics_port: 9090

# Security (production)
security:
  secret_key: "{__import__('secrets').token_urlsafe(32)}"
  algorithm: "HS256"
  access_token_expire_minutes: 30
  enable_rate_limiting: true
  requests_per_minute: 60

# Database (SQLite for production - consider PostgreSQL for high load)
database:
  url: "sqlite:///./chatbot_prod.db"
  echo: false

# API settings
api:
  prefix: "/api"
  enable_cors: false  # Disable in production, configure properly
  cors_origins: ["https://yourdomain.com"]
  enable_docs: false  # Disable Swagger in production
  docs_url: "/docs"
  redoc_url: "/redoc"
"""

        config_path = self.project_root / "config.prod.yaml"
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)

        print(f"✅ Production config created: {config_path}")
        return config_path

    def create_startup_script(self):
        """Create production startup script."""
        print("🚀 Creating startup script...")

        # Detect platform and create appropriate script
        if os.name == 'nt':  # Windows
            script_content = '''@echo off
echo 🚀 Starting Chatbot T-SQL I4PRO in production mode...

REM Activate virtual environment
call venv\\Scripts\\activate.bat

REM Set production environment
set ENV=production
set PYTHONPATH=%cd%;%PYTHONPATH%

REM Create necessary directories
if not exist logs mkdir logs
if not exist uploads\\temp mkdir uploads\\temp

REM Start the application with production settings
echo ⚡ Starting web application...
uvicorn ^
    src.api.main:app ^
    --host 0.0.0.0 ^
    --port 8000 ^
    --workers 4 ^
    --log-level warning ^
    --access-log ^
    --no-server-header

echo ✅ Application started successfully!
pause
'''
        else:  # Linux/Mac
            script_content = '''#!/bin/bash
# Production startup script for Chatbot T-SQL I4PRO

echo "🚀 Starting Chatbot T-SQL I4PRO in production mode..."

# Activate virtual environment
source venv/bin/activate

# Set production environment
export ENV=production
export PYTHONPATH="$(pwd):$PYTHONPATH"

# Start Ollama service (if not running)
if ! pgrep -x "ollama" > /dev/null; then
    echo "🤖 Starting Ollama service..."
    ollama serve &
    sleep 5
fi

# Create necessary directories
mkdir -p logs
mkdir -p uploads/temp

# Start the application with production settings
echo "⚡ Starting web application..."
uvicorn \\
    src.api.main:app \\
    --host 0.0.0.0 \\
    --port 8000 \\
    --workers 4 \\
    --log-level warning \\
    --access-log \\
    --no-server-header

echo "✅ Application started successfully!"
'''

        # Create appropriate script based on platform
        if os.name == 'nt':  # Windows
            script_path = self.project_root / "start.bat"
        else:  # Linux/Mac
            script_path = self.project_root / "start.sh"

        with open(script_path, 'w') as f:
            f.write(script_content)

        # Make executable on Unix systems
        if os.name != 'nt':
            script_path.chmod(0o755)

        print(f"✅ Startup script created: {script_path}")
        return script_path

    def create_dockerfile(self):
        """Create Dockerfile for containerized deployment."""
        print("🐳 Creating Dockerfile...")

        dockerfile_content = '''FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \\
    && chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

# Start command
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
'''

        dockerfile_path = self.project_root / "Dockerfile"
        with open(dockerfile_path, 'w') as f:
            f.write(dockerfile_content)

        print(f"✅ Dockerfile created: {dockerfile_path}")
        return dockerfile_path

    def create_docker_compose(self):
        """Create docker-compose.yml for complete stack."""
        print("🐳 Creating docker-compose configuration...")

        compose_content = '''version: '3.8'

services:
  chatbot-tsql:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENV=production
    volumes:
      - ./uploads:/app/uploads
      - ./logs:/app/logs
      - ollama_data:/root/.ollama
    depends_on:
      - redis
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

  # Optional: Nginx reverse proxy
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - chatbot-tsql
    restart: unless-stopped

volumes:
  ollama_data:
  redis_data:
'''

        compose_path = self.project_root / "docker-compose.yml"
        with open(compose_path, 'w') as f:
            f.write(compose_content)

        print(f"✅ Docker Compose created: {compose_path}")
        return compose_path

    def run_tests(self):
        """Run test suite to validate deployment."""
        print("🧪 Running test suite...")

        try:
            # Detect platform and set correct python path
            if os.name == 'nt':  # Windows
                python_cmd = [str(self.project_root / "venv" / "Scripts" / "python")]
            else:  # Linux/Mac
                python_cmd = [str(self.project_root / "venv" / "bin" / "python")]

            # Run tests with coverage
            result = subprocess.run(
                python_cmd + [
                    "-m", "pytest",
                    "tests/",
                    "-v",
                    "--tb=short",
                    "--cov=src",
                    "--cov-report=html",
                    "--cov-report=term-missing"
                ], cwd=self.project_root, capture_output=True, text=True)

            print("STDOUT:", result.stdout)
            if result.stderr:
                print("STDERR:", result.stderr)

            if result.returncode == 0:
                print("✅ All tests passed!")
                return True
            else:
                print("❌ Some tests failed!")
                return False

        except Exception as e:
            print(f"❌ Test execution failed: {e}")
            return False

    def create_deployment_guide(self):
        """Create deployment guide."""
        guide_content = '''# 🚀 Deployment Guide - Chatbot T-SQL I4PRO

## Prerequisites

- Python 3.11+
- 8GB+ RAM (recommended for Ollama)
- Linux/macOS/Windows with Docker (recommended)

## Quick Start (Docker)

```bash
# 1. Clone and navigate to project
git clone <repository-url>
cd chatbot-tsql

# 2. Deploy with Docker Compose
docker-compose up -d

# 3. Access the application
# Web interface: http://localhost:8000
# API docs: http://localhost:8000/docs
```

## Manual Installation

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\\Scripts\\activate   # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install and setup Ollama
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull codellama:7b

# 4. Start Ollama service
ollama serve &

# 5. Start the application
python -m src.api.main
```

## Production Deployment

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f chatbot-tsql

# Update deployment
docker-compose pull
docker-compose up -d --no-deps chatbot-tsql
```

### Using Systemd (Linux)

```bash
# Copy service file
sudo cp deploy/chatbot-tsql.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start service
sudo systemctl enable chatbot-tsql
sudo systemctl start chatbot-tsql

# Check status
sudo systemctl status chatbot-tsql
```

## Configuration

### Environment Variables

```bash
export ENV=production
export OLLAMA_HOST=localhost:11434
export REDIS_URL=redis://localhost:6379
export SENTRY_DSN=your_sentry_dsn
```

### Configuration Files

- `config.yaml` - Development configuration
- `config.prod.yaml` - Production configuration

## Monitoring

### Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Ollama status
curl http://localhost:11434/api/tags
```

### Logs

```bash
# Application logs
tail -f logs/chatbot.log

# Docker logs
docker-compose logs -f
```

## Scaling

### Horizontal Scaling

```bash
# Multiple instances behind load balancer
docker-compose up -d --scale chatbot-tsql=3
```

### Redis Clustering

For high availability, consider Redis Cluster or external Redis service.

## Troubleshooting

### Common Issues

1. **Ollama not responding**
   ```bash
   # Restart Ollama service
   ollama serve &
   ```

2. **Model not found**
   ```bash
   # Pull the model again
   ollama pull codellama:7b
   ```

3. **High memory usage**
   ```bash
   # Check memory usage
   docker stats

   # Restart container if needed
   docker-compose restart
   ```

4. **Port conflicts**
   ```bash
   # Check port usage
   netstat -tulpn | grep :8000

   # Use different port
   docker-compose up -d --scale chatbot-tsql=1 -p 8001:8000
   ```

## Security

- Change default secret keys in production
- Configure proper CORS origins
- Use HTTPS in production
- Set up proper firewall rules
- Regular security updates

## Backup

```bash
# Backup application data
tar -czf backup_$(date +%Y%m%d).tar.gz \\
    uploads/ logs/ config.prod.yaml

# Restore
tar -xzf backup_YYYYMMDD.tar.gz
```

## Support

For production support:
- Check logs: `journalctl -u chatbot-tsql -f`
- Monitor resources: `docker stats`
- Application health: `curl http://localhost:8000/health`
'''

        guide_path = self.project_root / "DEPLOYMENT_GUIDE.md"
        with open(guide_path, 'w') as f:
            f.write(guide_content)

        print(f"✅ Deployment guide created: {guide_path}")
        return guide_path

    def create_systemd_service(self):
        """Create systemd service file for Linux deployment."""
        service_content = '''[Unit]
Description=Chatbot T-SQL I4PRO - Advanced T-SQL Analysis
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=simple
User=chatbot
Group=chatbot
WorkingDirectory=/opt/chatbot-tsql
Environment=ENV=production
Environment=PYTHONPATH=/opt/chatbot-tsql
ExecStart=/opt/chatbot-tsql/venv/bin/uvicorn \\
    src.api.main:app \\
    --host 0.0.0.0 \\
    --port 8000 \\
    --workers 4 \\
    --log-level warning
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=3

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/chatbot-tsql/uploads /opt/chatbot-tsql/logs

# Resource limits
LimitNOFILE=65536
MemoryMax=1G

[Install]
WantedBy=multi-user.target
'''

        service_path = self.project_root / "deploy" / "chatbot-tsql.service"

        # Create deploy directory if it doesn't exist
        service_path.parent.mkdir(exist_ok=True)

        with open(service_path, 'w') as f:
            f.write(service_content)

        print(f"✅ Systemd service created: {service_path}")
        return service_path

    def deploy(self):
        """Execute complete deployment process."""
        print(f"🚀 Starting deployment to {self.environment}...")

        try:
            # Step 1: Prerequisites
            self.check_prerequisites()

            # Step 2: Dependencies
            self.install_dependencies()

            # Step 3: Ollama setup
            ollama_ready = self.setup_ollama()
            if not ollama_ready:
                print("⚠️  Continuing without Ollama (AI features will use fallback)")

            # Step 4: Production configuration
            config_path = self.create_production_config()

            # Step 5: Startup script
            script_path = self.create_startup_script()

            # Step 6: Containerization
            dockerfile_path = self.create_dockerfile()
            compose_path = self.create_docker_compose()

            # Step 7: Deployment guide
            guide_path = self.create_deployment_guide()

            # Step 8: Systemd service (Linux)
            service_path = self.create_systemd_service()

            # Step 9: Run tests
            tests_passed = self.run_tests()
            if not tests_passed:
                print("⚠️  Deployment completed but tests failed. Please review.")

            # Step 10: Final summary
            print("\n" + "="*60)
            print("🎉 DEPLOYMENT COMPLETED SUCCESSFULLY!")
            print("="*60)
            print(f"📁 Project: {self.project_root}")
            print(f"⚙️  Environment: {self.environment}")
            print(f"📄 Config: {config_path}")
            print(f"🚀 Startup: {script_path}")
            print(f"🐳 Dockerfile: {dockerfile_path}")
            print(f"🔧 Docker Compose: {compose_path}")
            print(f"📚 Guide: {guide_path}")
            print(f"⚙️  Service: {service_path}")
            print("\n🚀 Next steps:")
            print("1. Review DEPLOYMENT_GUIDE.md")
            print("2. Configure production settings")
            print("3. Run tests: pytest tests/")
            print("4. Start application: ./start.sh")
            print("\n🌐 Access your application at: http://localhost:8000")

            return True

        except Exception as e:
            print(f"❌ Deployment failed: {e}")
            return False


def main():
    """Main deployment function."""
    parser = argparse.ArgumentParser(description="Deploy Chatbot T-SQL I4PRO")
    parser.add_argument(
        "--env", "-e",
        choices=["development", "staging", "production"],
        default="production",
        help="Deployment environment"
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip running tests during deployment"
    )

    args = parser.parse_args()

    deployer = DeployManager(environment=args.env)

    if args.skip_tests:
        # Monkey patch run_tests to always return True
        deployer.run_tests = lambda: True

    success = deployer.deploy()

    if success:
        print("\n✅ Deployment completed successfully!")
        return 0
    else:
        print("\n❌ Deployment failed!")
        return 1


if __name__ == "__main__":
    exit(main())