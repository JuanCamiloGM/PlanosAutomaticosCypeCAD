from __future__ import annotations

import argparse
from abc import ABC, abstractmethod


class IComando(ABC):
    """Un comando de la línea de comandos. Devuelve un diccionario que se imprime como JSON."""

    @property
    @abstractmethod
    def nombre(self) -> str: ...

    @property
    @abstractmethod
    def ayuda(self) -> str: ...

    @abstractmethod
    def configurar(self, parser: argparse.ArgumentParser) -> None: ...

    @abstractmethod
    def ejecutar(self, args: argparse.Namespace) -> dict: ...
