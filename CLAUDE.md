# MH Portadas (repositorio mh-portadas)

App privada de Mario Herrera — MH Finance Costa Rica para crear portadas de propiedades (Instagram, Facebook, WhatsApp, IkiHomes), textos de publicación, fichas en PDF, fichas web y el control de canales.
Publicada en https://mhfinancecr.github.io/mh-portadas/ (GitHub Pages).

## Cómo está armada
- Un solo archivo autocontenido: `index.html`. Sin build ni dependencias (solo fuentes de Google).
- Propiedades guardadas en IndexedDB `mh_portadas` (store `props`, keyPath `id` = 'p'+timestamp), solo en el dispositivo. Respaldo manual en JSON desde «Mis propiedades».
- Versión en `APP_VERSION='Versión X.Y · fecha'`. Subirla en cada cambio publicado.
- Publicación web: escribe en el repositorio `mhfinancecr/mh-fichas` con la llave de GitHub guardada en localStorage `mh_portadas_gh` (objeto `GH`, función `GH.commit` = un commit con varios archivos). Cada ficha vive en una carpeta `slug/` (y `slug-c/` = versión sin contacto para corredores). El catálogo (`mh-fichas/index.html`) se arma solo leyendo esas carpetas.
- Marca: rojo, blanco y dorado; sin verde ni fondos oscuros en fichas.
- Manual de uso: vive dentro de la app (botón «Manual» y tarjeta en Ajustes; constante `MANUAL` en index.html, texto sin capturas) y en `Manual-MH-Portadas.pdf` (con capturas). Si cambia una función, actualizar las dos versiones del manual.

## Orden de la app (desde 1.9)
- Barra de abajo: Inicio · Propiedades · Rótulos · Ajustes (`tabs` y `goTab` en «Pestañas inferiores»; `GROUP` marca Propiedades como activa en las pantallas de una propiedad).
- Inicio (`renderHome`): Nueva propiedad, accesos, Linktree y catálogo (`c-links`), pendientes. Propiedades: buscador y filtros (`propFilter`, `_pf`). Una propiedad = pestaña `hub` (`renderHub`): estado y cuatro opciones (desde 2.25, ver «Una sola pantalla para ingresar»). Rótulos (`renderRotulosTab`, `rtAssignTo`, `rtFree`). El respaldo vive en Ajustes (`c-respaldo`). `fb()` también muestra un aviso flotante.

## Estado del negocio y conexión con MH Gestión (no romper)
- Cada propiedad tiene `rec.neg = {estado: disponible|cerrada|perdida, ciclo, desde, u}`; selector en la lista de «Mis propiedades» (`setNeg`). Reactivar sube el ciclo.
- Cerrada/perdida → `hideWeb`: reemplaza `slug/index.html` por una página «no disponible» (`<meta name="mh-estado" content="no-disponible">`; con foto en blanco y negro si es cerrada, ver «Colocadas y reactivar»), borra las fotos y marca `pub[modo].oculta`. Para volver a mostrarla hay que publicar de nuevo la ficha.
- `cerrada(p)` depende de `negOf(p).estado`.
- Al guardar o cambiar estado → `syncSoon()` → `syncNow()`: publica `sync.dat` en la raíz de mh-fichas, cifrado con AES-GCM (PBKDF2 SHA-256, 200 000 iteraciones) con la frase de localStorage `mh_sync_key`. Combina con lo ya publicado: gana el ítem con `u` más reciente. Formato: `{v:1,app:'mh-sync',s,i,d}`; ítems `{id,c,e,n,l,op,p,m,t,d,u}`.
- MH Gestión (repositorio mh-reportes) lee ese archivo: **no cambiar formato, cifrado ni nombres** sin actualizar las dos apps.

## Fotos de la ficha web (desde 2.3.2)
- Al publicar, cada foto se reduce a 2048 px con calidad 0.84 (1600 y 0.8 hasta la 2.20.1) y se guarda en WebP (si el navegador no sabe hacer WebP, como Safari, en JPG comprimido): `PIC_EXT`, `picB64`, `webPic`. Las originales se quedan solo en el aparato (portadas y PDF).
- También sube una miniatura `thumb-<stamp>.<ext>` de 800 px; la ficha la anuncia con `<meta name="mh-thumb">` y el catálogo y el Linktree (`qr`) la usan primero.
- Desde 2.3.3 las dos versiones comparten fotos: si la otra versión (`otherMode`) ya publicó las mismas fotos (misma `sig` y siguen en GitHub), se usan con `../slug/foto` en vez de subirlas otra vez. `pub[modo]` guarda `photoPaths`/`thumbPath` (rutas completas) y `files` incluye las fotos prestadas. Al borrar (publicar de nuevo o «Retirar») nunca se borra lo que la otra versión activa usa (`otherRefs`); `hideWeb` retira las dos juntas.
- `photoSig` empieza con `w2|`: las fichas publicadas antes se vuelven a subir comprimidas la próxima vez que se publiquen.

## Datos de la ficha para la página web (desde 2.3.8)
- Cada `slug/index.html` lleva en el `<head>` `<script type="application/json" id="mh-data">` (`fichaJSON`): `{v:1, op, tipo (desde 2.9.2), uso, titulo, zona, condominio, precio (número o null), moneda (USD|CRC|null), periodo ('mes'|null), precioTexto, etiqueta, habitaciones, banos, parqueos, construccion, lote, foto, miniatura, fotos, corredores, actualizado}`. No cambiar nombres sin actualizar la página web.
- `uso`: campo «Uso de la propiedad» (`pg-uso`: residencial | comercial | vacío = automático); en automático `usoOf` lo deduce del tipo y el nombre (local, oficina, bodega, consultorio…).

- `tipo`: palabra corta reconocida (`tipoWeb`: Casa, Apartamento, Lote, Local comercial…; vacío si no se reconoce; desde 2.10.2 también «Propiedad con 2 casas» / «Propiedad con 2 apartamentos» para una sola propiedad con varias unidades) para la etiqueta roja «Casa en venta». `tipoPone` lo agrega solo en `propiedades.json` a las fichas publicadas antes.
- «/ mes» en «Detalle de precio»: `syncOp` lo quita en ventas y lo repone al volver a alquiler (desde 2.10.3).
- La clase `.warn` está escondida por defecto (avisos de foto y descarga): si se usa en otro elemento, ponerle `display` (así quedó escondido el aviso de canales de Inicio hasta 2.10.3).
- Metros (`area`, `lot`): siempre leerlos con `mtr()` (entiende «407.69», «1,030.79», «9022 m²»). Nunca quitar los puntos a mano ni usar `parseInt`: así salió 407.69 como 40.769 m² (corregido en 2.9.4).

## Rótulos con QR
- Recuadro «Rótulo con QR» dentro de «Dónde está publicada» (`renderRotulo`, `rtAssign`, `rtRemove`): lee y escribe `rotulos.json` de mh-fichas con la API (`rtRead`/`rtWrite`). Formato: `{"1": "https://www.mhfinancecr.com/slug/", "2": ""}` (las viejas con `mhfinancecr.github.io/mh-fichas/slug/` siguen sirviendo: redirigen y `rtSlugOf` entiende las dos). Un número vacío = rótulo libre. Solo acepta fichas «Con mis datos» publicadas y propiedades disponibles.
- Cada rótulo impreso tiene un QR fijo hacia `https://mhfinancecr.github.io/qr/?r=NÚMERO`; lo que cambia es la asignación en rotulos.json. Desde el 24 dic 2026 el QR abre la ficha de una vez (sin tarjeta intermedia), con cualquier número.

## Respaldo automático en la nube (desde 1.10)
- `MHB` (librería compartida con MH Gestión) + `pbBackup`/`pbRestore`/`pbAuto`. Repositorio PRIVADO `mhfinancecr/mh-respaldos`, llave aparte en localStorage `mh_bk_gh` (no la de mh-fichas).
- Cifrado AES-GCM con clave PBKDF2 (sal fija `mh-respaldos-v1`) desde `mh_sync_key`. Índice diario `portadas/<aparato>/AAAA-MM-DD.dat` (+ `.refs` con los nombres de fotos) y cada foto en `portadas/fotos/<hmac>.dat` (cifrado determinístico: se sube una vez).
- Cada respaldo es un commit sin padres con `force` (no crece el historial). Retención: 7 días + primero de cada mes (6 meses) por aparato; fotos no referenciadas se borran.
- El respaldo manual en JSON también guarda `neg` (estado del negocio).

## Datos cifrados, Face ID y bloqueo automático (desde 2.1, no romper)
- Bóveda (misma librería `MHV` que MH Gestión, en un `<script>` propio antes del principal): una llave maestra al azar cifra cada propiedad de `props` y el `draft` de `misc` → `{id,__e:1,iv,ct,b:[Blob…]}`. Las fotos y PDF (Blob) quedan aparte, sin cifrar; el resto del registro va cifrado (JSON).
- La llave maestra va envuelta en `misc['__vault']` = `{id:'__vault',v:1,pw:{s,it,iv,ct},fid:{cred,ps,iv,ct,label}|null}`: con la contraseña (PBKDF2 300 000) y, opcional, con Face ID / huella (PRF).
- Todo pasa por el módulo `DB` (`put/get/all/del` esperan `DB.vault.ready`; cifran y descifran solos). `DB.vault.create(pw)` se llama al entrar con la contraseña si no hay bóveda (primero guarda la llave, después cifra). `all()` vuelve a cifrar lo que encuentre sin cifrar.
- Candado: `tryUnlock` usa la bóveda si existe; botón `#fidBtn` (Face ID) y `fidAuto` al abrir (se cancela al tocar el botón o escribir la contraseña).
- Bloqueo automático (`mh_portadas_lock_min`, 5 min): solo **tapa** la pantalla (`lockNow`), no recarga, para no perder una portada sin guardar. «Cerrar sesión» sí recarga (`DB.vault.relock`).
- Tarjeta «Seguridad de este aparato» (`c-seg`, `segRender`) en Ajustes. Claves propias en localStorage: `mh_portadas_lock_min`, `mh_portadas_fid_skip`, `mh_pv_on`. MH Gestión usa otras (`mh_lock_min`…): misma dirección, no mezclarlas.

## Sin internet (desde 2.2)
- `sw.js` (service worker, se registra al final de index.html). La página: primero internet con `cache:'no-cache'` (siempre la versión nueva); si no hay señal o tarda más de 4 s, la copia guardada. Otros archivos de la app: copia guardada y se actualiza por detrás. Letras de Google Fonts: se guardan la primera vez.
- Cachés con prefijo propio `mh-portadas-` (misma dirección que la otra app: no borrar cachés ajenos). Nada de GitHub (API, fichas, respaldos, sync) pasa por la caché.
- Si se agrega un archivo nuevo a la app, no hace falta tocar sw.js; si se cambia la lógica de sw.js, subir `C` (mh-portadas-v1 → v2).

## Llaves, alertas y aparatos al día (desde 2.3)
- Las llaves de GitHub (fichas y respaldos) viven en la bóveda: `misc['tok']` {gh,bk} cifrado, a través de `PTOK` (se llena al abrir; `GH.cfg/save` y `MHB.cfg/save` la usan). En localStorage `mh_portadas_gh` solo queda usuario y repositorio. `DB.miscGet/miscPut` leen y escriben cifrado; al crear la bóveda se cifra todo `misc`.
- Vencimiento anotado: `mh_tok_vence` {fichas, respaldos} (campos `gh-vence` y `pb-vence`). Un 401 marca `mh_tok_bad`. Avisos en Inicio (`#mh-alerts`, `ptAlerts`).
- `pbBackup` comprueba el índice subido y sube `portadas/<aparato>/ultimo.dat` {dev,at,edit,h,path} (`ptSig`: firma sin fotos; edit = mayor `updated`/`neg.u`). La limpieza nunca borra los `ultimo.dat`. `pbAuto` respalda una vez al día o cuando cambia la firma (mínimo 10 min).
- `ptCheck`: si otro aparato tiene cambios más nuevos, ofrece traerlos (`pbRestore`: actualiza y agrega, no borra). «Ahora no» → `mh_cc_skip_p`.
- `MHB.commit` vuelve a armar el commit si la referencia cambió mientras tanto.

## Dominio propio (desde 2.3.1)
- mh-fichas tiene CNAME `www.mhfinancecr.com` (DNS en PlayUnix: CNAME www → mhfinancecr.github.io; dominio verificado en GitHub). `GH.siteBase()`, `myLinks` y `loadRotulos` usan `https://www.mhfinancecr.com/`. Las apps privadas y el Linktree (`qr`) siguen en mhfinancecr.github.io; los QR impresos no cambian.

## Cómo trabajar
- Partir siempre del `index.html` que está en GitHub (main). No usar copias guardadas en otros chats.
- Probar en navegador antes de publicar.
- Publicar directo en `main` con un mensaje de commit claro en español.
- El usuario escribe en español de Costa Rica (voseo) y no es programador: explicar en palabras simples.

## Diseño (desde 2.0)
- Estilo iOS 26 igual que MH Gestión, con la paleta de Portadas (`--brand`, `--brand-soft`, `--paper`, `--muted`…). Es una capa de CSS al final: `<style id="ios26">`. Solo apariencia; lo que la app genera (portadas, fichas web, catálogo, PDF) tiene sus propios estilos y no depende de esa capa.
- Modo oscuro: `html[data-theme="dark"]` redefine las variables. Preferencia en localStorage `mh_portadas_theme` (light | auto | dark; Auto = oscuro de 6 p. m. a 6 a. m.), tarjeta «Apariencia» (`c-tema`) en Ajustes. Un script en el `<head>` la aplica antes de pintar. La pantalla de contraseña y el lienzo de la portada no cambian.
- Encabezado rojo plano que se desplaza con la página; franja de la hora del mismo color (`mhHdr()`). Hojas (Manual, tabla de canales, visor de la ficha) suben desde abajo con fondo oscurecido `#mh-dim` (tocarlo cierra la hoja).
- Colores (desde 2.0.3): bloque al final de `<style id="ios26">` que devuelve los acentos de la marca: fondo cálido, dorado en íconos de títulos y botones de respaldo/«Todos los formatos», vino oscuro (vista previa, texto del post, «Publicar ficha web», inglés), amarillo para pendientes y verde para listo. Mario no quiere la app solo en blanco y rojo.
- Barra inferior (desde 2.0.4): «Liquid Glass» transparente como la de WhatsApp en iOS 26 (bloque al final de `ios26`).
- Manual: la constante `MANUAL` tiene las 12 secciones del PDF (el orden de la 1.9 y el respaldo en la nube de la 1.10 ya van dentro; no agregar secciones con unshift/push).

## Página web nueva y fichas (desde 2.4)
- `<script>` propio antes del principal con `MHWEB` (= `mhweb.js` + íconos `MHP`): `fichaPage`, `noDispPage`, `header`, `footer`, `RT` (tarjetas y carga de datos), `indexItem`. Es el **mismo código** que arma el inicio (`/`) y el catálogo (`/propiedades/`) de mh-fichas: si cambia el diseño, cambiar los dos lados (el armador vive fuera del repo; la página se reconstruye copiando el mismo HTML).
- `pageHTML(o)` solo traduce los datos de la app a `MHWEB.fichaPage`. `fichaData(o)` da el objeto de `#mh-data` y `fichaJSON` lo envuelve.
- Al publicar «Con mis datos», el mismo commit actualiza `propiedades.json` (índice que leen inicio, catálogo y «Otras propiedades») y `sitemap.xml` (`idxFiles(slug,item)`). Al retirar (web-rm) o cerrar/perder (`hideWeb`), se quita del índice. La versión `-c` no entra.
- `noDispHTML(name, neutral)`: página «no disponible» con encabezado y pie del sitio; la de corredores sin datos de Mario.
- Ojo: el texto `name="mh-estado"` no puede aparecer literal dentro de las fichas activas (el catálogo y el Linktree lo usan para saber que una ficha está retirada).
- Catálogo en «Mis enlaces»: https://www.mhfinancecr.com/propiedades/ . El Linktree (repo qr) también apunta ahí. El Linktree se comparte con https://www.mhfinancecr.com/enlaces/ (desde 2.18.1), que lleva a mhfinancecr.github.io/qr/.
- Imagen para compartir de cada ficha (desde 2.4.2): `makeOG` usa `MHWEB.ogCanvas(img, fichaData, logo)` = mismo diseño que las tarjetas de la página (etiqueta roja, precio, título, pin rojo claro, datos con íconos). Corredores: sin logo. Necesita Plus Jakarta Sans 800 (cargada en el `<link>` y con `document.fonts.load` al abrir).

## Google Analytics (desde 2.4.3)
- Desde 2.4.9 mide directo con Google Analytics 4, ID de medición `G-7HG6DTGF34` (gtag.js + `gtag("config")`), sin Tag Manager: el `GTM-M2FTJSJR` de antes no existía en la cuenta de Mario y no medía nada. Propiedad «MH Finance Costa Rica», flujo «Página Web». `GA_ID`/`GA_TAG` en `MHWEB`; `fichaPage` la pone solo en la versión «Con mis datos» (nunca en `-c`).
- Eventos propios: `clic_whatsapp` (texto, pagina), `clic_correo`, `clic_llamada`. El mismo bloque va al inicio de `<head>` en `mh-fichas/index.html` y `propiedades/index.html`: si cambia, cambiar los tres.
- Las fichas viejas la reciben cuando se vuelven a publicar.
- `/no-contar/` (desde 25 dic 2026): al abrirla, ese navegador queda marcado (localStorage `mh_no_contar`) y Analytics no cuenta sus visitas; es para los aparatos de Mario. El trozo que lo revisa va justo antes de `gtag("js"…)` en todas las páginas con Analytics: conservarlo.

## Solicitar visita (desde 2.4.4, solo alquileres)
**Desde 2.13 cambió todo (también ventas): ver «Solicitud de visita con portada». Lo de abajo queda como historia.**
- En fichas «Con mis datos» de alquiler: botón rojo «Solicitar visita» (abre formulario `#svm`/`#svf`: nombre, adultos, niños, mascotas, ingresos, a qué se dedica, día y horario) y botón blanco «Consultar por WhatsApp» (`waInfo`, mensaje libre). Venta y corredores siguen igual.
- Si la ficha se abre con `#visita` (Linktree de rótulos de alquiler), el formulario se abre solo (desde 2.4.5).
- `SV_JS` arma el mensaje y abre wa.me; la página no guarda nada. Eventos GA: `abrir_solicitud_visita`, `solicitud_visita`.
- Formato del mensaje (lo leerá MH Gestión, botón «Pegar solicitud de la web», pendiente): líneas «• Propiedad: «título» en zona», «• url», «• Nombre:», «• Personas:», «• Mascotas:», «• Ingresos:», «• Se dedica a:», «• Preferencia: día, horario», cierre «(Solicitud desde www.mhfinancecr.com)». No cambiarlo sin actualizar Gestión.

## Un solo botón: «Guardar y actualizar todo» (desde 2.23; pedido de Mario)
- `.lt-go` está arriba (fijo al bajar) en Portada, Publicación y Ficha, y en la propiedad. No agregar otros botones de guardar, publicar o generar. `ltRun`: texto → guardar → ficha «Con mis datos» (catálogo, sitemap; el video se rehace solo) → ficha para corredores → MH Gestión → los dos PDF (`pdfHaz`, de último por la memoria del iPhone; si falla, solo avisa).
- `ltPrecio`: si cambió el precio, lo cambia también en el texto propio. Si falta algo o no se quiere publicar: «Guardar sin publicar todavía». Cerrada o perdida: solo guarda. El cambio de estado sigue actualizando todo por su cuenta (`setNeg`).
- `#web-pub` y `#props-save` siguen en el código pero escondidos. Lo de abajo describe la base de ese recorrido.

## Guardar y publicar todo (desde 2.5)
- Un solo botón (`.lt-go` en la propiedad, Publicación y Ficha): `ltStart` (revisa lo que falta) → `ltRun`: texto (`MHPost.generate` solo si está vacío) → `saveProp` → `pubWeb` con «Con mis datos» → `syncNow` → `ltTextos`. Avance en `#lt-ov`; si un paso falla se detiene y ofrece «Probar de nuevo».
- `pubWeb(guardado)` es el mismo código del botón «Publicar ficha web», ahora como función: devuelve `{ok,url}` o `{ok:false,msg}`. Con `guardado` (resultado de `saveProp`) no guarda dos veces (en Safari, volver a guardar deja ilegibles las fotos leídas antes).
- Los textos por red salen del «Texto de la publicación» en el momento; no se guardan aparte.

## Cierre en ambas vías (desde 2.6, no romper)
- `ordLee`: lee los encargos cifrados de MH Gestión en mh-respaldos (`ordenes/<aparato>.dat`, `{v:1,at,o:{id:{c,e,at}}}`) al abrir, al volver a la app y cada 5 min; los aplica con `setNeg(id,e,true)` solo si sigue disponible y es el mismo ciclo. `sync.dat` confirma. No cambiar el formato sin actualizar MH Gestión.
- `retiraPend`: vuelve a retirar las fichas de propiedades cerradas o perdidas que quedaron visibles; aviso fijo en Inicio y en la propiedad. `fichaFalta`: detecta fichas borradas en GitHub.
- `pregRetiro` («Retirar de internet») y `borraProp` (borrar de la lista) preguntan qué pasó, para que el cambio llegue a la página y a MH Gestión. `borraProp` no borra si algo falla.
- «Pegar de MH Gestión» (`gesLee`/`gesPega`): texto `MHPROP{v:1,op,n,tipo,l,p,m}`.

## Colocadas y reactivar (desde 2.7)
- Cerrada (no perdida) y con ficha «Con mis datos»: `coloArma` hace UNA foto en blanco y negro (píxeles, no filtro) `slug/colocada-<stamp>.<ext>`; `noDispPage` la muestra con «Alquilada/Vendida», tipo, zona y características, sin precio ni nombre visible, botón «Busco algo parecido» (WhatsApp con el mensaje listo), enlace al formulario de propietarios (`/#propietario`) y otras 3 disponibles. La versión `-c` queda con el aviso sencillo. Perdida: nunca lleva foto.
- `colocadas.json` en la raíz de mh-fichas: `{v:1,actualizado,items:[{slug,op,uso,tipo,zona,habitaciones,banos,parqueos,construccion,img,fecha}]}`. Lo leen la sección `#colocadas` del inicio (6 últimas) y la página `/colocadas/` (todas). `idxFiles(slug,item,colo)` lo mantiene en el mismo cambio (publicar o retirar la ficha la saca de ahí). No cambiar nombres en un solo lado.
- Sin vencimiento desde 2.8 (antes eran 60 días). `COLO_NAV` (dentro de `MENU_JS`; copiado igual en el inicio, el catálogo y `/colocadas/`) pone «Vendidas y alquiladas» (`/colocadas/`) en el menú cuando hay 4 o más. `coloSet(id,poner)` = botón «Quitar la foto de la página» / «Mostrarla…» en la propiedad. En el registro: `pub.contacto.colo={foto,fecha}`.
- `reactAbre`: hoja «Reactivar» con precio y condiciones; llama `setNeg(id,'disponible',true)` y `ltRun`. Los selectores de estado usan la misma hoja al elegir «Disponible». El texto propio se conserva y solo se le cambia el precio, salvo que se marque escribirlo de nuevo.

## Cierres anteriores, conteo y metros (desde 2.9)
- `coloPide`: lee de mh-respaldos `colocar/<clave>.dat` (cifrado con `MHB.enc`; lo escribe MH Gestión): `{v:1,k,op,tipo,zona,fecha,foto}` o `{v:1,k,quitar:true}`. Publica `colocada-<clave>/` + `colocadas.json` y borra el encargo. No cambiar el formato sin actualizar MH Gestión (`coEnvia`).
- Etiqueta de las colocadas: `coW` («Casa vendida», «Apartamento alquilado»), copiada en `MHWEB`, el inicio y `/colocadas/`; el título de la tarjeta es la zona. El total de cierres va sin año («+200 negocios cerrados»): decisión de Mario.
- `coloCuenta`: mantiene `sumados` en `colocadas.json` (una clave por propiedad y ciclo cerrado). `base:{n,at}` se escribe en Ajustes → «Negocios cerrados en la página». `coloEsc` conserva los campos que no conoce.
- Las tarjetas (`RT.card`) y la imagen para compartir (`ogCanvas`) muestran habitaciones, baños, parqueos, construcción y lote en un solo renglón, solo con ícono y número (desde 2.9.1; lote desde 10.000 m² en hectáreas; «Lote» escrito solo si es el único dato). `RT` está copiado en el inicio, el catálogo y `/colocadas/`.

## ¿De quién es la propiedad? (desde 2.10)
- Campos `pg-coloc` (vacío | propia | comp | colega) y `pg-corredor`. **Dato privado**: no ponerlo nunca en fichas, portadas, PDF, textos, `propiedades.json` ni `sync.dat`.
- Va cifrado a mh-respaldos: `corredores/portadas-<aparato>.dat` = `MHB.enc({v:1,o:{id:{co,cr,u}}})` (`crrSube`; `u` = `rec.coU`, solo si Mario lo cambió aquí). MH Gestión lo aplica al pipeline. `crrLee` lee `corredores/gestion-<aparato>.dat` = `{v:1,n:[nombres],p:{id:{co,cr}}}`: sugerencias y relleno de lo que esté sin indicar. No cambiar el formato en un solo lado.

## Portadas con el estilo de la página (desde 2.11)
- `MHTrends`: diseños `pagina` (`dPagina`, el principal) y `panel` (`dPanel`), con ayudas comunes en `pagBase`. Usan los íconos `MHWEB.I`, la letra Plus Jakarta Sans y los colores de las tarjetas de la página: etiqueta #B3132E con `tipoWeb` («Casa en venta»), etiqueta extra blanca con letra roja, botón rojo con el WhatsApp y www.mhfinancecr.com. Si cambia la tarjeta de la página, cambiarlos también.
- Los diseños anteriores siguen como opción. `dv:2` en lo guardado: las propiedades guardadas antes se abren con «Página»; lo que Mario elija después se respeta.
- Sombra de «Página» (2.25.1, pedido de Mario: el azul le quitaba protagonismo a la foto): `dPagina` mide primero dónde empiezan los textos (`cuerpo()` con `globalAlpha=0`) y oscurece solo desde ahí: suave detrás del precio y el nombre, más firme en los datos y el WhatsApp; arriba, una sombra corta para la etiqueta y el logo. Las letras llevan una sombra suave para leerse sobre fotos claras. No volver a subir el degradado.
- Ajuste 2.25.2 (aprobado por Mario comparando con las portadas viejas): la capa sigue siendo el azul de la página `rgba(14,15,35)` (se probó en negro y **se decidió azul**, para que vaya con la página y los videos), con la curva de «Tipográfica» (0 → .42 → .74 → .90) desde un poco antes del precio. «/ mes», «Negociable» y el precio tachado van en blanco; el detalle de precio lleva sombra pegada a la letra. No cambiar el tamaño de las letras: Mario lo quiere así.
- Logo de «Página» y «Panel» 20 % más grande desde 2.25.3 (`u.logo`, 134 de alto; antes 112), aprobado por Mario. Los videos tienen su propio logo en `vdCuadro`: también 20 % más grande desde 2.25.4 (154 de alto; antes 128), en el de la página y el de redes, aprobado por Mario; el logo del cierre no cambió.
- Nada en amarillo o naranja para alquileres: venta y alquiler van en rojo #B3132E en todos los diseños.
- `nomArregla`: corrige «Condomino» → «Condominio» en lo guardado; el slug publicado no cambia.

## «Busco algo parecido» (desde 2.12)
- En la página de cada propiedad cerrada: botón `#bpb` abre el formulario `#bpm`/`#bpf` (`bpForm`, código `BP`, dentro de `noDispPage`). Alquiler: lo que busca + perfil (nombre, ingresos y ocupación obligatorios). Venta: solo lo que busca, nada obligatorio y sin datos de la persona (decisión de Mario). La página no guarda nada.
- Eventos GA: `abrir_busco_parecido`, `busco_parecido` {operacion, tipo}. Las páginas de cerradas llevan GA desde 2.12.
- «Ficha» dentro de WhatsApp = vista previa del enlace: `og:image` 1200×630 (`coloCanvas`/`coloOG`, `slug/og-<stamp>.jpg`, menos de 300 KB), `og:title` y `og:description`. `items[].og` en `colocadas.json`. El enlace de la propiedad va de primero en el mensaje para que WhatsApp use ese.
- MH Gestión todavía **no** lee este mensaje. Formato fijo (en venta no va «MI PERFIL»; solo símbolos BMP):
```
*MH FINANCE COSTA RICA*
_Busco algo parecido_
━━━━━━━━━━━━━━━

Hola Mario, vi esta propiedad en su página y busco algo parecido para *alquilar*:

https://www.mhfinancecr.com/colocada-myw4krr8/?alquiler

*LA PROPIEDAD QUE VI*
• Casa alquilada
• Residencial Málaga, Sabanilla de Montes de Oca

*LO QUE BUSCO*
• *Tipo:* Casa
• *Zona:* Residencial Málaga, Sabanilla de Montes de Oca
• *Presupuesto máximo:* ₡850.000 al mes
• *Habitaciones:* Sin preferencia
• *Baños:* Sin preferencia
• *Parqueos:* Sin preferencia
• *Para cuándo:* Lo antes posible
• *Detalles:* Patio y línea blanca

*MI PERFIL*
• *Nombre:* Ana Prueba
• *Personas:* 2 adultos, 1 niño
• *Mascotas:* Sí, perro
• *Ingresos:* Asalariado
• *Se dedica a:* Ingeniera

━━━━━━━━━━━━━━━
_Enviado desde www.mhfinancecr.com_
```
- Viñetas: **solo «•»** en todos los mensajes de WhatsApp (busco, visita y propietario). ♦️ y los emojis llegan dañados (�) en WhatsApp de Mac: comprobado por Mario el 23 dic 2026.
- En venta, nombre opcional («*MIS DATOS*»). El enlace termina en `?alquiler` o `?compra`. `coloCanvas` = portada «Busco algo parecido a esta propiedad» con la foto en un marco al lado.
- En compra (2.12.3), bloque opcional «*FORMA DE COMPRA*» después de «LO QUE BUSCO»: «• *Compra:* De contado | Con crédito ya precalificado | Con crédito, necesito precalificar» y «• *Prima:* Sí, completa | Sí, una parte | Todavía no» (no se pregunta si es de contado).
- Mascotas (2.12.4, solo «Busco algo parecido» de alquiler): casillas Perro / Gato / Otra que se pueden marcar juntas; detalle solo de lo marcado. Mensaje: «• *Mascotas:* 2 perros (raza: labrador; tamaño: grande), 1 gato, 1 conejo» o «No».
- «¿Dónde la prefiere?» (2.12.5, compra y alquiler): línea «• *La prefiere:* Sin preferencia | En condominio | En residencial privado | Independiente, fuera de condominio» después de «Tipo». Se esconde y no va en local, oficina y bodega. «Casa en condominio» salió de los tipos de este formulario. «En condominio» viene elegido si la propiedad vista lo era.
- `MHWEB.buscoJS()` (2.12.6) genera `busco.js` de mh-fichas: los mismos formularios (`bpForm`/`BP` con `gen:1`) sin propiedad de referencia. Si se cambia `bpForm` o `BP`, volver a generar ese archivo y las páginas `colocada-*`. Mensaje: «_Búsqueda de propiedad_», sin «LA PROPIEDAD QUE VI», y cierre «_Enviado desde_ https://www.mhfinancecr.com/busco-{comprar|alquilar}/».
- Mascotas en «Solicitar visita» (2.12.7): mismas casillas (`MASC_H` compartido con `bpForm`; `masc(f)` dentro de `SV_JS`). La línea «• Mascotas:» conserva su nombre, así que MH Gestión la lee igual.

## Solicitud de visita con portada (desde 2.13)
- `MHWEB.visForm/visCta/visBar/visJS` (código `SV`, `masc`): formulario `#svm`/`#svf` en todas las fichas «Con mis datos». Alquiler = perfil (nombre, personas, mascotas, ingresos, ocupación); venta = nombre + forma de compra y prima opcionales; las dos con día y horario. Nunca en `-c`. `#visita` lo abre solo.
- Portada del mensaje: carpeta `slug/visita/` = `index.html` (`visPage`, solo vista previa; al abrirla lleva a la ficha) + `portada.jpg` (`visCanvas` = `coloCanvas` con textos `T`). Se publica con la ficha y se borra al cerrar, perder o retirar.
- Formato FIJO (lo lee MH Gestión, `webParse`): «_Solicitud de visita_», «Hola Mario, quiero visitar esta propiedad para *alquilar|comprar*:», enlace `slug/visita/`, «*LA PROPIEDAD*» («• *Propiedad:* «título» en zona», tipo, «• *Precio:*»), «*MI PERFIL*» o «*MIS DATOS*» + «*FORMA DE COMPRA*», «*CUÁNDO PUEDO*» («• *Preferencia:* día, horario»).

## Fichas por confirmar, video y arte de cierre (desde 2.13)
- `FV_DIAS` = 30 (60 hasta la 2.31): cuenta desde lo más reciente entre `rec.conf` («Sigue igual») y `pub.contacto.date`. Aviso en Inicio, filtro «Por confirmar» (`_pf='viejas'`) y recuadro `#fv-hub`.
- Video 1080×1920 (`vdAbre`, `vdCuadro`, MediaRecorder; hasta 8 fotos, sin música) y artes de «Vendida»/«Alquilada» (`arAbre`, `arDibuja`: 1080×1080, 1080×1350, 1080×1920; blanco y negro, sin precio ni nombre). Todo se hace en el aparato; no se sube nada. Botones en `#md-hub`.
- Datos para Google: `ldFicha`, `ldNegocio`, `ldTag` (JSON-LD, solo «Con mis datos»).
- Opiniones de clientes: tarjeta `c-opi` en Ajustes; escribe `opiniones.json` de mh-fichas. Solo reales y con permiso (casilla obligatoria). Desde 2.26, «Pedir opinión» manda el enlace https://www.mhfinancecr.com/opinion/ y «Pegar opinión recibida» (`opLee`/`opPone`) llena los campos con el mensaje; formato en el CLAUDE.md de mh-fichas. Nunca se publica sola: Mario la revisa. Si el cliente dijo que no, no se carga.

## Video vertical (desde 2.14; decisiones de Mario)
- Sin intro: arranca directo con la propiedad a pantalla completa. Información abajo sobre degradado azul (`VH` = 1356), etiqueta y logo arriba, sin barras de avance, movimiento lento y fundidos largos (`VD`).
- Cierre con fondo de azul sólido #1D1F3F arriba a rojo sólido #B3132E abajo (decisión de Mario); el rojo empieza debajo del teléfono y no se mueve (Mario probó el fondo entrando en rojo y no le gustó): la última foto se acerca y se disuelve; el logo llega grande con un brillo blanco que lo cruza, nunca de colores y sin líneas de destello a los lados (dinámica del video de MH Gestión) y se aleja en un solo movimiento continuo, sin pausa ni corte, hasta su lugar final (`h`, `Y` en `vdCuadro`); luego «Agende su visita» y **un solo pulso** del teléfono (unos 2 s) (`vdLatido`). Letra de la página (Plus Jakarta Sans).
- `vdAbre` → «Con las fotos» (`vdFotos`) o «Con mi recorrido» (`vtAbre`/`vtGraba`: video del usuario, recorte de 4 a 90 s, sonido opcional por WebAudio, horizontal recortado o completo). Los dos usan `vdCuadro` y `vdGraba`. El video no se guarda ni se sube. El `<video>` tiene que seguir dentro de la página mientras se graba: si se saca, el navegador lo pausa.

## Sonido del video (desde 2.15; decisiones de Mario)
- `vdSonido(p,tf,voz)`: la música suena solo mientras se ven las imágenes y **termina de verdad**: a tiempo con el compás cae su acorde final (`final-N.mp3`, en `tf+VM_FIN`) y esa misma nota (re) queda sonando todo el cierre. Mario rechazó el corte a silencio, el filtro tipo «debajo del agua» y las notas altas. La canción arranca **siempre desde su inicio** (Mario notó raro que entrara a medio compás) y para que termine en un compás completo se ajusta un poco lo que dura cada foto (`vmFotos`) o el final del recorrido, menos de 1,3 s (`vmTour`). `VM_R` = velocidad. Con canción propia o sin música se usa `fondo.mp3`. Efectos: `timbre.mp3` (un solo toque de campanita, agudo, en re con el logo; rechazó «brillo» y varias campanitas), `mensaje.mp3` (aviso original cuando crece el teléfono; **no** usar el tono de WhatsApp, es de ellos) y `clic.wav` (cursor en www.mhfinancecr.com, `VD_CLIC`). Todo se dispara desde `vdGraba` con `so.paso(t)`; el AudioContext se crea dentro del toque (iPhone).
- `pista-1.mp3` (Suave, 117), `pista-2.mp3` (Con energía, 126) y `pista-3.mp3` (Cálida, 96), en registro medio-bajo (Mario no quiere notas muy altas): originales, hechas por código para esta app, sin dueño externo. No reemplazarlas por canciones con derechos: el repositorio es público.
- Elección en localStorage `mh_portadas_musica` (`a` = varía sola según la propiedad | 1 | 2 | 3 | `m` | 0). La canción propia vive en IndexedDB `mh_portadas_musica` (solo en el aparato, no va en el respaldo).
- Con recorrido y sonido original, la música baja a 0,3.
- Los sonidos quedan guardados en el aparato por `sw.js` (primero la copia guardada): si se cambia uno, **ponerle nombre nuevo** al archivo.

## Video automático en la ficha (desde 2.16; pedido de Mario)
- Cada ficha activa «Con mis datos» lleva su video de primero. **Lo hace solo** un flujo de GitHub en mh-fichas (`.github/workflows/videos.yml`) con `video/video.py` de este repositorio: corre al cambiar `propiedades.json`, usa el mismo código de la app (`vdCuadro`, `MHWEB`, sonidos) y sube `slug/video/{video.mp4,portada.jpg}` + `videos.json`. No usa llaves de Mario ni datos privados.
- Si se cambia el diseño del video o sus sonidos en la app: revisar que `video.py` siga encontrando los cortes de código (`corte(...)`) y la mezcla (`SONIDO` = `vdSonido`), y **subir `DISENO`** para que se rehagan todos.
- `videos.json` = `{v:1,items:{slug:{k,t,d,p}}}`: `k` huella de los datos y fotos, `t` sello, `d` segundos, `p` = precio|operación. `pubWeb` lo lee (`vwLista`): si el precio es el mismo, la ficha se vuelve a publicar con el video puesto (`MHWEB.ponVideo`); si cambió, sale sin video y el nuevo entra solo. Nunca en `-c`.
- `ponVideo` pone el bloque entre marcas `<!--mhv-->…<!--/mhv-->` antes de la galería. En la página: arranca sin sonido, «Activar sonido» lo empieza de nuevo con audio, se pausa al salir de la vista, botón de pantalla completa (en iPhone, el reproductor del teléfono). Eventos GA: `video_con_sonido`, `video_completo`, `video_pantalla_completa`. Si cambia este bloque, `video.py` lo actualiza en las fichas sin rehacer los videos.
- **La imagen para compartir va sin botón ▶** (Mario lo vio en WhatsApp y no le gustó): solo la foto de portada de siempre.
- En la app: Video de la propiedad → «Ver o descargar el video» (`vwAbre`): descargar, compartir el archivo o el enlace.
- **Recorrido propio en la ficha (2.17):** «Subir mi recorrido a la ficha» → `vtAbre(p,f,slug)` → `vtGraba` graba en el aparato solo el recorrido (sin textos ni música, sin metadatos, máx. 30 MB) → `vrSube` deja `slug/video/recorrido.{mp4|webm}` + `recorrido.json` `{v:1,t,ext,voz,d,m}`. `video.py` (`recorrido()`) arma el video con eso en vez de las fotos y anota `r=t` en `videos.json`; si cambia el precio, lo rehace con el mismo recorrido. `vrQuita` borra esos archivos y vuelven las fotos. Lo pedido y no hecho se recuerda en localStorage `mh_portadas_vr`.
- **Dos videos por propiedad (2.18, decisión de Mario):** `video.mp4` = el de la página, aprobado y **no se cambia**; `redes.mp4` = para historias y estados: igual al de la página, solo con la etiqueta y el logo 110 px más abajo (80 hasta la 2.20) (`D.red` en `vdCuadro`). Mario probó subir también los textos de abajo y no le gustó: tapaban la foto. En reels la descripción puede tapar las características. Desde el 24 dic 2026 sale con más calidad que el de la página (`CAL_REDES`), porque las apps lo vuelven a comprimir. Los hace solos `video.py` (primero todos los de la página, después los de redes); `DISENO` y `DISENO_REDES` son aparte. En `videos.json`: `rk` huella y `rt` sello del de redes. En la app: «Descargar para historias y estados» (`vwAbre(p,slug,true)`) y «Descargar el de la página». Los que se crean en el aparato usan siempre `D.red`. Recorrido: máximo 80 s para que, con el cierre, quepa en un estado de WhatsApp (90 s).

- **El de historias, fuera de la página (2.26):** `video.py` lo sube a la rama `redes` de mh-fichas con la API (`rama_sube`: solo el video nuevo, commit sin padres) y `videos.json` lo anota en `rb`; `rama_limpia` quita lo que ya no se usa (el anterior aguanta una hora). `vwAbre` lo baja de raw.githubusercontent.com y lo muestra como `blob:`. Así la página solo guarda fotos y el video de la ficha: alcanza para unas 50 a 55 propiedades activas (cerca de 17 MB cada una).

## El video cierra con una amenidad (desde 2.40; pedido de Mario, 31 dic 2026)
- `fotos(slug)` en `video.py`: las 8 primeras de la ficha; si `video/amenidad.py` reconoce una de piscina o jacuzzi (si no hay, de gimnasio) entre **todas**, va de última y quedan las otras 7 en su orden. La portada (la primera) no se mueve. Sin ninguna, todo como antes. Aplica al de la página y al de redes; no al recorrido propio ni a los hechos en el aparato (`vdFotos`).
- `amenidades.onnx` = EfficientNet-Lite0 y Lite2 (Apache 2.0) + ajuste con las fotos publicadas (31 dic 2026, 325 fotos). Límites `PISCINA` .5 y `GIMNASIO` .035 (de gimnasio solo hubo una foto de prueba). No distingue juegos, canchas, salones ni coworking: no prometerlo. Si falla, el video sale con las 8 primeras.
- Lo escogido queda en `videos.json` como `am:[huella de la lista de fotos, foto o '']`, para que no cambie solo. No hay que subir `DISENO`: cambia la lista de fotos y con eso la huella `k`, así que solo se rehacen los que cambian.

## Lluvia de muebles: ELIMINADA (2.20, 24 dic 2026)
- Se probó poner muebles virtuales en las propiedades vacías (2.19) y **Mario la descartó: no quiere muebles virtuales**. No volver a proponerla ni agregarla. Los videos quedan como antes: solo con las fotos reales o con el recorrido propio.

## Fotos nítidas (desde 2.20.1; pedido de Mario, 24 dic 2026)
- Muchas fotos llegan pequeñas (720 a 1200 px de alto, por WhatsApp) y se veían pixeladas en la ficha y en el video. `video/nitidez.py` + `nitidez.onnx` (Real-ESRGAN «general x4 v3», BSD-3, sin servicios pagados) las lleva a 2048 px de lado largo, **sin recortar** y con los mismos colores (se mezcla con la original para no inventar detalles).
- `mejora_fotos` en `video.py` corre antes del video, con el mismo flujo `videos.yml`: cambia cada foto publicada (ficha y `-c`) **con el mismo nombre**, una sola vez; `nitidas.json` de mh-fichas guarda la huella de las ya hechas. Máximo ~950 KB por foto. Desde la 2.20.2 la app sube las fotos nuevas a 2048 px: las que ya vienen grandes quedan tal cual (detalle real) y solo se mejoran las que llegan más pequeñas.
- Video de la página: `-crf 22`, hasta 4500k. El de redes sigue por debajo de 16 MB.

## Etiquetas «Recién publicada» y «Rebajado» (desde 2.21)
- `idxAvisos` (dentro de `idxFiles`) escribe en cada ítem de `propiedades.json`: `desde` = AAAA-MM-DD de la primera publicación (no en reactivadas ni en las publicadas antes de la 2.21) y `baja` = día en que se publicó con un precio menor (misma operación y moneda; se quita si el precio sube).
- `aviso(p)` en `RT` decide qué mostrar: «Rebajado» 30 días, «Recién publicada» 7 (decisión de Mario). Si Mario ya puso a mano una etiqueta de rebaja, no se repite. No dice «Nueva» para que no se entienda recién construida. Mismo código en el inicio, el catálogo y `/colocadas/`; en la ficha va en `#avi`.

## Distribución o plano (desde 2.22)
- Botón «Distribución (plano)» en `#md-hub` (`plAbre`, solo con ficha «Con mis datos» publicada). `plSube` sube `slug/plano-<sello>.{webp|jpg|svg}`, actualiza `planos.json` de mh-fichas (`{v:1,items:{slug:{f,n}}}`, se lee con la API, no de la página) y pone el botón en la ficha y en su `-c` sin volver a publicarlas. `pubWeb` lee `planos.json` y lo vuelve a poner (`MHWEB.ponPlano`, entre `<!--mhp-->` y `<!--/mhp-->`). Al cerrar se conserva para cuando se reactive; se borra solo con «Quitar el plano».
- Planos listos por condominio: `planos/lista.json` de mh-fichas (`plLista` lo reconoce por el nombre; `plGrupo`). Para agregar otro condominio basta con sumar un grupo ahí. Los dibujos son propios (medidas sin clóset); no publicar planos originales con logos, nombres o números de catastro.
- Evento GA: `ver_distribucion`.

## Torre, piso o detalle (desde 2.24; pedido de Mario)
- Campo `pg-detalle` debajo del nombre. `nomF(d)` = nombre + detalle: va **adentro** de la ficha, el PDF, los mensajes, las listas de la app y `sync.dat` (`n`). **Afuera va solo el nombre** (decisión de Mario, 2.26.2): portadas, video, imagen y `og:title` para compartir, portada de «Solicitar visita» y las tarjetas de la página (`p.nombre||p.titulo` en `RT.card`, copiado en todas las páginas).
- En `propiedades.json`: `titulo` = completo; `nombre` = corto, solo si hay detalle. `video.py` usa `nombre` si existe (la huella no cambia, así que poner el detalle no rehace los videos).
- `ltDetalle` corrige en el texto propio la línea «Ubicado en piso N». Nunca el número de apartamento: es público.

## Una sola pantalla para ingresar (desde 2.25; pedido de Mario)
- Lista de la propiedad (`renderHub`): **Información de la propiedad** (`portada`), **Ficha web y PDF** (`ficha`, con el plano adentro), **Videos** (o el arte si está cerrada; si es perdida no sale) y **Canales de publicación** (`canales`, con el rótulo y los textos por red). «Copiar textos para redes» (`.tx-go`) está a la vista en la propiedad y arriba en Canales. No volver a separarla en más pantallas.
- `infoArma()` arma «Información» al abrir moviendo los campos de siempre (mismos `id`, lo guardado no cambia): `c-texto`, `c-fotos`, `c-datos`, y la portada. **«Más opciones» y «Escribir el texto con la app» se quitaron en la 2.28** (Mario: no las usa y confunden; no volver a ponerlas): detalle, etiqueta y precio anterior quedan junto al precio, y los demás campos viven escondidos en `#c-oculto` porque la app los usa por dentro. `goTab('post')` lleva ahí mismo. Ficha y Canales solo abren con la propiedad ya guardada.
- `txLee(texto)` lee los datos del texto que Mario pega; `txAbre` muestra «Esto leí en tu texto» y solo llena lo que quede marcado (lo vacío viene marcado; lo ya escrito, no). Si algo no se reconoce con seguridad, no se llena: nunca inventar.
- La primera foto es también la de la portada mientras `pg-fauto`='1' (`covAuto`). «Usar otra foto» la separa; «Usar la foto principal» la devuelve. Las portadas guardadas antes quedan como estaban.

## Fotos que no están en el aparato (desde 2.26.3, no romper)
- Regla: una foto que no se pudo leer **nunca** borra la guardada. `saveProp` espera a que terminen de cargar (`_fcLee`) y conserva las del registro si en pantalla hay menos y Mario no quitó ni agregó (`_fcEdit`). `pbRestore` y el respaldo en archivo tampoco reemplazan fotos buenas por una lista vacía o incompleta (`fcN` = cuántas había al respaldar).
- `fcTrae`: al abrir una propiedad publicada sin fotos (o con ilegibles), las baja de mh-fichas (raw, y si no de la página), las guarda en el aparato y marca `pub[modo].sig`, para que no se vuelvan a subir ni se rehagan los videos.

## Propiedad en blanco (desde 2.26.4, no romper)
- `recupera(p)` (al abrir una propiedad y al arrancar): si está en blanco (`recVacia`: sin nombre, precio ni texto), la llena con el respaldo en la nube más reciente que tenga datos (`recNube`, de cualquier aparato) y, si no hay, con su ficha publicada (`recWeb`, por los últimos 4 números del id). Solo llena lo vacío.
- Una propiedad en blanco nunca reemplaza a una con datos: ni al guardar (`saveProp` da error), ni al restaurar, ni al traer de otro aparato. `_frm` evita que un guardado que termina tarde deje la pantalla nueva unida a la propiedad anterior.
- Desde 2.26.5, botón `#tr-bot` «Traer los datos de una ficha publicada» en Información (solo sin texto y sin fotos): `trAbre` → `trPone(slug)`. Si la propiedad ya está en la lista abre esa; no duplica.
- Desde 2.26.6: al escoger una ficha, primero la ficha publicada y después la nube; un respaldo sin texto no cuenta (así falló con la 5748: el respaldo también estaba sin texto).
- Desde 2.26.7: si solo falta el texto (aunque tenga fotos) también se recupera al abrir, y el botón sale siempre que no haya texto.

## Datos de otra propiedad (corregido en 2.26.8, no romper)
- `applySnapshot` deja en blanco (o en su valor de fábrica) todo campo que la propiedad no tenga guardado. Antes se quedaba el de la propiedad anterior: un lote salió publicado con «Torre B, piso 4». Al agregar un campo nuevo a `POST_FIELDS` no hace falta nada más. `loteArregla` limpia los lotes que quedaron con torre o piso.

## Condiciones, amenidades, notas y zona (desde 2.27; pedido de Mario)
- `MHWEB.CX`: `lee(texto)` reparte el texto pegado (condiciones, amenidades, lo demás); `ef(texto,x,f)` le pone encima lo que Mario cambió; `html(R,f)` arma la sección de la ficha: Sobre la propiedad → amenidades (tarjetas con el ícono rojo sobre cuadro rosado suave; el cuadro rojo sólido le pareció brusco a Mario) → Tome en cuenta (recuadro rojo; hasta la 2.28.1 decía «Bueno saber», a Mario le sonó informal) → Condiciones → Cómo se paga el ingreso → La zona. Orden y peso de los íconos pedidos por Mario (2.27.2). **Las listas salen siempre completas** (2.28.1: Mario no quiere «Ver las N» ni nada desplegable). **Lo que no tenga datos no aparece** (nada de «No indicado»). Una línea que no se reconoce nunca se bota: queda en «Sobre la propiedad».
- «Cómo se paga el ingreso» = 1. Para reservar: depósito; 2. Al firmar el contrato o al ingresar: primer mes. **Sin total y sin plazo en días** (decisión de Mario: no se paga todo junto; el plazo se acuerda en cada caso).
- Tarjeta `c-car` en Información (`cxArma`, `cxDib`). `pg-cx` = JSON con solo lo cambiado: `{c,no,ap,co,sobre,sab,ubi}`. Si otra propiedad del mismo condominio ya tiene amenidades o punto, los ofrece (`cxVecina`).
- **Privado, nunca publicar:** `pg-priv` (notas) y `ubi` (punto exacto). No van en la ficha, `-c`, PDF, textos, `propiedades.json` ni `sync.dat`. `persist` no deja las notas en localStorage; al recargar se leen de la propiedad (`_privPend`).
- Zona: `cxZona` hace una imagen con teselas de OpenStreetMap (con su crédito) y un círculo de 350 m corrido 130 a 260 m al azar y fijo; se sube como `slug/zona-<sello>.jpg` (también en `-c`). Si el mapa no carga, se publica sin él. «Punto exacto» es opcional por propiedad. Waze y Google Maps van solo por WhatsApp (`cxLlegar`), para que otros corredores no lleguen al propietario. El PDF no lleva mapa.
- Selector del punto (`cxMapa`, 2.29): OpenStreetMap conoce pocos condominios, por eso hay botón «Buscarlo en Google Maps» y se puede pegar el enlace largo, las coordenadas o el código plus (`cxPlus`, corto o completo). Los enlaces cortos maps.app.goo.gl no se pueden leer desde la página.
- `<script id="mh-texto">` en la ficha «Con mis datos» = texto original + lo marcado (`cxPub`), para que `recWeb` recupere la propiedad. Conservarlo.
- Texto completado directo en mh-fichas (2.27.5): si se edita una ficha publicada fuera de la app, escribir en `mh-texto` `{t, m:<ms>, d:{campo:valor}}`; `txNuevo` lo pasa a la propiedad guardada al abrirla (una vez por `m`, anotado en `p.txM`; si lo guardado aquí es más nuevo, pregunta). Al publicar desde la app, `m` desaparece.

## Sobras de otra propiedad y enlace del PDF (desde 2.27.7, no romper)
- `sobras`/`sobraTodas`: con texto propio, quita de `pg-piso`, `pg-condo`, `pg-interior`, `pg-amenidades`, `pg-nota`, `fc-desc` y `pg-tipo-en` lo que no calza con ese texto (era de otra propiedad); queda copia en `p.sob`. `limpiaForm` deja en blanco **todos** los campos: si se agrega uno, sumarlo ahí.
- `fcEnlace(neutral)`: enlace de «+ fotos» y «Ver todas las fotos» del PDF. Vacío o de nuestra página = la ficha web de esta propiedad; en el de corredores, su versión `-c` (antes podía abrir la que lleva el contacto de Mario). `fc-link` solo cuenta si es de otro sitio y ya no se llena solo.

## Condiciones de otra propiedad (corregido en 2.29.1, no romper)
- En un `<input type="hidden">`, `defaultValue` devuelve lo último que se le puso: `applySnapshot` los deja siempre en blanco si la propiedad no los tiene. Antes `pg-cx` y `pg-priv` pasaban de una propiedad a la siguiente.
- «Amueblado»: en un lote no sale ni se pregunta; en venta sale solo si lo está (nunca «No»); en alquiler sale lo que Mario marque.
- `mh-texto` con `m` y `cx:1` pasa también `x` a `pg-cx` (conserva el punto del mapa).
- `sobraN` limpia solo lo guardado que trae las condiciones de Vistas del Irazú (así viajaron el 25 dic 2026). Prueba: llenar los 35 campos en una propiedad y abrir otra vacía: todos deben quedar en blanco.

## Miniatura de la lista (2.29.2)
- `saveProp` nunca deja `thumb` vacío si hay fotos o ya había una. `thFalta` (en `refreshList`) hace la que falte: foto de portada → primera foto → miniatura de la ficha publicada; no cambia `updated`.
- Mascotas «consultar» se muestra como «A valorar» (palabra de Mario, 2.29.3).
- Sin foto de portada guardada se usa la primera foto (al abrir y al guardar, 2.29.4). «Información» en amarillo dice qué falta («Falta: precio»).

## Descartado por Mario
- Filtros de mascotas y amueblado en el catálogo: salieron en la 2.30 y se quitaron en la 2.31 (26 dic 2026). No volver a proponerlos.
- «Cómo trabajo su propiedad» en la página: descartado por Mario (26 dic 2026). No volver a proponerlo.

## Enlaces marcados por red (desde 2.32)
- `ltMarca(url,red)` agrega `?utm_source={facebook|instagram|whatsapp}&utm_medium=social` a los enlaces de «Copiar textos para redes» (comentario de Facebook, WhatsApp e «Instagram · enlace para historias»). Los rótulos ya van con `utm_source=rotulo` (repo qr). El resumen semanal (mh-resumen, `fuente_de`) los agrupa: no cambiar los nombres en un solo lado. No marcar los enlaces de la página, la ficha ni el PDF.

## Hoy toca publicar (desde 2.33; aprobado por Mario el 26 dic 2026)
- Tarjeta en Inicio debajo de «Nueva propiedad» (`#hoy-box`, `hoyPinta` desde `renderHome`): 2 propiedades disponibles por día, cada una en una red distinta. **Nada se publica solo**: Mario publica a mano.
- Redes: solo fanpage, ig, grupos, fbmk (IkiHomes no entra: lo maneja Mario). Plazos `HOY_R` (decisión de Mario, para no parecer spam): grupos y fbmk 14 días, fanpage e ig 30; con rebaja de precio, 7 (`HOY_REBAJA`). Orden: nunca publicada en esa red → rebaja → la que lleva más tiempo sin publicarse.
- Lo anotado vive dentro de `rec.canales` (viaja en respaldos y entre aparatos sin tocar sync.dat): `canales[k]` = primera vez (lo de siempre), `'u.'+k` = última vez, `'p.'+k` = «moneda:precio» al publicar, `_pausa` = pausada. Los recorridos de `CANALES` ignoran esas claves; `toggleCanal` al desmarcar borra también `u.`/`p.`.
- Lo del día (fijo hasta mañana) en localStorage `mh_portadas_hoy` `{d,it:[{id,k,why,ok}],sk}`. «Otra» agrega a `sk`.
- Botones: «Copiar texto» = `ltTextos` filtrado (`HOY_TX`), «Descargar portada» = `download(['feed'])` o `['portrait']` en Instagram; `hoyCarga` abre la propiedad sin salir de Inicio. Las hojas con `_lt.hoy` vuelven a Inicio al cerrar.

## Venta y alquiler a la vez (desde 2.34; pedido de Mario, 27 dic 2026)
- Una sola propiedad en venta con «¿También se alquila?» (`pg-alq2` = '1', `pg-alq2-m` $|₡, `pg-alq2-p` alquiler por mes; en `#alq2-wrap`, junto al precio anterior; solo con SE VENDE y sin VENDIDO). `pg-op` sigue en 'venta': todo lo demás (sync.dat, MH Gestión, PDF, rótulos) la trata como venta.
- Video (2.34.1, aprobado por Mario): `D.tamb` = píldora blanca con letra roja debajo del precio en `vdPanel` (video de la página y de redes). `video.py` la arma desde `tambien` de `propiedades.json` y la suma a la huella (`clave`) solo si existe: las demás propiedades no se rehacen. `mdDatos` hace lo mismo en los videos del aparato. No subir `DISENO` por esto. **No cambiar sync.dat por esto.**
- `alq2(d)` / `alqDom()` → `{op:'alquiler',precio,moneda,periodo:'mes',precioTexto}`. `fichaData` lo pone en `tambien` (mh-data y `propiedades.json`). `getData()` no trae esos campos: `fichaData` los lee del formulario.
- Portada «Página» y «Panel»: píldora «También en alquiler · $1,500 / mes» debajo del precio (`u.tamb`). Ficha: la misma línea bajo el precio (`tambienTxt`). Textos por red: se agrega «También disponible en alquiler: … al mes.» antes de los hashtags si el texto no dice «alquil».
- Agendar visita: con `tambienTxt`, el formulario pregunta «Para comprar / Para alquilar» (`qo`, bloques `VIS_AL`/`VIS_VE`, `#svA`/`#svV`); el mensaje queda en el formato fijo de siempre (comprar o alquilar), con el precio que corresponde.
- Página: `RT.como(p,'alquiler')` convierte la propiedad en su versión de alquiler (precio mensual y «También en venta»). El catálogo la usa al filtrar «En alquiler» y el inicio en las destacadas de alquiler. `RT.card` dibuja la línea `tambien`. Mismo código en la app (`MHWEB`), el inicio, el catálogo y `/colocadas/`.

## Sincronizar: un solo botón (desde 2.35; pedido de Mario, igual que MH Gestión)
- Botón `#syBtn` (flechas, arriba junto al Manual, con punto verde/anaranjado/rojo) y tarjeta `c-sy` «Mis aparatos» en Ajustes (Sincronizar + «Guardar una copia en mis archivos» = `#bk-export`). Todo lo demás (llaves, `gh-acc`, `c-respaldo`, `c-nube`) va cerrado en `#sy-adv` «Solo para emergencias». Decisión de Mario: no agregar más botones de respaldar o traer.
- `syRun(manual)`: `syTrae` lee los `ultimo.dat` de los otros aparatos; si su huella cambió (y no se juntó ya: localStorage `mh_sy_vis`), `syJunta` baja su respaldo y **junta propiedad por propiedad: gana la más reciente** (`syT` = mayor de `updated` y `neg.u`), nunca borra, una propiedad en blanco no reemplaza a una con datos, la que está abierta en pantalla se deja para la próxima vuelta (solo en automático). Los canales usan su propio sello `canales._t` (lo ponen `toggleCanal`, `hoyMarca`, `hoyPausaPon`). Después sube con `pbBackup(manual,true)` y llama `syncNow`.
- Corre solo al abrir (tras la bóveda), al volver a la app, cada 10 min, al recuperar internet y 25 s después de cada `syncSoon` (mínimo 2 min entre corridas automáticas). `ptCheck` y `pbAuto` ahora solo llaman `syRun(false)`; ya no se pregunta «¿Traer los cambios de la Mac?».
- Fotos por tandas de 12 (`pbBackup`): cada tanda es un commit propio y se guarda `mh_bk_ph`, así una subida cortada sigue donde iba. En automático, más de 40 fotos nuevas esperan a que Mario toque Sincronizar.
- Faltan llaves → hoja «Conectar este aparato» (`syConectaHoja`): clave de sincronización, llave «MH respaldos» y llave de las fichas. Formatos de mh-respaldos, sync.dat y rotulos.json sin cambios.

## Portadas nítidas para redes (desde 2.35.1; pedido de Mario, 28 dic 2026)
- `renderFmt` descarga Carrusel, Imagen única e Historia **al doble** (2160 px de ancho) en JPG 0.94; IkiHomes sigue en 1440×1080 PNG. `MHTrends.render` acepta `d.esc` (escala): dibuja con los mismos tamaños y `ctx.setTransform`; `avgLuma` multiplica por `_S` porque `getImageData` no usa la escala. La vista previa y el PDF siguen al tamaño normal.
- La foto de portada se guarda hasta 2400 px (`shrinkToBlob`, antes 1800) y `enhancePhoto` ya no la baja a 1600. Las guardadas antes quedan en 1800 hasta que se cambie la foto.
- Primer comentario de Facebook (2.35.2): el WhatsApp va como enlace corto `https://wa.me/506…` sin `?text=`; con el mensaje armado salía larguísimo y Facebook cortaba el enlace en los paréntesis. La ficha y el PDF siguen con el mensaje armado.
- Enlaces cortos (2.35.3): `ltMarca` da `www.mhfinancecr.com/<4 últimos del slug>/?f|i|w` (página que lleva a la ficha con la misma marca utm). `cortoFile` la arma para todas las fichas activas en cada `idxFiles`. Si el slug no termina en 4 números, queda el enlace largo de siempre.
- Enlaces dentro del texto: se probó en la 2.36 y **Mario lo devolvió en la 2.37** (28 dic 2026): el texto de Fan page/grupos e Instagram va sin enlaces externos y los enlaces cortos (WhatsApp y ficha) van en «Facebook · primer comentario» (`com`). No volver a meterlos en el texto.

## Logo (desde 30 dic 2026, aprobado por Mario y su diseñador)
- Trazos nuevos en `LOGO_PATH` y `MHP` (`M` = la M con FINANCE, `H`, `WHITE` = M + espacio + H), con `viewBox="0 0 677 727"` y `translate(0,727) scale(0.1,-0.1)`. No redibujarlos, no quitarle las patas a la M ni redondear las puntas de la H.
- Colores exactos: M y FINANCE `#21234C`, H `#6E1C1E`; en blanco, todo `#FFFFFF`. Nada dorado en el logo ni en los íconos.
- El monograma va **siempre con FINANCE**. Única excepción: `favicon.svg` (pestaña del navegador).
- Las fichas para corredores (`-c`) no llevan marca.
- 2.38: la portada de «Solicitar visita» se publica como `slug/visita/portada-<sello>.jpg` (nombre nuevo cada vez, porque WhatsApp guarda la imagen vieja) y `visPage` la anuncia. En `propiedades.json` cada ítem lleva `og` (ruta de su imagen para compartir); `cortoFile` la usa (antes adivinaba el nombre por la miniatura y a veces apuntaba a una imagen que no existía).

## Pedir opinión (2.39; textos aprobados por Mario, 30 dic 2026)
- `OP_PIDE` + `opPideTxt(k)`: hoja «¿A quién le pide la opinión?» con 4 opciones (vendio, compro, alquilo, inquilino); solo cambia la línea del agradecimiento. El enlace va como `/opinion/?<clave>` y la página escoge sola «¿En qué le acompañé?». Mario rechazó «su experiencia conmigo» y «el proceso de su propiedad»: no volver a usarlos. Habla en nombre de Mario Herrera (los clientes lo conocen así), con «de MH Finance Costa Rica» solo en el saludo.

## Mi gafete (desde 2.41; pedido de Mario, 31 dic 2026)
- Tarjeta `#c-gaf` en Ajustes: estado de cada gafete y botones para marcarlo perdido, reemplazado o vigente. En un solo commit copia `gafete/vigente.txt` o `gafete/no-vigente.html` de mh-fichas sobre `gafete/<NN>/index.html` y anota `gafete/estado.json`; después vuelve a leer la página para confirmar. Detalles en el CLAUDE.md de mh-fichas. Si cambian los textos «Gafete vigente» / «Gafete no vigente» (`marca`), cambiarlos en los dos lados.
- Un gafete nuevo se agrega a mano: carpeta con el número siguiente, su línea en `estado.json` y su QR. Nunca repetir número. La cédula personal de Mario no va.

## Fondo de «Quiero visitar» y «Busco algo parecido» (desde 2.42; aprobado por Mario, 31 dic 2026)
- `coloCanvas` usa `arte-compartir-2.jpg` (piscina de la portada de la página, franja y logo ya puestos; **sin holograma en el fondo**, Mario lo quiere solo en el recuadro) y `arte-holograma.png` en el recuadro. Se cargan al abrir la app; si faltan, sale el fondo liso de antes. Si se cambia uno, ponerle nombre nuevo (`sw.js` guarda la copia).

## Manual al día con la 2.43 (2.43.1, 31 dic 2026)
- Solo manuales (constante `MANUAL` y PDF): Ajustes con Mis aparatos y Mi gafete arriba (llaves en «Solo para emergencias»), Linktree para compartir = www.mhfinancecr.com/enlaces/ (los QR impresos siguen en mhfinancecr.github.io/qr/?r=N), portadas «Quiero visitar» y «Busco algo parecido» con la piscina de fondo y el holograma en la tarjetita. Capturas nuevas de Inicio, Ajustes, Mis enlaces, Mi gafete y la portada de visita.
