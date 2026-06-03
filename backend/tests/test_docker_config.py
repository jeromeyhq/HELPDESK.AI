"""
Docker configuration tests for HELPDESK.AI

Tests verify:
1. Dockerfile syntax and structure
2. Docker Compose configuration validity
3. Multi-stage build optimization
4. Security best practices
"""

import os
import subprocess
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).parent.parent.parent


class TestDockerfileExists:
    """Verify Docker files exist and are properly structured."""

    def test_dockerfile_exists(self):
        """Root Dockerfile should exist."""
        dockerfile = PROJECT_ROOT / "Dockerfile"
        assert dockerfile.exists(), "Dockerfile not found in project root"

    def test_dockerfile_multistage_exists(self):
        """Multi-stage Dockerfile should exist."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        assert dockerfile.exists(), "Dockerfile.multi-stage not found"

    def test_docker_compose_exists(self):
        """docker-compose.yml should exist."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        assert compose.exists(), "docker-compose.yml not found"

    def test_docker_compose_production_exists(self):
        """docker-compose.production.yml should exist."""
        compose = PROJECT_ROOT / "docker-compose.production.yml"
        assert compose.exists(), "docker-compose.production.yml not found"


class TestDockerfileStructure:
    """Verify Dockerfile structure and best practices."""

    def test_multistage_has_builder_stage(self):
        """Multi-stage Dockerfile should have builder stage."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "FROM" in content, "Dockerfile must have FROM instruction"
        assert "AS builder" in content or "AS python-deps" in content, \
            "Multi-stage Dockerfile should have builder stage"

    def test_multistage_has_production_stage(self):
        """Multi-stage Dockerfile should have production stage."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "AS production" in content, \
            "Multi-stage Dockerfile should have production stage"

    def test_dockerfile_uses_slim_base(self):
        """Dockerfile should use slim base image for smaller size."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "python:" in content and "slim" in content, \
            "Dockerfile should use python:slim base image"

    def test_dockerfile_cleans_apt_cache(self):
        """Dockerfile should clean apt cache to reduce image size."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "rm -rf /var/lib/apt/lists/*" in content, \
            "Dockerfile should clean apt cache"

    def test_dockerfile_sets_non_root_user(self):
        """Production Dockerfile should use non-root user."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "USER" in content, "Dockerfile should set non-root user"

    def test_dockerfile_has_healthcheck(self):
        """Dockerfile should include health check."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "HEALTHCHECK" in content, "Dockerfile should have HEALTHCHECK"

    def test_dockerfile_exposes_port(self):
        """Dockerfile should expose application port."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "EXPOSE" in content, "Dockerfile should EXPOSE port"
        assert "7860" in content, "Dockerfile should expose port 7860"


class TestDockerCompose:
    """Verify Docker Compose configuration."""

    def test_compose_has_backend_service(self):
        """docker-compose.yml should have backend service."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        content = compose.read_text()
        
        assert "backend:" in content, "docker-compose should have backend service"

    def test_compose_has_redis_service(self):
        """docker-compose.yml should have redis service."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        content = compose.read_text()
        
        assert "redis:" in content, "docker-compose should have redis service"

    def test_compose_production_has_healthcheck(self):
        """Production compose should have health checks."""
        compose = PROJECT_ROOT / "docker-compose.production.yml"
        content = compose.read_text()
        
        assert "healthcheck:" in content, \
            "Production compose should have healthcheck"

    def test_compose_production_has_resource_limits(self):
        """Production compose should have resource limits."""
        compose = PROJECT_ROOT / "docker-compose.production.yml"
        content = compose.read_text()
        
        assert "deploy:" in content or "resources:" in content, \
            "Production compose should have resource limits"

    def test_compose_has_volumes(self):
        """docker-compose should define volumes for persistence."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        content = compose.read_text()
        
        assert "volumes:" in content, "docker-compose should define volumes"

    def test_compose_has_networks(self):
        """docker-compose should define networks."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        content = compose.read_text()
        
        assert "networks:" in content, "docker-compose should define networks"


class TestDockerIgnore:
    """Verify .dockerignore exists and is properly configured."""

    def test_dockerignore_exists(self):
        """.dockerignore should exist."""
        dockerignore = PROJECT_ROOT / ".dockerignore"
        assert dockerignore.exists(), ".dockerignore not found"

    def test_dockerignore_excludes_git(self):
        """.dockerignore should exclude .git directory."""
        dockerignore = PROJECT_ROOT / ".dockerignore"
        content = dockerignore.read_text()
        
        assert ".git" in content, ".dockerignore should exclude .git"

    def test_dockerignore_excludes_python_cache(self):
        """.dockerignore should exclude Python cache."""
        dockerignore = PROJECT_ROOT / ".dockerignore"
        content = dockerignore.read_text()
        
        assert "__pycache__" in content or "*.pyc" in content, \
            ".dockerignore should exclude Python cache"


class TestDockerBuildOptimization:
    """Verify Docker build optimization strategies."""

    def test_requirements_copied_separately(self):
        """Requirements should be copied before application code for caching."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        # Find positions of COPY instructions
        lines = content.split("\n")
        req_copy_line = None
        app_copy_line = None
        
        for i, line in enumerate(lines):
            if "COPY" in line and "requirements.txt" in line:
                req_copy_line = i
            if "COPY" in line and ("backend" in line or "app" in line):
                if req_copy_line is not None:
                    app_copy_line = i
                    break
        
        if req_copy_line is not None and app_copy_line is not None:
            assert req_copy_line < app_copy_line, \
                "Requirements should be copied before application code for better caching"

    def test_pip_install_uses_no_cache_dir(self):
        """pip install should use --no-cache-dir to reduce image size."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        assert "--no-cache-dir" in content, \
            "pip install should use --no-cache-dir"

    def test_multiple_run_commands_for_caching(self):
        """Dockerfile should use multiple RUN commands for better caching."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        # Count RUN instructions
        run_count = content.count("\nRUN ")
        
        assert run_count > 3, \
            "Dockerfile should have multiple RUN commands for layer caching"


class TestSecurityBestPractices:
    """Verify security best practices in Docker configuration."""

    def test_no_secrets_in_dockerfile(self):
        """Dockerfile should not contain hardcoded secrets."""
        dockerfile = PROJECT_ROOT / "Dockerfile.multi-stage"
        content = dockerfile.read_text()
        
        # Check for common secret patterns
        secret_patterns = [
            "password",
            "secret",
            "api_key",
            "sk-",
            "key=",
        ]
        
        for pattern in secret_patterns:
            # Allow environment variable references
            if pattern in content.lower():
                # Check if it's an ENV instruction (acceptable)
                lines = content.split("\n")
                for line in lines:
                    if pattern in line.lower() and not line.strip().startswith("ENV"):
                        # Check if it's a variable reference like ${VAR}
                        if "${" not in line and "$" + pattern.upper() not in line:
                            pytest.fail(
                                f"Potential hardcoded secret found: {pattern}"
                            )

    def test_compose_uses_env_file(self):
        """docker-compose should support .env file for secrets."""
        compose = PROJECT_ROOT / "docker-compose.yml"
        content = compose.read_text()
        
        # Check for environment variable usage
        assert "${" in content or "env_file:" in content, \
            "docker-compose should use environment variables or env_file"


@pytest.mark.skipif(
    not os.environ.get("DOCKER_AVAILABLE"),
    reason="Docker not available in test environment"
)
class TestDockerBuild:
    """Integration tests for Docker build (requires Docker)."""

    def test_dockerfile_builds_successfully(self):
        """Dockerfile should build without errors."""
        result = subprocess.run(
            ["docker", "build", "-t", "helpdesk-test:latest", "-f", "Dockerfile.multi-stage", "--target", "production", "."],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )
        
        assert result.returncode == 0, f"Docker build failed: {result.stderr}"

    def test_docker_compose_validates(self):
        """docker-compose.yml should be valid."""
        result = subprocess.run(
            ["docker", "compose", "config"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )
        
        assert result.returncode == 0, \
            f"docker-compose validation failed: {result.stderr}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
