from setuptools import setup, find_packages

setup(
    name="resolve-mcp-server",
    version="0.1.0",
    description="MCP server bridging DaVinci Resolve with Claude AI",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.9",
    install_requires=[
        "mcp>=0.1.0",
        "pydantic>=2.0.0",
        "google-generativeai>=0.3.0",
        "openai>=1.0.0",
        "pillow>=10.0.0",
        "opencv-python>=4.8.0",
        "ffmpeg-python>=0.2.1",
        "python-dotenv>=1.0.0",
        "click>=8.1.0",
    ],
    entry_points={
        "console_scripts": [
            "resolve-mcp=main:cli",
        ],
    },
)
