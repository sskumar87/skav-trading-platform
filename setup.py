"""
Setup script for SKAV Trading Platform (Core)
"""
from setuptools import setup, find_packages
from pathlib import Path

this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name="skav-trading-platform",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Core messaging infrastructure for SKAV Trading Platform",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/YOUR_ORG/skav-trading-platform",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Office/Business :: Financial :: Investment",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=[
        "redis>=4.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
        ],
    },
    keywords="trading broker redis streams messaging event-driven skav",
    project_urls={
        "Documentation": "https://github.com/YOUR_ORG/skav-trading-platform",
        "Source": "https://github.com/YOUR_ORG/skav-trading-platform",
        "Tracker": "https://github.com/YOUR_ORG/skav-trading-platform/issues",
        "MT5 Service": "https://github.com/YOUR_ORG/mt5-service",
        "Strategy Service": "https://github.com/YOUR_ORG/strategy-service",
    },
)
