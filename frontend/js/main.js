// Flujo de la pantalla: analizar -> completar datos -> generar -> seguir el avance.
import { api } from "./api.js";
import { leerSolicitud, mostrarAnalista, mostrarResumen, prepararFormulario } from "./formulario.js";
import { seguir } from "./progreso.js";

const $ = (sel) => document.querySelector(sel);
let carpetaAnalizada = null;

async function iniciar() {
  try {
    const e = await api.estado();
    const chip = $("#estado-autocad");
    chip.textContent = `${e.autocad ? "AutoCAD listo" : "AutoCAD no encontrado"} · ${e.ia ? "IA activa" : "IA sin clave"} · v${e.version}`;
    chip.classList.add(e.autocad ? "ok" : "mal");
    const proyectos = await api.proyectos();
    $("#lista-proyectos").innerHTML = proyectos.map((p) => `<option value="${p.replace(/"/g, "&quot;")}">`).join("");
  } catch (ex) {
    $("#estado-autocad").textContent = ex.message;
  }
}

$("#btn-analizar").addEventListener("click", async () => {
  const carpeta = $("#carpeta").value.trim();
  if (!carpeta) return;
  const boton = $("#btn-analizar");
  boton.disabled = true;
  boton.textContent = "Analizando… (convierte copias de los DWG y consulta al analista)";
  try {
    const analisis = await api.analizar(carpeta);
    carpetaAnalizada = carpeta;
    mostrarResumen(analisis);
    prepararFormulario(analisis);
    mostrarAnalista(analisis);
  } catch (ex) {
    $("#resumen-analisis").classList.remove("oculto");
    $("#resumen-analisis").innerHTML = `<p class="error">${ex.message}</p>`;
  } finally {
    boton.disabled = false;
    boton.textContent = "Analizar";
  }
});

$("#formulario").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const error = $("#error-formulario");
  error.textContent = "";
  const boton = ev.submitter;
  try {
    const solicitud = leerSolicitud(carpetaAnalizada);
    boton.disabled = true;
    const { id } = await api.generar(solicitud);
    await seguir(id);
  } catch (ex) {
    error.textContent = ex.message;
  } finally {
    boton.disabled = false;
  }
});

iniciar();
