# Guía del usuario

[English](../user-guide.md) · [Français](../fr/user-guide.md) · **Español** · [Italiano](../it/user-guide.md) · [Deutsch](../de/user-guide.md)

Esta guía es para las personas que leen sus feeds en FreshRSS. Su administrador le da la
dirección.

FreshRSS recopila las noticias de los sitios web que usted sigue, a través de su feed RSS o
Atom. Lo lee todo en un solo lugar, en el navegador o en una aplicación.

## Inicio de sesión

Abra la dirección que le ha dado su administrador. Llegará a la página de inicio de sesión de su
empresa. Use su cuenta y su contraseña habituales de la empresa.

FreshRSS no tiene una contraseña propia para el navegador. Cuando cambia su contraseña de la
empresa, no cambia nada en FreshRSS: sus feeds siguen donde estaban.

Su cuenta se crea en el primer inicio de sesión. Después de 8 horas sin actividad, tiene que
iniciar sesión de nuevo. Después de 7 días, tiene que iniciar sesión de nuevo en cualquier caso.

Si la página de inicio de sesión rechaza una contraseña correcta, puede que su cuenta no esté
autorizada. Pregunte a su administrador. Un acceso nuevo puede tardar hasta 5 minutos en
funcionar.

## Añadir un feed

Haga clic en **Administración de suscripciones** y después en **Añadir una fuente o categoría**.
Pegue la dirección del sitio web o de su feed. FreshRSS encuentra el feed en la mayoría de los
sitios web.

Agrupe sus feeds en categorías. Una categoría muestra juntos los artículos de todos sus feeds.

FreshRSS busca artículos nuevos en sus feeds con la frecuencia que define su administrador:
cada 15, 30 o 60 minutos.

## Leer el artículo completo

Algunos sitios web solo ponen el principio del artículo en su feed. Puede pedir a FreshRSS que
obtenga el texto completo del sitio web:

1. Abra **Administración de suscripciones** y haga clic en la rueda dentada del feed.
2. Abra **Avanzado**.
3. En **Ruta a la CSS de los artículos en la web original**, escriba el selector CSS del texto
   del artículo en ese sitio web. El botón de vista previa que está junto al campo muestra el
   resultado.
4. Guarde.

El selector es distinto en cada sitio web. Su navegador lo muestra: haga clic derecho en el
texto del artículo, elija **Inspeccionar** y busque el bloque que contiene todo el texto.

Su administrador de FreshRSS también puede instalar y activar la extensión **Af_Readability**.
Obtiene el texto completo sin ningún selector. Pídale que la active para el feed.

A partir de entonces, los artículos nuevos llegan completos. Para los artículos ya recibidos,
abra los ajustes del feed y vuelva a cargar el feed.

## Aplicaciones móviles y de escritorio

Las aplicaciones como NetNewsWire, Reeder o ReadYou no pueden usar la página de inicio de sesión
de la empresa. En su lugar usan una contraseña API:

1. En FreshRSS, abra **Configuración** y después **Perfil**.
2. Defina una **Contraseña API** y guarde.
3. En la aplicación, elija FreshRSS o API de Google Reader. Indique la dirección que figura
   abajo, su nombre de inicio de sesión y la contraseña API.

- API de Google Reader: `https://<address>/api/greader.php`
- API de Fever: `https://<address>/api/fever.php`

Si el perfil no tiene ningún campo de contraseña API, su administrador ha desactivado las
aplicaciones.

Cuando se le retira el acceso a FreshRSS, las aplicaciones también dejan de funcionar.

## Privacidad

Sus feeds y los artículos que lee se guardan en el servidor de su empresa. Los administradores
de FreshRSS pueden ver la lista de usuarios. Cada usuario solo ve sus propios feeds.
