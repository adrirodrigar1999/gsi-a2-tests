/**
 * Copia de seguridad de la app "GSI Tests" en tu Google Drive.
 *
 * Cómo activarlo (una sola vez):
 *  1. script.google.com → Nuevo proyecto → pega este archivo entero → Guardar.
 *  2. Implementar → Nueva implementación → tipo "Aplicación web".
 *       Ejecutar como: Yo        Quién tiene acceso: Cualquier usuario
 *  3. Autoriza el acceso a Drive (Configuración avanzada → Ir a … si Google avisa).
 *  4. Copia la URL que acaba en /exec y pégala en la app (botón de la nube).
 *
 * La CLAVE tiene que ser la misma que aparece en la app. Si la cambias aquí,
 * cámbiala también allí. Sin la clave nadie puede leer ni escribir tu copia.
 * Es un script distinto del de la app del A1: guarda en otra carpeta y otro archivo.
 */
const CLAVE   = "T37odKe22Qru-H7CO9jzmhe5PWLqHiJw";
const CARPETA = "Oposiciones GSI - copias";
const ARCHIVO = "gsi-tests-backup.json";
const COPIAS_DIARIAS = 30;

function doGet() {
  return salida({ ok: true, msg: "Copia de seguridad de GSI Tests activa. La app usa POST." });
}

function doPost(e) {
  try {
    const req = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    if (req.key !== CLAVE) return salida({ ok: false, error: "Clave incorrecta" });

    const lock = LockService.getScriptLock();
    lock.waitLock(20000);
    try {
      const carpeta = obtenerCarpeta();
      const archivo = buscar(carpeta, ARCHIVO);
      let guardado = { v: 1, hist: [], marks: {} };
      if (archivo) {
        try { guardado = JSON.parse(archivo.getBlob().getDataAsString("UTF-8")); } catch (x) {}
      }
      if (req.action === "load") return salida({ ok: true, data: guardado });

      const datos = req.data || {};
      const entrante = Array.isArray(datos.hist) ? datos.hist : [];
      const unido = {
        v: 1,
        actualizado: new Date().toISOString(),
        hist: fusionar(guardado.hist || [], entrante),
        // preguntas marcadas: se unen las del móvil y las de Drive
        marks: Object.assign({}, guardado.marks || {}, datos.marks || {})
      };
      const json = JSON.stringify(unido);
      if (archivo) archivo.setContent(json);
      else carpeta.createFile(ARCHIVO, json, MimeType.PLAIN_TEXT);

      // copia del día (se sobrescribe durante el día; se guardan las últimas 30)
      const dia = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), "yyyy-MM-dd");
      const nombreDia = "copia-" + dia + ".json";
      const copiaDia = buscar(carpeta, nombreDia);
      if (copiaDia) copiaDia.setContent(json);
      else carpeta.createFile(nombreDia, json, MimeType.PLAIN_TEXT);
      podar(carpeta);

      return salida({ ok: true, data: unido });
    } finally {
      lock.releaseLock();
    }
  } catch (err) {
    return salida({ ok: false, error: String(err) });
  }
}

// Une dos historiales sin duplicar: cada test terminado tiene un id único "u".
function fusionar(a, b) {
  const m = {};
  a.concat(b).forEach(function (h) { if (h && h.u && !m[h.u]) m[h.u] = h; });
  return Object.keys(m).map(function (k) { return m[k]; })
    .sort(function (x, y) { return x.ts - y.ts; });
}

function obtenerCarpeta() {
  const it = DriveApp.getFoldersByName(CARPETA);
  return it.hasNext() ? it.next() : DriveApp.createFolder(CARPETA);
}

function buscar(carpeta, nombre) {
  const it = carpeta.getFilesByName(nombre);
  return it.hasNext() ? it.next() : null;
}

function podar(carpeta) {
  const it = carpeta.getFiles(), copias = [];
  while (it.hasNext()) {
    const f = it.next();
    if (/^copia-\d{4}-\d{2}-\d{2}\.json$/.test(f.getName())) copias.push(f);
  }
  copias.sort(function (x, y) { return x.getName() < y.getName() ? 1 : -1; });
  copias.slice(COPIAS_DIARIAS).forEach(function (f) { f.setTrashed(true); });
}

function salida(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
