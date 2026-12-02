// Arma el formulario con lo que devolvió el análisis y lee la solicitud de generación.
const $ = (sel, raiz = document) => raiz.querySelector(sel);

function escapar(t) {
  return String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

export function mostrarResumen(analisis) {
  const caja = $("#resumen-analisis");
  const fuentes = analisis.fuentes.map((f) => `<li>${escapar(f.nombre)}: ${escapar(Object.entries(f.marcos).map(([k, v]) => `${k} ${v}`).join(", "))}</li>`).join("");
  const avisos = analisis.avisos.map((a) => `<li>${escapar(a)}</li>`).join("");
  caja.innerHTML = `
    <p><b>${escapar(analisis.codigo || "Sin código")}</b> · ${analisis.dwgs.length} DWG de CYPE ·
      memoria: ${analisis.memoria ? "encontrada" : "<span class='error'>no encontrada</span>"}</p>
    <ul class="lista-simple">${fuentes}</ul>
    ${avisos ? `<p class="ayuda">Avisos:</p><ul class="lista-simple">${avisos}</ul>` : ""}`;
  caja.classList.remove("oculto");
}

export function prepararFormulario(analisis) {
  const f = $("#formulario");
  f.codigo.value = analisis.codigo || "";
  f.anio.value = new Date().getFullYear();
  const cont = $("#placas");
  if (!analisis.niveles.length) {
    cont.innerHTML = "<p class='ayuda'>CYPE no trae plantas de pisos en este proyecto.</p>";
  } else {
    cont.innerHTML = analisis.niveles.map((n, i) => {
      const l = n.losa_cype || {};
      const v = (x) => (x == null ? "" : x);
      return `<div class="placa" data-nivel="${escapar(n.nivel)}">
        <label class="nivel"><input type="checkbox" class="usar" ${n.losa_cype ? "checked" : ""}> ${escapar(n.nivel)}</label>
        <label>Ancho vigueta (m)<input type="number" step="0.01" min="0.05" class="ancho" value="${v(l.ancho_vigueta)}"></label>
        <label>Separación a ejes (m)<input type="number" step="0.01" min="0.2" class="sep" value="${v(l.separacion_ejes)}"></label>
        <label>Altura placa (m)<input type="number" step="0.01" min="0.1" class="alto" value="${v(l.altura_placa)}"></label>
        <label>Orientación<select class="orient"><option value="">— elegir —</option>
          <option value="vertical">Viguetas verticales (en Y)</option>
          <option value="horizontal">Viguetas horizontales (en X)</option></select></label>
      </div>`;
    }).join("");
  }
  f.classList.remove("oculto");
}

export function leerSolicitud(carpeta) {
  const f = $("#formulario");
  f.querySelectorAll("input, select, textarea").forEach((el) => el.classList.add("tocado"));
  const errores = [];
  if (!f.checkValidity()) errores.push("Complete los datos obligatorios del rótulo y la numeración de ejes");
  const radio = (n) => f.querySelector(`input[name="${n}"]:checked`)?.value;
  const placas = [];
  f.querySelectorAll(".placa").forEach((fila) => {
    if (!$(".usar", fila).checked) return;
    const num = (c) => parseFloat($(c, fila).value);
    const p = { nivel: fila.dataset.nivel, ancho_vigueta: num(".ancho"), separacion_ejes: num(".sep"), altura_placa: num(".alto"), orientacion: $(".orient", fila).value };
    if (!p.orientacion || [p.ancho_vigueta, p.separacion_ejes, p.altura_placa].some(Number.isNaN)) {
      errores.push(`Placa ${p.nivel}: complete medidas y orientación`);
    }
    placas.push(p);
  });
  if (errores.length) throw new Error(errores.join(" · "));
  return {
    carpeta,
    rotulo: {
      codigo: f.codigo.value.trim(), anio: f.anio.value.trim(), version: f.version.value.trim(),
      lineas_proyecto: f.lineas_proyecto.value.split("\n").map((s) => s.trim()).filter(Boolean),
      disenador: f.disenador.value, matricula_disenador: f.matricula_disenador.value,
      geotecnista: f.geotecnista.value, matricula_geotecnista: f.matricula_geotecnista.value,
      nivel_cimentacion: f.nivel_cimentacion.value,
    },
    numeracion: { letras_en: radio("letras_en"), sentido_x: radio("sentido_x"), sentido_y: radio("sentido_y") },
    placas,
  };
}
