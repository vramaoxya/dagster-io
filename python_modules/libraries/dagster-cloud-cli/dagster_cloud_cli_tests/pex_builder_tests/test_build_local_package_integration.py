import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from dagster_cloud_cli.core.pex_builder.package_manager import detect_package_manager


@pytest.mark.integration
@pytest.mark.skipif(not shutil.which("uv"), reason="uv not installed")
class TestBuildLocalPackageUV:
    """Integration tests with real uv environments."""

    def test_build_with_uv_environment(self):
        """Create a uv venv without pip, verify local package builds successfully."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Setup: Create uv virtualenv (no pip)
            venv_path = Path(tmpdir) / "venv"
            # Use current python if 3.12 is not available
            subprocess.run(["uv", "venv", "--no-pip", str(venv_path)], check=True)

            if os.name == "nt":
                python_interp = str(venv_path / "Scripts" / "python.exe")
            else:
                python_interp = str(venv_path / "bin" / "python")

            # Create minimal local package
            pkg_dir = Path(tmpdir) / "local_pkg"
            pkg_dir.mkdir()
            (pkg_dir / "pyproject.toml").write_text(
                """
[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "test-pkg"
version = "0.1.0"
"""
            )
            (pkg_dir / "test_pkg.py").write_text("__version__ = '0.1.0'")

            # Test: Should detect uv and install successfully
            pm = detect_package_manager(python_interp)
            assert pm.name == "uv"

            target_dir = Path(tmpdir) / "target"
            cmd = pm.build_install_command(str(target_dir), python_interp)
            subprocess.run(cmd, check=True, cwd=pkg_dir)

            # Verify installation
            assert (target_dir / "test_pkg.py").exists()


@pytest.mark.integration
class TestBuildLocalPackagePip:
    """Integration tests with standard pip environments."""

    def test_build_with_pip_environment(self):
        """Verify pip environments continue to work."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Setup: Create standard virtualenv (has pip)
            venv_path = Path(tmpdir) / "venv"
            subprocess.run(["python", "-m", "venv", str(venv_path)], check=True)

            if os.name == "nt":
                python_interp = str(venv_path / "Scripts" / "python.exe")
                # Windows venv sometimes needs pip upgraded or installed
                subprocess.run([python_interp, "-m", "pip", "install", "--upgrade", "pip"], check=False)
            else:
                python_interp = str(venv_path / "bin" / "python")

            # Create minimal local package
            pkg_dir = Path(tmpdir) / "local_pkg"
            pkg_dir.mkdir()
            (pkg_dir / "pyproject.toml").write_text(
                """
[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "test-pkg"
version = "0.1.0"
"""
            )
            (pkg_dir / "test_pkg.py").write_text("__version__ = '0.1.0'")

            # Test: Should detect pip and install successfully
            pm = detect_package_manager(python_interp)
            assert pm.name == "pip"

            target_dir = Path(tmpdir) / "target"
            cmd = pm.build_install_command(str(target_dir), python_interp)
            subprocess.run(cmd, check=True, cwd=pkg_dir)

            # Verify installation
            assert (target_dir / "test_pkg.py").exists()
