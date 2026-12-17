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
        if 'name="style_name_forest"' in linea:  # nombre del tema principal ("Bosque")
            lineas[i] = linea[:linea.index(">") + 1] + "Tecolote</string>"
    ruta.write_text("\n".join(lineas), encoding="utf-8")
print(f"OK  textos KeePassDX -> Tecolote ({total} líneas)")
if total < 10:
    errores.append(f"Textos: solo se cambiaron {total} líneas (¿cambió strings.xml?)")

# 2b. Título de la pantalla principal: "KeePass" + "DX" -> "Teco" + "lote"
reemplazar(
    "app/src/main/res/values/donottranslate.xml",
    '<string name="app_name_part1" translatable="false">KeePass</string>',
    '<string name="app_name_part1" translatable="false">Teco</string>',
    "título parte 1",
)
reemplazar(
    "app/src/main/res/values/donottranslate.xml",
    '<string name="app_name_part2" translatable="false">DX</string>',
    '<string name="app_name_part2" translatable="false">lote</string>',
    "título parte 2",
)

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
#    Tecolote la agrega a la entrada del mismo sitio (si hay una sola sin passkey)
#    o crea una entrada nueva, sin elegir grupo ni tocar "+".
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
    """    // Tecolote: passkey nueva -> entrada del sitio o entrada nueva, sin preguntar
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
                val passkey = registerInfo?.passkey
                if (typeMode == TypeMode.PASSKEY && passkey != null) {
                    intent.putExtra(TECOLOTE_REGISTRO, true)
                    val launcher = if (intentSenderMode) mCredentialActivityResultLauncher else null
                    tecoloteBuscarEntradaDelSitio(database, passkey.relyingParty) { entrada ->
                        mSearchViewModel.clearSearch()
                        // Si ya hay UNA entrada del sitio sin passkey, se agrega ahí
                        // (conserva usuario y contraseña); si no, entrada nueva.
                        EntryEditActivity.launchForRegistration(
                            context = this@GroupActivity,
                            database = database,
                            nodeId = entrada?.nodeId ?: groupId,
                            registerInfo = registerInfo,
                            typeMode = typeMode,
                            registrationType = if (entrada != null)
                                EntryEditActivity.RegistrationType.UPDATE
                            else
                                EntryEditActivity.RegistrationType.CREATE,
                            activityResultLauncher = launcher
                        )
                        onLaunchActivitySpecialMode()
                    }
                }
            }
        )
    }

    // Tecolote: busca por dirección (URL) una sola entrada del sitio que aún no tenga passkey
    private fun tecoloteBuscarEntradaDelSitio(
        database: ContextualDatabase,
        sitio: String,
        listoOriginal: (EntryInfo?) -> Unit
    ) {
        var llamado = false
        val listo: (EntryInfo?) -> Unit = {
            if (!llamado) {
                llamado = true
                listoOriginal(it)
            }
        }
        try {
            val busqueda = SearchInfo().apply { webDomain = sitio }
            if (busqueda.webDomain == null) {
                listo(null)
                return
            }
            with(SearchHelper) {
                busqueda.getSearchParametersFromSearchInfo(this@GroupActivity) { parametros ->
                    val candidatas = try {
                        database.createSearchGroupInfo(searchParameters = parametros, max = 10)
                            .getSearchResults()
                            .filter { it.passkey == null }
                    } catch (e: Exception) {
                        emptyList()
                    }
                    listo(if (candidatas.size == 1) candidatas[0] else null)
                }
            }
        } catch (e: Exception) {
            listo(null)
        }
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
    """    // Tecolote: guarda sola la entrada que recibe la passkey nueva
    private fun tecoloteGuardadoAutomatico(traePasskey: Boolean) {
        if (!traePasskey) return
        if (intent.getBooleanExtra(TECOLOTE_GUARDADO, false)) return
        val esRegistroDePasskey = with(EntrySelectionHelper) {
            intent.retrieveSpecialMode() == com.kunzisoft.keepass.credentialprovider.SpecialMode.REGISTRATION
                    && intent.retrieveTypeMode() == TypeMode.PASSKEY
        }
        if (!esRegistroDePasskey) return
        intent.putExtra(TECOLOTE_GUARDADO, true)
        validateButton?.postDelayed({
            // Si la entrada ya tenía passkey, Tecolote no la reemplaza solo: se queda el aviso
            if (!intent.getBooleanExtra(TECOLOTE_SOBRESCRIBE, false)) requestEntryValidation()
        }, 800)
    }

    /**
     * Validate the new entry or update an existing entry in the database
""",
    "función de guardado automático",
)
reemplazar(
    EDIT,
    "    companion object {\n",
    '    companion object {\n        private const val TECOLOTE_GUARDADO = "tecolote_guardado_automatico"\n        private const val TECOLOTE_SOBRESCRIBE = "tecolote_ya_tenia_passkey"\n',
    "marca de guardado automático",
)
reemplazar(
    EDIT,
    """                            is EntryEditViewModel.EntryEditEvent.ShowOverwriteMessage -> {
""",
    """                            is EntryEditViewModel.EntryEditEvent.ShowOverwriteMessage -> {
                                intent.putExtra(TECOLOTE_SOBRESCRIBE, true)
""",
    "no reemplazar passkey existente sin preguntar",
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

# 7. Tema "Tecolote": colores del tema principal (claro y oscuro) y fondo con
#    tecolotes en lugar de candados. Van en el sabor libre y reemplazan a los
#    originales sin tocar el código (los demás temas de Ajustes siguen igual).
COLORES_ORIG = leer("app/src/main/res/values/colors.xml").count('<color name="forest_theme_')
COLORES = r'''<?xml version="1.0" encoding="utf-8"?>
<!-- Tecolote: colores del tema principal (cafe de tecolote, ambar de ojos, azul noche) -->
<resources>
    <color name="forest_theme_light_primary">#7A4A24</color>
    <color name="forest_theme_light_primaryDark">#F3E6D6</color>
    <color name="forest_theme_light_onPrimary">#FFFFFF</color>
    <color name="forest_theme_light_primaryContainer">#7A4A24</color>
    <color name="forest_theme_light_onPrimaryContainer">#FFFFFF</color>
    <color name="forest_theme_light_secondary">#B07A00</color>
    <color name="forest_theme_light_onSecondary">#FFFFFF</color>
    <color name="forest_theme_light_secondaryContainer">#B07A00</color>
    <color name="forest_theme_light_onSecondaryContainer">#FFFFFF</color>
    <color name="forest_theme_light_tertiary">#2E4A6E</color>
    <color name="forest_theme_light_onTertiary">#FFFFFF</color>
    <color name="forest_theme_light_tertiaryContainer">#D3E3FF</color>
    <color name="forest_theme_light_onTertiaryContainer">#001C3A</color>
    <color name="forest_theme_light_error">#BA1A1A</color>
    <color name="forest_theme_light_errorContainer">#FFDAD6</color>
    <color name="forest_theme_light_onError">#FFFFFF</color>
    <color name="forest_theme_light_onErrorContainer">#410002</color>
    <color name="forest_theme_light_background">#FFF9F2</color>
    <color name="forest_theme_light_onBackground">#1F1B16</color>
    <color name="forest_theme_light_surface">#F7EBDD</color>
    <color name="forest_theme_light_onSurface">#3E352C</color>
    <color name="forest_theme_light_surfaceContainerLowest">#F5E8D9</color>
    <color name="forest_theme_light_surfaceContainerLow">#F4E6D6</color>
    <color name="forest_theme_light_surfaceContainer">#F1E1CF</color>
    <color name="forest_theme_light_surfaceContainerHigh">#EEDCC8</color>
    <color name="forest_theme_light_surfaceContainerHighest">#EBD7C1</color>
    <color name="forest_theme_light_surfaceVariant">#EFE0CF</color>
    <color name="forest_theme_light_onSurfaceVariant">#50453A</color>
    <color name="forest_theme_light_outline">#827568</color>
    <color name="forest_theme_light_inverseOnSurface">#FAEFE6</color>
    <color name="forest_theme_light_inverseSurface">#362F28</color>
    <color name="forest_theme_light_inversePrimary">#F0BC8C</color>
    <color name="forest_theme_night_primary">#A8672F</color>
    <color name="forest_theme_night_primaryDark">#0E1B2E</color>
    <color name="forest_theme_night_onPrimary">#FFFFFF</color>
    <color name="forest_theme_night_primaryContainer">#A8672F</color>
    <color name="forest_theme_night_onPrimaryContainer">#FFFFFF</color>
    <color name="forest_theme_night_secondary">#F6B91A</color>
    <color name="forest_theme_night_onSecondary">#13263F</color>
    <color name="forest_theme_night_secondaryContainer">#F6B91A</color>
    <color name="forest_theme_night_onSecondaryContainer">#13263F</color>
    <color name="forest_theme_night_tertiary">#E8C9A0</color>
    <color name="forest_theme_night_onTertiary">#3B2412</color>
    <color name="forest_theme_night_tertiaryContainer">#5A3518</color>
    <color name="forest_theme_night_onTertiaryContainer">#FFDDB4</color>
    <color name="forest_theme_night_error">#FFB4AB</color>
    <color name="forest_theme_night_errorContainer">#93000A</color>
    <color name="forest_theme_night_onError">#690005</color>
    <color name="forest_theme_night_onErrorContainer">#FFDAD6</color>
    <color name="forest_theme_night_background">#0F1E33</color>
    <color name="forest_theme_night_onBackground">#E3E6EC</color>
    <color name="forest_theme_night_surface">#13263F</color>
    <color name="forest_theme_night_onSurface">#E3E6EC</color>
    <color name="forest_theme_night_surfaceContainerLowest">#1E3350</color>
    <color name="forest_theme_night_surfaceContainerLow">#1B304C</color>
    <color name="forest_theme_night_surfaceContainer">#1A2E49</color>
    <color name="forest_theme_night_surfaceContainerHigh">#172B45</color>
    <color name="forest_theme_night_surfaceContainerHighest">#152942</color>
    <color name="forest_theme_night_surfaceVariant">#3A4658</color>
    <color name="forest_theme_night_onSurfaceVariant">#C3C8D2</color>
    <color name="forest_theme_night_outline">#8D93A0</color>
    <color name="forest_theme_night_inverseOnSurface">#13263F</color>
    <color name="forest_theme_night_inverseSurface">#E3E6EC</color>
    <color name="forest_theme_night_inversePrimary">#7A4A24</color>
</resources>
'''
if COLORES_ORIG != COLORES.count('<color name="forest_theme_'):
    errores.append(f"Tema: KeePassDX tiene {COLORES_ORIG} colores forest_theme y Tecolote {COLORES.count('<color name=\"forest_theme_')}")
escribir("app/src/libre/res/values/tecolote_colores.xml", COLORES)
import base64
p = R / "app/src/libre/res/drawable/background_img_repeat.png"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAABmJLR0QA/wD/AP+gvaeTAAABdUlEQVR4nO2a4W6DMAyEL5Site//sNugZH9sKYrGiEdcsHSfhIpSB8WHk4A4gBBCCCFknwlAaohLAO5vGE8XBkNsAvCxI4LGWK57KqMxfpAEv+VcE13lmKRtdRirCxYBsvyqCC2xl+c/pboCmKu7rG1hElcsFaBifUqiCcCjapsBPCOtAa0DTQBuVVveOIfEtuwYp1Mn9VecVouKdi+S1ISn4v9XhCnROgXKu3krhFuK69TXClEB1m2wd//TaV0Dtkp5lsPS51K0CrD1YPOSw9LnUlgqYGmIU5YoFdC6C0Du6PjL4jZUQmYAX53G5451pR52XoiyPBSFKH8c2KrG6mEny1pgmSaEEEIIIYQQQgghZAcXf0KYb3he/oRoHza6+xMiCeDiT4g0BZSu/oRIFeDiT4hSAW7+BMuXoTNx8ydEmQJu/oQoAmxxePxR1gA3f0IUAdz8CVEEcPMnRNkF4OVPCOHkKujuT4gmgEJ/AiGEEEIO8wPXjVaxVzpXuQAAAABJRU5ErkJggg=="))
print("OK  tema y fondo de Tecolote")

# 8. Frases de contraseña en español: opción "Palabras en español / en inglés"
#    en el generador de frases (español de fábrica). Lista "es" de ulif/diceware
#    (GPL-3.0), 8192 palabras sin acentos ni ñ, guardada comprimida aquí abajo.
import zlib
PALABRAS_ES = """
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
"""
lista = zlib.decompress(base64.b64decode("".join(PALABRAS_ES.split()))).decode("utf-8")
if len(lista.split()) != 8192:
    errores.append("Lista de palabras en español dañada")
escribir("app/src/main/assets/tecolote_palabras_es.txt", lista)
escribir("app/src/main/java/com/kunzisoft/keepass/password/TecolotePalabras.kt", r'''package com.kunzisoft.keepass.password

import android.content.Context
import java.security.SecureRandom

/**
 * Tecolote: frases de contraseña con palabras en español.
 * Lista "es" de ulif/diceware (GPL-3.0): 8192 palabras sin acentos ni ñ (13 bits por palabra).
 */
object TecolotePalabras {
    private const val ARCHIVO = "tecolote_palabras_es.txt"
    private const val PREFS = "tecolote"
    private const val PREF_IDIOMA = "frase_idioma" // 0 = español, 1 = inglés
    private val azar = SecureRandom()

    @Volatile
    private var palabras: List<String>? = null

    fun idioma(context: Context): Int =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getInt(PREF_IDIOMA, 0)

    fun guardarIdioma(context: Context, idioma: Int) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().putInt(PREF_IDIOMA, idioma).apply()
    }

    private fun lista(context: Context): List<String> {
        palabras?.let { return it }
        synchronized(this) {
            palabras?.let { return it }
            val leidas = context.assets.open(ARCHIVO).bufferedReader(Charsets.UTF_8).useLines { lineas ->
                lineas.map { it.trim() }.filter { it.isNotEmpty() }.toList()
            }
            palabras = leidas
            return leidas
        }
    }

    fun generar(
        context: Context,
        cantidad: Int,
        separador: String,
        caso: PassphraseGenerator.WordCase
    ): CharArray {
        val lista = lista(context)
        require(cantidad > 0 && lista.isNotEmpty()) { "Cantidad de palabras no válida" }
        val sb = StringBuilder()
        for (i in 0 until cantidad) {
            val palabra = lista[azar.nextInt(lista.size)]
            sb.append(
                when (caso) {
                    PassphraseGenerator.WordCase.LOWER_CASE -> palabra
                    PassphraseGenerator.WordCase.UPPER_CASE -> palabra.uppercase()
                    PassphraseGenerator.WordCase.TITLE_CASE -> palabra.replaceFirstChar { it.uppercaseChar() }
                }
            )
            if (i < cantidad - 1) sb.append(separador)
        }
        val resultado = CharArray(sb.length)
        sb.getChars(0, sb.length, resultado, 0)
        sb.setLength(0)
        return resultado
    }
}
''')
FRASE = JAVA / "activities/fragments/PassphraseGeneratorFragment.kt"
reemplazar(
    FRASE,
    "    private lateinit var wordCaseSpinner: Spinner\n",
    "    private lateinit var wordCaseSpinner: Spinner\n    private var tecoloteIdioma: Spinner? = null\n",
    "frases: campo de idioma",
)
reemplazar(
    FRASE,
    "        wordCaseSpinner = view.findViewById(R.id.word_case)\n",
    "        wordCaseSpinner = view.findViewById(R.id.word_case)\n        tecoloteIdioma = view.findViewById(R.id.tecolote_idioma)\n",
    "frases: buscar selector de idioma",
)
reemplazar(
    FRASE,
    "            wordCaseSpinner.adapter = wordCaseAdapter\n",
    """            wordCaseSpinner.adapter = wordCaseAdapter
            tecoloteIdioma?.adapter = ArrayAdapter(context,
                android.R.layout.simple_spinner_item,
                arrayOf("Palabras en español", "Palabras en inglés")).apply {
                setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
            }
            tecoloteIdioma?.setSelection(
                com.kunzisoft.keepass.password.TecolotePalabras.idioma(context).coerceIn(0, 1))
            tecoloteIdioma?.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
                override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                    com.kunzisoft.keepass.password.TecolotePalabras.guardarIdioma(context, position)
                    generatePassphrase()
                }

                override fun onNothingSelected(parent: AdapterView<*>?) {}
            }
""",
    "frases: selector de idioma",
)
reemplazar(
    FRASE,
    """            val passphrase = PassphraseGenerator().generatePassphrase(
                getWordCount(),
                getWordSeparator(),
                getWordCase())
""",
    """            val passphrase = if ((tecoloteIdioma?.selectedItemPosition ?: 0) == 0)
                com.kunzisoft.keepass.password.TecolotePalabras.generar(
                    requireContext(),
                    getWordCount(),
                    getWordSeparator(),
                    getWordCase())
            else PassphraseGenerator().generatePassphrase(
                getWordCount(),
                getWordSeparator(),
                getWordCase())
""",
    "frases: generar en español",
)
reemplazar(
    "app/src/main/res/layout/fragment_generate_passphrase.xml",
    """                    </com.google.android.material.textfield.TextInputLayout>
                </RelativeLayout>

            </LinearLayout>""",
    """                    </com.google.android.material.textfield.TextInputLayout>
                </RelativeLayout>

                <Spinner
                    android:id="@+id/tecolote_idioma"
                    android:layout_width="wrap_content"
                    android:layout_height="48dp"
                    android:layout_marginTop="8dp"/>

            </LinearLayout>""",
    "frases: selector en la pantalla",
)
print("OK  frases en español")

if errores:
    print("\n*** El código de KeePassDX cambió; esto no se pudo aplicar: ***")
    for e in errores:
        print(" - " + e)
    sys.exit(1)
print("\nTecolote listo para compilar.")
