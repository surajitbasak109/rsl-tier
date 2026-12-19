"""rsl-tier: Raid Shadow Legends tier list viewer."""

__version__ = "0.1.0"

__all__ = ["__version__", "main"]


def main():
    from cli import main as _main

    return _main()
