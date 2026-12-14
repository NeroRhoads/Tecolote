#!/usr/bin/env python3
"""Convierte el código de KeePassDX en Tecolote.

Uso: python3 preparar.py original   (carpeta con el código de KeePassDX; lo hace el workflow).
Si el código original cambió y algo ya no coincide, se detiene diciendo qué.
"""
import pathlib
import sys

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
JAVA = pathlib.Path("app/src/main/java/com/kunzisoft/keepass")
errores = []


def leer(ruta):
    return (R / ruta).read_text(encoding="utf-8")


def escribir(ruta, texto):
    p = R / ruta
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8")


def reemplazar(ruta, viejo, nuevo, descripcion):
    texto = leer(ruta)
    n = texto.count(viejo)
    if n != 1:
        errores.append(f"{descripcion}: se esperaba 1 coincidencia en {ruta} y hay {n}")
        return
    escribir(ruta, texto.replace(viejo, nuevo))
    print(f"OK  {descripcion}")


# 1. Nombre del paquete: gonzalo.tecolote (sabor "libre", sin Google)
reemplazar(
    "app/build.gradle.kts",
    'applicationIdSuffix = ".libre"',
    'applicationId = "gonzalo.tecolote"',
    "ID de la app",
)

# 2. Nombre visible: KeePassDX -> Tecolote (se deja el crédito de la licencia)
reemplazar(
    "app/src/main/res/values/donottranslate.xml",
    '<string name="app_name" translatable="false">KeePassDX</string>',
    '<string name="app_name" translatable="false">Tecolote</string>',
    "app_name",
)
total = 0
for ruta in sorted((R / "app/src/main/res").glob("values*/strings.xml")):
    lineas = ruta.read_text(encoding="utf-8").split("\n")
    for i, linea in enumerate(lineas):
        if "<string" in linea and "html_about_licence" not in linea and "KeePassDX" in linea:
            lineas[i] = linea.replace("KeePassDX", "Tecolote")
            total += 1
    ruta.write_text("\n".join(lineas), encoding="utf-8")
print(f"OK  textos KeePassDX -> Tecolote ({total} líneas)")
if total < 10:
    errores.append(f"Textos: solo se cambiaron {total} líneas (¿cambió strings.xml?)")

# 3. Ícono (tecolote sobre cielo de noche); los vectores van al final del archivo
reemplazar_ico = [
    ("app/src/libre/res/drawable-v24/ic_launcher_foreground.xml", "FRENTE"),
    ("app/src/libre/res/drawable-v24/ic_launcher_monochrome.xml", "MONO"),
    ("app/src/libre/res/drawable-v24/ic_launcher_background.xml", "FONDO"),
]

# 4. Quetzal privilegiada de fábrica: si Quetzal está firmada con la misma
#    clave que Tecolote (alias colibri), se acepta para passkeys sin configurar nada.
PRIV = JAVA / "credentialprovider/passkey/util/PrivilegedAllowLists.kt"
reemplazar(
    PRIV,
    "    private val PRIVILEGED_LIST_ENCODING = Charsets.UTF_8\n",
    """    private val PRIVILEGED_LIST_ENCODING = Charsets.UTF_8

    // Tecolote: navegadores propios firmados con la misma clave que Tecolote
    private val TECOLOTE_NAVEGADORES = listOf("gonzalo.quetzal")

    private fun tecolotePrivilegiadas(context: Context): List<AndroidPrivilegedApp> {
        val propia = AppUtil.buildAndroidPrivilegedApp(context.packageManager, context.packageName)
            ?: return emptyList()
        if (propia.fingerprints.isEmpty()) return emptyList()
        return TECOLOTE_NAVEGADORES.map { AndroidPrivilegedApp(it, propia.fingerprints) }
    }

    private fun tecoloteOrigen(callingAppInfo: CallingAppInfo, context: Context): String? {
        if (callingAppInfo.packageName !in TECOLOTE_NAVEGADORES) return null
        return try {
            val lista = AndroidPrivilegedApp.toJsonObject(tecolotePrivilegiadas(context)).toString()
            callingAppInfo.getOrigin(lista)?.removeSuffix("/")
        } catch (e: Exception) {
            Log.w(PrivilegedAllowLists::class.simpleName, "Tecolote: firma de navegador distinta", e)
            null
        }
    }
""",
    "lista de privilegiadas de Tecolote",
)
reemplazar(
    PRIV,
    """    ): String? {
        return try {
            // Check the custom apps first""",
    """    ): String? {
        tecoloteOrigen(callingAppInfo, context)?.let { return it }
        return try {
            // Check the custom apps first""",
    "origen de Quetzal sin configurar",
)
reemplazar(
    PRIV,
    """        return try {
            val predefinedApps = mutableListOf<AndroidPrivilegedApp>()""",
    """        return tecolotePrivilegiadas(context) + try {
            val predefinedApps = mutableListOf<AndroidPrivilegedApp>()""",
    "Quetzal en la lista de predefinidas",
)

# 5. Guardar passkey sin pasos: al abrir la base para registrar una passkey,
#    Tecolote crea directo una entrada nueva (sin elegir grupo ni tocar "+").
GRUPO = JAVA / "activities/GroupActivity.kt"
reemplazar(
    GRUPO,
    """                            touchGroup(group)
                            mSearchViewModel.onMainGroupLoaded(mGroupViewModel.mainGroup)
""",
    """                            touchGroup(group)
                            mSearchViewModel.onMainGroupLoaded(mGroupViewModel.mainGroup)
                            tecoloteRegistroDirecto()
""",
    "llamada al registro directo",
)
reemplazar(
    GRUPO,
    "    private fun entrySelectedForPasskeySelection(entry: EntryInfo) {\n",
    """    // Tecolote: passkey nueva -> entrada nueva en el grupo abierto, sin preguntar
    private fun tecoloteRegistroDirecto() {
        if (intent.getBooleanExtra(TECOLOTE_REGISTRO, false)) return
        val database = mDatabase ?: return
        if (database.isReadOnly) return
        val groupId = mGroupViewModel.mainGroup?.nodeId ?: return
        val esRegistroDePasskey = with(EntrySelectionHelper) {
            intent.retrieveSpecialMode() == SpecialMode.REGISTRATION
                    && intent.retrieveTypeMode() == TypeMode.PASSKEY
        }
        if (!esRegistroDePasskey) return
        EntrySelectionHelper.doSpecialAction(
            activity = this,
            defaultAction = {},
            searchAction = {},
            selectionAction = { _, _, _ -> },
            registrationAction = { intentSenderMode, typeMode, registerInfo ->
                if (typeMode == TypeMode.PASSKEY && registerInfo?.passkey != null) {
                    intent.putExtra(TECOLOTE_REGISTRO, true)
                    mSearchViewModel.clearSearch()
                    EntryEditActivity.launchForRegistration(
                        context = this@GroupActivity,
                        database = database,
                        nodeId = groupId,
                        registerInfo = registerInfo,
                        typeMode = typeMode,
                        registrationType = EntryEditActivity.RegistrationType.CREATE,
                        activityResultLauncher = if (intentSenderMode)
                            mCredentialActivityResultLauncher else null
                    )
                    onLaunchActivitySpecialMode()
                }
            }
        )
    }

    private fun entrySelectedForPasskeySelection(entry: EntryInfo) {
""",
    "función de registro directo",
)
reemplazar(
    GRUPO,
    "    companion object {\n",
    '    companion object {\n        private const val TECOLOTE_REGISTRO = "tecolote_registro_lanzado"\n',
    "marca de registro directo",
)

# 6. Guardado automático: la pantalla de la entrada se guarda sola cuando
#    viene de una passkey nueva (si algo falla, queda abierta con el botón Guardar).
EDIT = JAVA / "activities/EntryEditActivity.kt"
reemplazar(
    EDIT,
    """                        if (uiState.loaded)
                            loadingView?.hideByFading()
                        else
                            loadingView?.showByFading()
""",
    """                        if (uiState.loaded) {
                            loadingView?.hideByFading()
                            tecoloteGuardadoAutomatico(uiState.entryInfo?.passkey != null)
                        } else {
                            loadingView?.showByFading()
                        }
""",
    "llamada al guardado automático",
)
reemplazar(
    EDIT,
    "    /**\n     * Validate the new entry or update an existing entry in the database\n",
    """    // Tecolote: guarda sola una entrada nueva que trae passkey
    private fun tecoloteGuardadoAutomatico(traePasskey: Boolean) {
        if (!traePasskey) return
        if (intent.getBooleanExtra(TECOLOTE_GUARDADO, false)) return
        if (intent.getParcelableExtraCompat<GroupId>(KEY_PARENT) == null) return
        val esRegistroDePasskey = with(EntrySelectionHelper) {
            intent.retrieveSpecialMode() == com.kunzisoft.keepass.credentialprovider.SpecialMode.REGISTRATION
                    && intent.retrieveTypeMode() == TypeMode.PASSKEY
        }
        if (!esRegistroDePasskey) return
        intent.putExtra(TECOLOTE_GUARDADO, true)
        validateButton?.postDelayed({ requestEntryValidation() }, 800)
    }

    /**
     * Validate the new entry or update an existing entry in the database
""",
    "función de guardado automático",
)
reemplazar(
    EDIT,
    "    companion object {\n",
    '    companion object {\n        private const val TECOLOTE_GUARDADO = "tecolote_guardado_automatico"\n',
    "marca de guardado automático",
)

# --- íconos (generados como vectores) ---
FRENTE = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#7A4A24"
        android:pathData="M33,25 L44,36 Q54,32 64,36 L75,25 L74.5,44 Q80,56 76,70 Q70,84 54,84 Q38,84 32,70 Q28,56 33.5,44 Z" />
    <path
        android:fillColor="#5A3518"
        android:pathData="M34.5,50 Q29,66 41,79 Q37.5,64 40.5,54 Z M73.5,50 Q79,66 67,79 Q70.5,64 67.5,54 Z" />
    <path
        android:fillColor="#C99A63"
        android:pathData="M42,62 Q54,56 66,62 Q68,76 54,80.5 Q40,76 42,62 Z" />
    <path
        android:fillColor="#3B2412"
        android:pathData="M51.6,68.6 A3.2,3.2 0 1,1 56.4,68.6 L57.2,75 L50.8,75 Z" />
    <path
        android:fillColor="#EAD3AC"
        android:pathData="M35.5,48 a9.5,9.5 0 1,0 19.0,0 a9.5,9.5 0 1,0 -19.0,0 Z M53.5,48 a9.5,9.5 0 1,0 19.0,0 a9.5,9.5 0 1,0 -19.0,0 Z" />
    <path
        android:fillColor="#F6B91A"
        android:pathData="M39,48 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0 Z M57,48 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0 Z" />
    <path
        android:fillColor="#1A1A1A"
        android:pathData="M42,48 a3,3 0 1,0 6,0 a3,3 0 1,0 -6,0 Z M60,48 a3,3 0 1,0 6,0 a3,3 0 1,0 -6,0 Z" />
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M45.3,46.6 a1.1,1.1 0 1,0 2.2,0 a1.1,1.1 0 1,0 -2.2,0 Z M63.3,46.6 a1.1,1.1 0 1,0 2.2,0 a1.1,1.1 0 1,0 -2.2,0 Z" />
    <path
        android:fillColor="#E07B1A"
        android:pathData="M51.5,54 L56.5,54 L54,59.8 Z" />
</vector>
'''
MONO = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#FFFFFFFF"
        android:fillType="evenOdd"
        android:pathData="M33,25 L44,36 Q54,32 64,36 L75,25 L74.5,44 Q80,56 76,70 Q70,84 54,84 Q38,84 32,70 Q28,56 33.5,44 Z M39,48 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0 Z M57,48 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0 Z M51.5,54 L56.5,54 L54,59.8 Z M51.6,68.6 A3.2,3.2 0 1,1 56.4,68.6 L57.2,75 L50.8,75 Z" />
</vector>
'''
FONDO = r'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#13263F"
        android:pathData="M0,0 L108,0 L108,108 L0,108 Z" />
</vector>
'''
for ruta, nombre in reemplazar_ico:
    escribir(ruta, {"FRENTE": FRENTE, "MONO": MONO, "FONDO": FONDO}[nombre])
print("OK  ícono de Tecolote")

if errores:
    print("\n*** El código de KeePassDX cambió; esto no se pudo aplicar: ***")
    for e in errores:
        print(" - " + e)
    sys.exit(1)
print("\nTecolote listo para compilar.")
