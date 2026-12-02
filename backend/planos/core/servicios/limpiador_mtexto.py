import re


class LimpiadorMtexto:
    """Quita los códigos de formato de MTEXT (\\P, {\\C256;...}, \\pi..., etc.)."""

    _CODIGOS = re.compile(r"\\[ACcFfHhLlOoQqTtWwpS][^;\\{}]*;?")

    def limpiar(self, texto: str) -> str:
        t = texto.replace("\\P", "\n").replace("^I", " ")
        t = self._CODIGOS.sub("", t)
        t = t.replace("{", "").replace("}", "").replace("\\~", " ")
        t = t.replace("%%c", "Ø").replace("%%C", "Ø")
        return "\n".join(linea.strip() for linea in t.splitlines()).strip()
