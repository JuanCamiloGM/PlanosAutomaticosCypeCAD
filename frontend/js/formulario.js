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

function chipOrigen(origen, confianza) {
  const texto = origen === "ia" ? `IA${confianza ? " · confianza " + confianza : ""}` : "regla";
  return `<span class="chip ${origen === "ia" ? "ia" : "regla"}">${escapar(texto)}</span>`;
}

export function mostrarAnalista(analisis) {
  const a = analisis.analista;
  const cajaA = $("#analista");
  const cajaD = $("#decisiones");
  if (!a) { cajaA.innerHTML = ""; cajaD.innerHTML = ""; return; }
  const obs = a.observaciones.map((o) => `<li>${escapar(o)}</li>`).join("");
  cajaA.innerHTML = `<div class="dictamen">
      <p>${escapar(a.resumen)} ${a.con_ia ? `<span class="chip ia">${escapar(a.modelo || "IA")}</span>` : '<span class="chip regla">sin IA</span>'}</p>
      ${a.nota ? `<p class="nota">${escapar(a.nota)}</p>` : ""}
      ${obs ? `<p class="ayuda">Observaciones para revisar:</p><ul class="lista-simple">${obs}</ul>` : ""}
    </div>`;
  if (!a.decisiones.length) {
    cajaD.innerHTML = "<p class='ayuda'>No hay decisiones de criterio pendientes en este proyecto.</p>";
    return;
  }
  cajaD.innerHTML = a.decisiones.map((d, i) => `
    <div class="decision" data-clave="${escapar(d.clave)}">
      <p class="pregunta">${escapar(d.pregunta)}</p>
      <p class="contexto">${escapar(d.contexto)}</p>
      ${d.opciones.map((o) => `<label class="opcion"><input type="radio" name="decision-${i}" value="${escapar(o.id)}" ${o.id === d.recomendada ? "checked" : ""}> ${escapar(o.etiqueta)}${o.id === d.recomendada ? " (recomendada)" : ""}</label>`).join("")}
      <p class="porque">${chipOrigen(d.origen, d.confianza)} ${escapar(d.justificacion)}</p>
    </div>`).join("");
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
        <label>Paños vacíos (escalera, huecos)<input type="text" class="vacios" placeholder="p. ej. 19, 25"
          pattern="[0-9 ,]*" title="Números de paño separados por coma"></label>
        ${sugerencia(analisis, n.nivel)}
      </div>`;
    }).join("");
  }
  f.classList.remove("oculto");
}

function sugerencia(analisis, nivel) {
  const o = (analisis.analista?.orientaciones || []).find((x) => x.nivel === nivel);
  if (!o) return "";
  const texto = o.orientacion === "indeterminada" ? "el analista no pudo determinarla" : `el analista sugiere ${o.orientacion}`;
  return `<p class="sugerencia" style="grid-column: 1 / -1">Orientación: ${escapar(texto)}. ${escapar(o.justificacion)}</p>`;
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
    const vacios = $(".vacios", fila).value.split(/[ ,]+/).filter(Boolean).map(Number);
    const p = { nivel: fila.dataset.nivel, ancho_vigueta: num(".ancho"), separacion_ejes: num(".sep"), altura_placa: num(".alto"), orientacion: $(".orient", fila).value, vacios };
    if (vacios.some((x) => !Number.isInteger(x) || x < 1)) errores.push(`Placa ${p.nivel}: paños vacíos inválidos`);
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
    respuestas: leerRespuestas(),
  };
}

function leerRespuestas() {
  const respuestas = {};
  document.querySelectorAll(".decision").forEach((d) => {
    const marcada = d.querySelector("input[type=radio]:checked");
    if (marcada) respuestas[d.dataset.clave] = marcada.value;
  });
  return respuestas;
}
