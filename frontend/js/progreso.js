// Muestra el avance de los agentes consultando la API.
import { api } from "./api.js";

const $ = (sel) => document.querySelector(sel);
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

export function seguir(id) {
  const lista = $("#lista-agentes");
  const filas = new Map();
  let desde = 0;
  lista.innerHTML = "";
  $("#resultado").innerHTML = "";
  $("#progreso").classList.remove("oculto");

  const pintar = (e) => {
    let li = filas.get(e.agente);
    if (!li) {
      li = document.createElement("li");
      li.innerHTML = `<span class="punto"></span><span class="nombre"></span><span class="msg"></span>`;
      lista.appendChild(li);
      filas.set(e.agente, li);
    }
    li.className = e.estado;
    li.querySelector(".nombre").textContent = e.agente;
    li.querySelector(".msg").textContent = e.mensaje;
    $("#relleno").style.width = `${Math.round((100 * e.paso) / e.total)}%`;
  };

  return new Promise((resolver) => {
    const ciclo = async () => {
      try {
        const t = await api.trabajo(id, desde);
        t.eventos.forEach(pintar);
        desde += t.eventos.length;
        if (t.terminado) {
          mostrarResultado(id, t);
          resolver(t);
          return;
        }
      } catch (ex) {
        $("#resultado").innerHTML = `<p class="error">${esc(ex.message)}</p>`;
      }
      setTimeout(ciclo, 1200);
    };
    ciclo();
  });
}

function mostrarResultado(id, t) {
  const caja = $("#resultado");
  if (t.error || !t.reporte) {
    caja.innerHTML = `<p class="error">La generación falló: ${esc(t.error)}</p>`;
    return;
  }
  const r = t.reporte;
  const archivos = r.archivos.map((a) => `<li>${esc(a)}</li>`).join("");
  caja.innerHTML = `
    <div class="resumen">
      <div class="${r.integridad_ok ? "bien" : "mal"}"><span>Integridad CYPE</span><b>${r.integridad_ok ? "OK" : "REVISAR"}</b></div>
      <div><span>Hojas</span><b>${r.hojas.length}</b></div>
      <div class="${r.total_errores ? "mal" : "bien"}"><span>Errores</span><b>${r.total_errores}</b></div>
      <div><span>Avisos</span><b>${r.total_avisos}</b></div>
    </div>
    <p><a href="${api.urlReporte(id)}" target="_blank" rel="noopener">Abrir reporte completo</a></p>
    <ul class="lista-simple">${archivos}</ul>`;
}
