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

if errores:
    print("\n*** El código de KeePassDX cambió; esto no se pudo aplicar: ***")
    for e in errores:
        print(" - " + e)
    sys.exit(1)
print("\nTecolote listo para compilar.")
