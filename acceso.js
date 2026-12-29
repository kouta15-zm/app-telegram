// Acceso con usuario y contraseña (Firebase Authentication + Firestore)
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import { getAuth, onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword,
  setPersistence, browserLocalPersistence, browserSessionPersistence, signOut } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
import { getFirestore, doc, getDoc, setDoc, updateDoc, deleteDoc, collection, query, where, getDocs, serverTimestamp }
  from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const firebaseConfig = {
  apiKey: "AIzaSyBz2rGt_7ZHi33aN0IbKzeMN4QvjrtqYD4",
  authDomain: "videos-jw-app.firebaseapp.com",
  projectId: "videos-jw-app",
  storageBucket: "videos-jw-app.firebasestorage.app",
  messagingSenderId: "364010048681",
  appId: "1:364010048681:web:512520690b2a961a406db8"
};
const ADMIN_UID = "GMwEvveQfhbHwQtshF468UEueIy2";
const CORREO_AVISO = "daniel.montenegrotclis@gmail.com";
const DOMINIO = "@jwvideos.app"; // el usuario "kou" entra como kou@jwvideos.app

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
const $ = id => document.getElementById(id);
const caja = $("acceso");
const correo = u => u.trim().toLowerCase().replace(/[^a-z0-9._-]/g, "") + DOMINIO;
const errores = {
  "auth/invalid-credential": "Usuario o contraseña incorrectos.",
  "auth/wrong-password": "Usuario o contraseña incorrectos.",
  "auth/user-not-found": "Usuario o contraseña incorrectos.",
  "auth/too-many-requests": "Demasiados intentos. Esperá unos minutos.",
  "auth/email-already-in-use": "Ese usuario ya existe. Elegí otro.",
  "auth/weak-password": "La contraseña debe tener al menos 6 caracteres.",
  "auth/network-request-failed": "Sin conexión. Probá de nuevo."
};
const msg = e => errores[e?.code] || "No se pudo completar. Probá de nuevo.";

function mostrar(html) { caja.innerHTML = html; caja.hidden = false; }

function vistaLogin(aviso = "") {
  mostrar(`<form id="fLogin" autocomplete="on">
    <h1>Videos</h1><p>Ingresá con tu usuario</p>
    <input id="lu" placeholder="Usuario" autocomplete="username" autocapitalize="none" required>
    <input id="lp" type="password" placeholder="Contraseña" autocomplete="current-password" required>
    <label><input id="lr" type="checkbox" checked> Recordarme en este dispositivo</label>
    <button class="prin">Entrar</button>
    <div class="err" id="le">${aviso}</div>
    <button type="button" class="link" id="irPedir">¿No tenés usuario? Pedir acceso</button>
  </form>`);
  $("irPedir").onclick = vistaPedir;
  $("fLogin").onsubmit = async e => {
    e.preventDefault(); $("le").textContent = "Entrando…";
    try {
      await setPersistence(auth, $("lr").checked ? browserLocalPersistence : browserSessionPersistence);
      await signInWithEmailAndPassword(auth, correo($("lu").value), $("lp").value);
    } catch (er) { $("le").textContent = msg(er); }
  };
}

function vistaPedir() {
  mostrar(`<form id="fPedir">
    <h1>Pedir acceso</h1><p>Tu solicitud le llega al administrador para que la apruebe.</p>
    <input id="pn" placeholder="Tu nombre" required maxlength="60">
    <input id="pu" placeholder="Usuario que querés usar" autocapitalize="none" required maxlength="30" pattern="[A-Za-z0-9._-]{3,30}" title="3 a 30 letras o números, sin espacios">
    <input id="pp" type="password" placeholder="Contraseña (mínimo 6)" autocomplete="new-password" required minlength="6">
    <input id="pm" placeholder="¿Quién te invitó? (opcional)" maxlength="120">
    <button class="prin">Enviar solicitud</button>
    <div class="err" id="pe"></div>
    <button type="button" class="link" id="irLogin">Ya tengo usuario</button>
  </form>`);
  $("irLogin").onclick = () => vistaLogin();
  $("fPedir").onsubmit = async e => {
    e.preventDefault(); $("pe").textContent = "Enviando…";
    const usuario = $("pu").value.trim().toLowerCase(), nombre = $("pn").value.trim(), nota = $("pm").value.trim();
    try {
      await setPersistence(auth, browserLocalPersistence);
      const cred = await createUserWithEmailAndPassword(auth, correo(usuario), $("pp").value);
      await setDoc(doc(db, "usuarios", cred.user.uid), { usuario, nombre, nota, aprobado: false, creado: serverTimestamp() });
      // Aviso por correo al administrador
      fetch(`https://formsubmit.co/ajax/${CORREO_AVISO}`, {
        method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ _subject: `Solicitud de acceso a Videos: ${nombre} (${usuario})`, Nombre: nombre, Usuario: usuario,
          Invitado_por: nota || "-", Aprobar_en: location.href.split("#")[0] + " → Solicitudes de acceso", _template: "table", _captcha: "false" })
      }).catch(() => {});
      vistaPendiente();
    } catch (er) { $("pe").textContent = msg(er); }
  };
}

function vistaPendiente() {
  mostrar(`<div class="caja"><h1>Solicitud enviada</h1>
    <p>Cuando el administrador apruebe tu acceso, vas a poder entrar con tu usuario y contraseña.</p>
    <button class="prin" id="reint">Ya me aprobaron, entrar</button>
    <button class="link" id="sal">Cerrar sesión</button></div>`);
  $("reint").onclick = () => location.reload();
  $("sal").onclick = () => signOut(auth);
}

// Favoritos y Ver después de cada usuario, guardados en la nube
let refListas = null, espera = null;
async function cargarListas(uid) {
  refListas = doc(db, "usuarios", uid, "datos", "listas");
  try {
    const d = (await getDoc(refListas)).data() || {};
    FAV.clear(); (d.favoritos || []).forEach(x => FAV.add(x));
    TARDE.clear(); (d.verDespues || []).forEach(x => TARDE.add(x));
  } catch {}
}
window.guardarListas = () => {
  if (!refListas) return;
  clearTimeout(espera);
  espera = setTimeout(() => setDoc(refListas, { favoritos: [...FAV], verDespues: [...TARDE] }).catch(() => {}), 600);
};

// Panel del administrador: aprobar o rechazar solicitudes
window.panelAdmin = async volver => {
  pantalla("Solicitudes de acceso", volver);
  const l = $("l"); l.innerHTML = "<p class='total'>Cargando…</p>";
  try {
    const qs = await getDocs(query(collection(db, "usuarios"), where("aprobado", "==", false)));
    l.innerHTML = "";
    if (qs.empty) { el("p", "No hay solicitudes pendientes.", l).className = "vacio"; return; }
    qs.forEach(d => {
      const u = d.data(), f = el("div", "", l); f.className = "sol";
      const a = el("div", u.nombre || u.usuario, f); el("small", `Usuario: ${u.usuario}${u.nota ? " · " + u.nota : ""}`, a);
      const b = el("div", "", f);
      boton(b, "Aprobar", true, async () => { await updateDoc(d.ref, { aprobado: true }); f.remove(); });
      boton(b, "Rechazar", false, async () => { if (confirm("¿Rechazar esta solicitud?")) { await deleteDoc(d.ref); f.remove(); } });
    });
  } catch { l.innerHTML = "<p class='vacio'>No se pudieron leer las solicitudes.</p>"; }
};

$("salir").onclick = () => signOut(auth);

onAuthStateChanged(auth, async user => {
  if (!user) { refListas = null; window.esAdmin = false; $("salir").hidden = true; vistaLogin(); return; }
  let ok = user.uid === ADMIN_UID;
  if (!ok) { try { ok = (await getDoc(doc(db, "usuarios", user.uid))).data()?.aprobado === true; } catch {} }
  if (!ok) { vistaPendiente(); return; }
  window.esAdmin = user.uid === ADMIN_UID;
  await cargarListas(user.uid);
  caja.hidden = true; $("salir").hidden = false;
  window.arrancar();
});
