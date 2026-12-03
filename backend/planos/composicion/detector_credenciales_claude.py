from __future__ import annotations

import os


class DetectorCredencialesClaude:
    """¿Hay con qué autenticarse en la API de Claude en este PC?

    El SDK de Anthropic busca, en orden: ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN o el perfil
    que deja `ant auth login` (inicio de sesión con correo en la consola de Claude). Cada PC usa
    su propia cuenta; nada de esto se guarda en git.
    """

    def describir(self) -> str | None:
        if os.environ.get("ANTHROPIC_API_KEY"):
            return "clave en .env o en el entorno"
        if os.environ.get("ANTHROPIC_AUTH_TOKEN"):
            return "token en el entorno"
        if os.environ.get("ANTHROPIC_PROFILE") or self._hay_perfil():
            return "sesión iniciada con 'ant auth login'"
        return None

    @staticmethod
    def _hay_perfil() -> bool:
        carpetas = [os.path.join(os.path.expanduser("~"), ".config", "anthropic")]
        if os.environ.get("XDG_CONFIG_HOME"):
            carpetas.append(os.path.join(os.environ["XDG_CONFIG_HOME"], "anthropic"))
        return any(os.path.isdir(c) and os.listdir(c) for c in carpetas)
