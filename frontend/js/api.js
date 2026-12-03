// Acceso a la API local. Todas las llamadas devuelven JSON o lanzan Error con el mensaje del servidor.
async function pedir(ruta, opciones = {}) {
  const r = await fetch(ruta, { headers: { "Content-Type": "application/json" }, ...opciones });
  const cuerpo = await r.json().catch(() => ({}));
  if (!r.ok) {
    const detalle = Array.isArray(cuerpo.detail) ? cuerpo.detail.map((d) => (typeof d === "string" ? d : d.msg)).join("; ") : cuerpo.detail;
    throw new Error(detalle || `Error ${r.status}`);
  }
  return cuerpo;
}

export const api = {
  estado: () => pedir("/api/estado"),
  proyectos: () => pedir("/api/proyectos"),
  analizar: (carpeta) => pedir("/api/analizar", { method: "POST", body: JSON.stringify({ carpeta }) }),
  generar: (solicitud) => pedir("/api/generar", { method: "POST", body: JSON.stringify(solicitud) }),
  trabajo: (id, desde) => pedir(`/api/trabajos/${id}?desde=${desde}`),
  urlReporte: (id) => `/api/trabajos/${id}/reporte`,
};
