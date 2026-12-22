# Check 7 — Monitoreo continuo y respuesta a incidentes de SecureRequest

## 1. Objetivo

Implementar una estrategia de monitoreo continuo y respuesta a incidentes de seguridad para SecureRequest, orientada a identificar oportunamente fallos de disponibilidad, desviaciones en los controles de seguridad y vulnerabilidades conocidas en los componentes desplegados.

La estrategia complementa los controles implementados durante las etapas de desarrollo, integración continua y despliegue seguro, extendiendo el enfoque DevSecOps hacia la operación y el mantenimiento de la aplicación.

Los objetivos específicos son:

- Automatizar las verificaciones de disponibilidad.
- Comprobar la presencia de cabeceras HTTP de seguridad.
- Identificar nuevas vulnerabilidades en las imágenes publicadas.
- Establecer un procedimiento de respuesta a incidentes.
- Validar la detección, contención y recuperación mediante tres simulaciones controladas.
- Verificar la recepción de notificaciones nativas por correo electrónico ante fallos del monitoreo.
- Mantener evidencias que permitan la trazabilidad y mejora continua de los controles implementados.

## 2. Estrategia de monitoreo

SecureRequest incorpora un mecanismo de monitoreo automatizado mediante GitHub Actions, independiente del pipeline principal de integración y despliegue continuo.

El monitoreo se encuentra orientado a tres dimensiones operativas:

| Dimensión | Control implementado | Objetivo |
|---|---|---|
| Disponibilidad | Verificación del endpoint `/health` | Detectar respuestas incorrectas o fallos de conexión. |
| Seguridad HTTP | Comprobación de cabeceras de seguridad | Identificar la ausencia de controles de protección del navegador. |
| Gestión de vulnerabilidades | Reescaneo mediante Trivy | Detectar vulnerabilidades conocidas en la imagen etiquetada como producción. |

La separación entre el pipeline CI/CD y el workflow de monitoreo permite ejecutar verificaciones de seguridad sin necesidad de realizar cambios en el código fuente.

### 2.1. Arquitectura de monitoreo

```mermaid
flowchart TD
    A[GitHub Actions - Monitoreo] --> B[Verificacion de disponibilidad]
    A --> C[Verificacion de cabeceras HTTP]
    A --> D[Reescaneo Trivy]
    B --> E[SecureRequest en Render]
    C --> E
    D --> F[GHCR - Imagen produccion]
    B --> G{Resultado}
    C --> G
    D --> G
    G -->|Exitoso| H[Registro satisfactorio]
    G -->|Fallido| I[Registro del fallo]
    I --> M[Notificacion nativa de GitHub segun preferencias]
    M --> J[Analisis por el equipo responsable]
    J --> K[Respuesta y recuperacion]
    K --> L[Lecciones aprendidas]
```

Los fallos detectados quedan registrados en GitHub Actions. La notificación nativa por correo fue validada en una ejecución manual (INC-003). El análisis, escalamiento y respuesta requieren la intervención del equipo responsable, debido a que el workflow actual no incorpora un mecanismo explícito de gestión automatizada de incidentes.

## 3. Configuración del workflow de monitoreo

El archivo responsable de las verificaciones se encuentra ubicado en:

```text
.github/workflows/monitoreo.yml
```

### 3.1. Frecuencia de ejecución

El workflow se encuentra configurado para ejecutarse cada seis horas mediante una expresión cron.

```yaml
name: Monitoreo

on:
  schedule:
    - cron: "0 */6 * * *"
  workflow_dispatch:

permissions:
  contents: read
```

La configuración establece cuatro ejecuciones programadas por día.

| Horario UTC | Horario de Panamá (UTC-5) |
|---|---|
| 00:00 | 19:00 del día anterior |
| 06:00 | 01:00 |
| 12:00 | 07:00 |
| 18:00 | 13:00 |

Los horarios corresponden a la programación definida y pueden presentar retrasos asociados con la disponibilidad de GitHub Actions.

El evento `workflow_dispatch` permite ejecutar el monitoreo manualmente cuando se requiere una validación adicional.

La ejecución manual fue verificada satisfactoriamente. La ejecución programada se encuentra configurada, pero no fue validada de manera independiente durante este ejercicio.

### 3.2. Principio de mínimo privilegio

El workflow establece los siguientes permisos:

```yaml
permissions:
  contents: read
```

Esta configuración limita los permisos del token de GitHub Actions, reduciendo los privilegios innecesarios durante las actividades de monitoreo.

### 3.3. Configuración del entorno objetivo

La dirección del entorno de producción se administra mediante una variable del repositorio.

| Variable | Valor |
|---|---|
| `APP_URL` | `https://securerequest.onrender.com` |

La variable se utiliza para construir las solicitudes HTTP dirigidas al entorno de producción.

Debido a que corresponde a una URL pública, no requiere almacenarse como secreto.

### Evidencia 7.1 — Configuración de APP_URL

![Configuración de la variable APP_URL](evidencias/check07/Check07_01_Configuracion_APP_URL.png)

### 3.4. Resultados de la ejecución del monitoreo

Durante la validación se ejecutó manualmente el workflow de monitoreo, obteniendo resultados satisfactorios en sus tres trabajos.

| Trabajo | Resultado | Duración observada |
|---|---|---|
| Comprobar disponibilidad | Exitoso | 3 segundos |
| Comprobar cabeceras de seguridad | Exitoso | 3 segundos |
| Reescaneo de imagen en producción | Exitoso | 27 segundos |
| Ejecución general | Exitosa | 35 segundos |

Los trabajos se ejecutan de forma independiente y pueden realizarse en paralelo.

### Evidencia 7.2 — Ejecución exitosa del monitoreo

![Workflow de monitoreo ejecutado correctamente](evidencias/check07/Check07_02_Monitoreo_Exitoso.png)

## 4. Monitoreo de disponibilidad

El control de disponibilidad verifica el funcionamiento del endpoint de salud de SecureRequest.

```text
https://securerequest.onrender.com/health
```

### 4.1. Criterios de validación

Para considerar satisfactoria la comprobación, deben cumplirse las siguientes condiciones:

- La variable APP_URL debe encontrarse configurada.
- Debe establecerse una conexión con la aplicación.
- El código de respuesta HTTP debe ser 200.
- El cuerpo de la respuesta debe contener el indicador de salud esperado.

Respuesta esperada:

```json
{"status":"ok"}
```

### 4.2. Tolerancia a fallos transitorios

El workflow utiliza curl con parámetros de tiempo de espera y reintentos.

```bash
curl -sS -L \
  --max-time 60 \
  --retry 4 \
  --retry-delay 20 \
  --retry-all-errors \
  -o respuesta.json \
  -w "%{http_code}" \
  "$BASE_URL/health"
```

| Parámetro | Función |
|---|---|
| `--max-time 60` | Limita el tiempo de cada transferencia. |
| `--retry 4` | Permite hasta cuatro reintentos adicionales. |
| `--retry-delay 20` | Establece un intervalo de 20 segundos entre reintentos. |
| `--retry-all-errors` | Amplía las condiciones bajo las cuales se realizan reintentos. |
| `-L` | Permite seguir redirecciones HTTP. |
| `-w "%{http_code}"` | Obtiene el código de respuesta HTTP. |

Esta configuración permite tolerar determinados fallos transitorios y tiempos de inicio asociados con la infraestructura gratuita de Render.

### 4.3. Detección de fallos

Cuando la aplicación no responde correctamente, el workflow finaliza la comprobación con un código de salida distinto de cero.

```bash
if [ "$HTTP_CODE" != "200" ]; then
    echo "ERROR: La aplicación no respondió correctamente."
    exit 1
fi
```

También se verifica el contenido de la respuesta de salud.

```bash
if ! grep -q '"status":"ok"' respuesta.json; then
    echo "ERROR: Respuesta de salud incorrecta."
    exit 1
fi
```

El código de salida permite que GitHub Actions identifique la ejecución como fallida.

### 4.4. Resultado obtenido

| Indicador | Resultado |
|---|---|
| Conexión con producción | Exitosa |
| Código HTTP | 200 |
| Respuesta de salud | Correcta |
| Estado de la comprobación | Exitoso |

### Evidencia 7.3 — Verificación de disponibilidad

![Comprobación exitosa del endpoint de salud](evidencias/check07/Check07_03_Verificacion_Disponibilidad.png)

## 5. Monitoreo de cabeceras de seguridad

El segundo trabajo del workflow verifica la presencia de cabeceras HTTP relacionadas con la protección de la aplicación y sus usuarios.

### 5.1. Cabeceras monitoreadas

| Cabecera | Objetivo de seguridad |
|---|---|
| Content-Security-Policy | Reducir el riesgo de ejecución de contenido no autorizado y ataques XSS. |
| X-Content-Type-Options | Evitar interpretaciones incorrectas de tipos MIME. |
| X-Frame-Options | Mitigar ataques de clickjacking. |
| Strict-Transport-Security | Promover el uso obligatorio de HTTPS. |

### 5.2. Mecanismo de comprobación

El workflow obtiene las cabeceras HTTP de la aplicación y verifica la presencia de cada control.

```bash
falta=0

for c in content-security-policy x-content-type-options \
         x-frame-options strict-transport-security; do
    if grep -qi "^$c:" <<< "$H"; then
        echo "OK: $c"
    else
        echo "Falta: $c"
        falta=1
    fi
done

exit "$falta"
```

Cuando una cabecera requerida no se encuentra presente, el trabajo finaliza con un resultado de error.

### 5.3. Resultados obtenidos

| Cabecera | Resultado |
|---|---|
| Content-Security-Policy | Presente |
| X-Content-Type-Options | Presente |
| X-Frame-Options | Presente |
| Strict-Transport-Security | Presente |
| Total de controles satisfactorios | 4 de 4 |

### Evidencia 7.4 — Verificación de cabeceras de seguridad

![Resultado del monitoreo de cabeceras HTTP](evidencias/check07/Check07_04_Verificacion_Cabeceras_Seguridad.png)

### 5.4. Limitaciones del control

La implementación actual verifica la presencia de las cabeceras, pero no analiza la totalidad de sus valores ni la efectividad de sus políticas.

Asimismo, debido al seguimiento de redirecciones HTTP, las cabeceras obtenidas pueden corresponder a diferentes respuestas de una misma solicitud.

Como mejora futura, se recomienda validar los valores esperados sobre la respuesta HTTP final y ampliar el conjunto de cabeceras monitoreadas.

## 6. Reescaneo continuo de vulnerabilidades

La seguridad de una imagen Docker puede variar después de su publicación debido al descubrimiento de nuevas vulnerabilidades en sus componentes.

Por esta razón, SecureRequest incorpora un mecanismo de reescaneo periódico mediante Trivy.

### 6.1. Imagen analizada

```text
ghcr.io/mellys17/securerequest:produccion
```

La etiqueta `produccion` permite identificar la imagen destinada al entorno productivo.

### 6.2. Configuración del análisis

```bash
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}:produccion"

docker run --rm \
  -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy:0.57.1 image \
  --exit-code 1 \
  --severity CRITICAL,HIGH \
  --ignore-unfixed "$IMAGE"
```

El análisis se encuentra orientado a vulnerabilidades de severidad HIGH y CRITICAL para las cuales existe una corrección disponible.

Cuando se identifican vulnerabilidades que cumplen estos criterios, Trivy devuelve un código de salida de error.

### 6.3. Resultados obtenidos

| Indicador | Resultado |
|---|---|
| Herramienta | Trivy 0.57.1 |
| Sistema operativo identificado | Debian 13.8 |
| Vulnerabilidades HIGH reportadas | 0 |
| Vulnerabilidades CRITICAL reportadas | 0 |
| Total de vulnerabilidades reportadas bajo los criterios configurados | 0 |
| Estado del análisis | Exitoso |

### Evidencia 7.5 — Reescaneo de la imagen de producción

![Resultado del análisis periódico mediante Trivy](evidencias/check07/Check07_05_Reescaneo_Trivy_Produccion.png)

### 6.4. Limitaciones del análisis

Los resultados no implican la ausencia absoluta de vulnerabilidades.

La configuración excluye vulnerabilidades sin corrección disponible y no utiliza las severidades LOW y MEDIUM como criterios de bloqueo.

Adicionalmente, la etiqueta `produccion` puede modificarse y no garantiza por sí sola que la imagen analizada coincida exactamente con el artefacto que se encuentra ejecutándose en Render.

Se recomienda incorporar referencias por digest, actualizar periódicamente la herramienta de análisis y revisar los hallazgos excluidos mediante un proceso complementario de gestión de riesgos.

## 7. Procedimiento de respuesta a incidentes

Se propone un procedimiento de respuesta a incidentes adaptado al contexto operativo y académico de SecureRequest.

El procedimiento toma como referencia los principios de gestión de incidentes de NIST SP 800-61 Rev. 3 y su integración con las funciones del Cybersecurity Framework 2.0.

Para facilitar su aplicación práctica, se organiza en las siguientes etapas operativas.

### 7.1. Preparación

- Identificar los activos críticos.
- Establecer controles de monitoreo.
- Definir responsables y canales de comunicación.
- Mantener documentación de la infraestructura.
- Establecer procedimientos de recuperación.
- Preparar mecanismos de recopilación de evidencias.

### 7.2. Detección y análisis

- Identificar fallos mediante GitHub Actions o verificaciones manuales.
- Registrar la fecha y hora del evento.
- Analizar los registros de ejecución.
- Identificar los componentes afectados.
- Determinar la severidad y el impacto potencial.
- Diferenciar incidentes reales, fallos operativos y falsos positivos.

### 7.3. Contención

- Limitar el alcance del incidente.
- Aislar los componentes comprometidos cuando corresponda.
- Revocar accesos o credenciales comprometidas.
- Evitar cambios innecesarios que puedan destruir evidencias.
- Preservar los registros relevantes.

### 7.4. Erradicación

- Identificar la causa raíz.
- Corregir configuraciones incorrectas.
- Actualizar dependencias vulnerables.
- Eliminar componentes comprometidos.
- Validar los cambios mediante controles de seguridad.

### 7.5. Recuperación

- Restablecer los servicios afectados.
- Verificar la disponibilidad.
- Confirmar el funcionamiento de los controles de seguridad.
- Ejecutar pruebas adicionales cuando corresponda.
- Mantener vigilancia reforzada después del restablecimiento.

### 7.6. Actividades posteriores al incidente

- Documentar la cronología.
- Evaluar la efectividad de la respuesta.
- Identificar oportunidades de mejora.
- Actualizar procedimientos y controles.
- Registrar las lecciones aprendidas.
- Formalizar el cierre del incidente.

### 7.7. Flujo de respuesta

```mermaid
flowchart TD
    A[Preparacion] --> B[Deteccion]
    B --> C[Analisis y clasificacion]
    C --> D{Incidente confirmado}
    D -->|No| E[Registrar y continuar monitoreo]
    D -->|Si| F[Contencion]
    F --> G[Erradicacion]
    G --> H[Recuperacion]
    H --> I{Validacion exitosa}
    I -->|No| G
    I -->|Si| J[Cierre del incidente]
    J --> K[Lecciones aprendidas]
    K --> A
```

## 8. Clasificación y escalamiento de incidentes

Se propone una clasificación basada en el impacto sobre la confidencialidad, integridad y disponibilidad de los activos de información.

### 8.1. Matriz de severidad

| Severidad | Criterio | Ejemplo | Tiempo objetivo de atención propuesto |
|---|---|---|---|
| Crítica | Compromiso grave de información o interrupción generalizada. | Exposición de datos sensibles o acceso administrativo no autorizado. | Inmediato, hasta 15 minutos. |
| Alta | Afectación significativa de un servicio o control crítico. | Indisponibilidad de la aplicación o vulnerabilidad de alto impacto. | Hasta 1 hora. |
| Media | Afectación parcial con impacto limitado. | Ausencia de una cabecera de seguridad. | Hasta 4 horas. |
| Baja | Desviación menor sin impacto significativo inmediato. | Advertencia de configuración o componente próximo a quedar obsoleto. | Hasta 24 horas. |

Los tiempos establecidos corresponden a objetivos propuestos para el ejercicio académico. No constituyen acuerdos de nivel de servicio formalmente aprobados.

### 8.2. Responsabilidades propuestas

| Rol | Responsabilidad |
|---|---|
| Equipo DevSecOps | Revisar el monitoreo, analizar alertas y coordinar acciones técnicas. |
| Responsable de desarrollo | Corregir defectos y vulnerabilidades en el código. |
| Responsable de infraestructura | Gestionar Render, PostgreSQL y los servicios desplegados. |
| Responsable de seguridad | Clasificar incidentes, evaluar riesgos y validar las acciones correctivas. |
| Coordinador del proyecto | Gestionar comunicaciones, prioridades y cierre del incidente. |

En el contexto académico, una misma persona puede asumir diferentes responsabilidades.

### 8.3. Escalamiento

Ante la detección de un incidente, se propone:

1. Registrar el evento y asignar un identificador.
2. Determinar el impacto y la severidad.
3. Notificar al responsable correspondiente.
4. Escalar al coordinador del proyecto cuando el impacto lo requiera.
5. Aplicar las acciones de contención y recuperación.
6. Validar el restablecimiento.
7. Documentar y cerrar el incidente.

GitHub Actions proporciona notificaciones nativas por correo según las preferencias individuales. Se verificó su recepción para una ejecución manual fallida. El escalamiento al equipo, la confirmación de recepción y la respuesta siguen requiriendo intervención humana; no se ha implementado un canal centralizado.

## 9. Simulación controlada del incidente INC-001

Con el objetivo de validar la lógica de detección y recuperación, se realizó una simulación controlada de indisponibilidad.

El ejercicio se ejecutó en un entorno local aislado mediante Docker, evitando modificaciones sobre la infraestructura real de producción.

### 9.1. Registro del incidente

| Campo | Descripción |
|---|---|
| Identificador | INC-001 |
| Nombre | Indisponibilidad simulada del endpoint de salud |
| Fecha | 22 de diciembre de 2026 |
| Categoría | Disponibilidad |
| Severidad simulada | Alta |
| Dimensión CIA afectada | Disponibilidad |
| Entorno | Laboratorio local aislado |
| Herramientas | Docker, Nginx, PowerShell y curl |
| Responsable propuesto | Equipo DevSecOps |
| Causa raíz | Configuración intencional de Nginx para devolver HTTP 503 |
| Impacto simulado | Indisponibilidad del servicio |
| Interrupción provocada en producción | Ninguna |
| Estado final | Cerrado |

### 9.2. Arquitectura del entorno de simulación

```mermaid
flowchart LR
    subgraph LOCAL[Entorno local aislado]
        A[Monitor PowerShell] --> B[127.0.0.1:8085]
        B --> C[Contenedor Nginx]
        C --> D[Endpoint health simulado]
    end

    subgraph PROD[Produccion sin modificaciones]
        E[SecureRequest en Render] --> F[PostgreSQL]
    end
```

El contenedor utilizado se identificó mediante el nombre:

```text
securerequest-inc001
```

La imagen empleada fue:

```text
nginx:alpine
```

El puerto del contenedor se publicó exclusivamente sobre la interfaz local:

```text
127.0.0.1:8085
```

No se modificaron las variables de entorno de Render, la base de datos PostgreSQL, la variable APP_URL ni el workflow de monitoreo de producción.

### 9.3. Generación de la condición de fallo

Se configuró Nginx para devolver una respuesta HTTP 503 en el endpoint `/health`.

```nginx
server {
    listen 80;

    location = /health {
        default_type application/json;
        return 503 '{"status":"unavailable"}';
    }
}
```

El contenedor se inició mediante Docker utilizando un archivo de configuración temporal montado en modo de solo lectura.

```powershell
docker run -d --name securerequest-inc001 `
-p 127.0.0.1:8085:80 `
--mount "type=bind,source=$simDir,target=/etc/nginx/conf.d,readonly" `
nginx:alpine
```

Posteriormente, se verificó la respuesta mediante curl.

```powershell
curl.exe -i http://127.0.0.1:8085/health
```

Resultado obtenido:

```text
HTTP/1.1 503 Service Temporarily Unavailable
Content-Type: application/json

{"status":"unavailable"}
```

### Evidencia 7.6 — Simulación de indisponibilidad

![Generación de una respuesta HTTP 503 en el entorno aislado](evidencias/check07/Check07_06_Simulacion_Incidente.png)

### 9.4. Detección del incidente

Se desarrolló un script temporal en PowerShell para reproducir las comprobaciones principales de disponibilidad establecidas en el workflow de monitoreo.

El script utilizado fue ajustado para separar la salida informativa del código numérico de resultado.

```powershell
$monitor = {
    $url = "http://127.0.0.1:8085/health"
    $body = Join-Path $env:TEMP "inc001-respuesta.json"

    Write-Host "=== MONITOREO SECUREREQUEST ==="
    Write-Host "Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
    Write-Host "Endpoint: $url"

    $httpCode = curl.exe -sS --max-time 10 `
        -o "$body" -w "%{http_code}" "$url"

    $curlExit = $LASTEXITCODE

    if ($curlExit -ne 0) {
        Write-Host "ERROR: Fallo de conexion" -ForegroundColor Red
        return 1
    }

    Write-Host "Codigo HTTP: $httpCode"
    Get-Content $body | Out-Host

    if ($httpCode -ne "200") {
        Write-Host "ALERTA: INC-001 detectado" -ForegroundColor Red
        Write-Host "Severidad simulada: ALTA"
        Write-Host "Estado: INCIDENTE ABIERTO"
        return 1
    }

    if (-not (Select-String -Path $body -Pattern '"status":"ok"' -Quiet)) {
        Write-Host "ERROR: Respuesta de salud incorrecta" -ForegroundColor Red
        return 1
    }

    Write-Host "Aplicacion disponible correctamente" -ForegroundColor Green
    return 0
}

$resultado = & $monitor
Write-Host "Codigo de resultado del monitor: $resultado"
```

Resultado obtenido durante la detección validada:

```text
=== MONITOREO SECUREREQUEST ===
Fecha: 2026-12-22 15:55:28 -05:00
Endpoint: http://127.0.0.1:8085/health
Codigo HTTP: 503
{"status":"unavailable"}
ALERTA: INC-001 detectado
Severidad simulada: ALTA
Estado: INCIDENTE ABIERTO
Codigo de resultado del monitor: 1
```

El resultado demuestra que la lógica local de monitoreo identifica una respuesta HTTP incorrecta y devuelve un indicador de fallo.

El código `1` corresponde al valor retornado por el script de PowerShell, no al código de salida del proceso completo ni a una ejecución fallida del workflow real de GitHub Actions.

### Evidencia 7.7 — Detección del incidente

![Detección automatizada del incidente INC-001](evidencias/check07/Check07_07_Deteccion_Incidente.png)

### 9.5. Análisis de causa raíz

La causa raíz del incidente simulado fue una configuración intencional del servidor Nginx que devolvía una respuesta HTTP 503.

| Elemento | Resultado del análisis |
|---|---|
| Componente afectado | Servidor HTTP simulado |
| Causa inmediata | Respuesta HTTP 503 |
| Causa raíz | Configuración intencional de Nginx |
| Impacto sobre disponibilidad | Indisponibilidad simulada |
| Impacto sobre confidencialidad | No identificado en el ejercicio |
| Impacto sobre integridad | No identificado en el ejercicio |
| Alcance | Contenedor local |
| Compromiso de producción | No provocado por la simulación |

La identificación de la causa raíz permitió establecer una acción correctiva específica sin intervenir sobre componentes ajenos al incidente.

### 9.6. Contención

La contención se estableció mediante el aislamiento previo del entorno de simulación.

Los controles aplicados fueron:

- Ejecución dentro de un contenedor independiente.
- Publicación del puerto únicamente en localhost.
- Separación de la infraestructura productiva.
- Ausencia de modificaciones sobre PostgreSQL.
- Ausencia de modificaciones sobre los secretos del repositorio.
- Conservación de evidencias de detección y recuperación.

El aislamiento permitió limitar el alcance del ejercicio al entorno local.

### 9.7. Erradicación y acción correctiva

Para corregir la causa raíz, se modificó la configuración temporal de Nginx para devolver una respuesta HTTP 200.

```nginx
server {
    listen 80;

    location = /health {
        default_type application/json;
        return 200 '{"status":"ok"}';
    }
}
```

Antes de aplicar la modificación, se verificó la sintaxis de la configuración.

```powershell
docker exec securerequest-inc001 nginx -t
```

Resultado:

```text
nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
nginx: configuration file /etc/nginx/nginx.conf test is successful
```

Posteriormente, se realizó la recarga de la configuración.

```powershell
docker exec securerequest-inc001 nginx -s reload
```

La validación previa permitió reducir el riesgo de introducir errores adicionales durante la acción correctiva.

### 9.8. Recuperación del servicio simulado

Después de aplicar la corrección, se ejecutó nuevamente el monitor.

```powershell
$resultado = & $monitor
Write-Host "Codigo de resultado del monitor: $resultado"
```

Resultado obtenido:

```text
=== MONITOREO SECUREREQUEST ===
Fecha: 2026-12-22 15:57:43 -05:00
Endpoint: http://127.0.0.1:8085/health
Codigo HTTP: 200
{"status":"ok"}
Aplicacion disponible correctamente
Codigo de resultado del monitor: 0
```

Se realizó una segunda comprobación a las 15:57:53, obteniendo nuevamente una respuesta satisfactoria.

| Indicador | Antes de la corrección | Después de la corrección |
|---|---|---|
| Código HTTP | 503 | 200 |
| Estado de salud | unavailable | ok |
| Resultado del monitor | 1 | 0 |
| Disponibilidad simulada | No disponible | Disponible |
| Estado del incidente | Abierto | Recuperado |

### Evidencia 7.8 — Recuperación del servicio

![Corrección de la configuración y recuperación del servicio simulado](evidencias/check07/Check07_08_Recuperacion_Servicio.png)

### 9.9. Validación posterior en producción

Una vez recuperado el servicio simulado, se verificó la disponibilidad del entorno real de SecureRequest.

```powershell
$respuesta = Invoke-WebRequest `
-Uri "https://securerequest.onrender.com/health" `
-UseBasicParsing `
-TimeoutSec 120
```

Se comprobó el código HTTP y el contenido de la respuesta mediante PowerShell.

```powershell
if ($respuesta.StatusCode -eq 200 -and
    ($respuesta.Content | ConvertFrom-Json).status -eq "ok") {
    Write-Host "VALIDACION EXITOSA: Produccion disponible" `
    -ForegroundColor Green
}
```

Resultado obtenido:

```text
Entorno: PRODUCCION
Codigo HTTP: 200
Respuesta: {"status":"ok"}
VALIDACION EXITOSA: Produccion disponible
```

La validación se inició a las 15:59:34 del 22 de diciembre de 2026.

Este resultado confirma que SecureRequest se encontraba disponible en producción al momento de la comprobación posterior al ejercicio.

### Evidencia 7.9 — Validación posterior al incidente

![Disponibilidad de SecureRequest después de la simulación](evidencias/check07/Check07_09_Validacion_Post_Incidente.png)

### 9.10. Limpieza del entorno temporal

Después de finalizar las verificaciones, se detuvo y eliminó el contenedor utilizado para la simulación.

```powershell
docker stop securerequest-inc001
docker rm securerequest-inc001
```

Posteriormente, se comprobó que el contenedor ya no existía.

```powershell
docker ps -a --filter "name=securerequest-inc001"
```

El resultado no presentó contenedores asociados al ejercicio.

La eliminación del contenedor permitió finalizar el entorno de ejecución temporal sin afectar los servicios productivos.

### 9.11. Criterios de cierre

| Criterio | Resultado |
|---|---|
| Incidente detectado | Cumplido |
| Causa raíz identificada | Cumplido |
| Entorno de simulación aislado | Cumplido |
| Acción correctiva aplicada | Cumplido |
| Recuperación HTTP 200 | Cumplido |
| Respuesta de salud correcta | Cumplido |
| Segunda comprobación satisfactoria | Cumplido |
| Disponibilidad posterior de producción | Cumplido |
| Contenedor temporal eliminado | Cumplido |
| Evidencias recopiladas | Cumplido |

Con base en los resultados obtenidos, el incidente simulado INC-001 se considera cerrado.

## 10. Cronología y métricas de recuperación de INC-001

### 10.1. Cronología del incidente

Todos los horarios corresponden al 22 de diciembre de 2026, utilizando la zona horaria de Panamá (UTC-5).

| Hora | Evento | Resultado |
|---|---|---|
| 15:51:57 | Verificación de la condición de fallo | HTTP 503 |
| 15:53:51 | Primera detección del incidente | Alerta local generada |
| 15:55:28 | Detección validada con resultado numérico | Código 1 |
| 15:57:37 | Aplicación de la acción correctiva | Recarga de Nginx |
| 15:57:43 | Primera verificación de recuperación | HTTP 200 y código 0 |
| 15:57:53 | Segunda verificación de recuperación | HTTP 200 y código 0 |
| 15:59:34 | Inicio de la validación de producción | Validación satisfactoria |
| Posterior a la validación | Eliminación del contenedor | Limpieza confirmada |

### 10.2. Tiempo de detección observado

Se toma como referencia la primera comprobación documentada de la condición de fallo y la primera detección mediante el monitor.

```text
Primera comprobación del fallo: 15:51:57
Primera detección:              15:53:51

Tiempo transcurrido: 1 minuto y 54 segundos
```

Este valor representa el intervalo observado entre ambas actividades y no necesariamente el tiempo transcurrido desde el inicio real de la condición de fallo.

### 10.3. Tiempo de recuperación observado

Para la medición principal del ejercicio se utiliza la detección validada del incidente y la primera comprobación satisfactoria posterior a la corrección.

```text
Detección validada: 15:55:28
Recuperación:       15:57:43

Tiempo de recuperación: 2 minutos y 15 segundos
```

Si se toma como referencia la primera detección del incidente, el intervalo hasta la recuperación corresponde a 3 minutos y 52 segundos.

### 10.4. Resumen de indicadores

| Indicador | Resultado |
|---|---|
| Incidentes simulados | 1 |
| Incidentes simulados detectados | 1 |
| Incidentes simulados recuperados | 1 |
| Intervalo entre primera comprobación del fallo y detección | 114 segundos |
| Tiempo desde detección validada hasta recuperación | 135 segundos |
| Tiempo desde primera detección hasta recuperación | 232 segundos |
| Comprobaciones locales satisfactorias posteriores a la corrección | 2 |
| Validación posterior de producción | Exitosa |

Los resultados corresponden a un único ejercicio controlado. Por tanto, no constituyen métricas históricas de MTTD o MTTR ni garantías sobre los tiempos de respuesta ante incidentes reales.

## 11. Simulación controlada del incidente INC-002

### 11.1. Registro y alcance

| Campo | Resultado |
|---|---|
| Identificador | INC-002 |
| Fecha | 22 de diciembre de 2026 |
| Escenario | Intentos repetidos de autenticación incorrecta |
| Severidad simulada | Alta (clasificación propuesta) |
| Entorno | Contenedor local de SecureRequest, SQLite temporal |
| Cuenta | laboratorio.inc002, rol employee |
| Impacto real en producción | No provocado por el ejercicio |
| Estado | Cerrado técnicamente |

Se construyó la imagen `securerequest:inc002` y se ejecutó el contenedor `securerequest-inc002` en `127.0.0.1:8086`, con una clave generada aleatoriamente y una base SQLite temporal. Se comprobó el endpoint de salud, la ejecución como usuario no privilegiado (appuser, UID 999) y DEBUG desactivado. La cuenta de laboratorio se creó mediante el comando CLI de la aplicación; no se documentan contraseñas.

![Preparación del laboratorio](evidencias/check07/Check07_10_Preparacion_Laboratorio_INC002.png)

### 11.2. Detección y contención

El control de autenticación aplica límites por cuenta y origen mediante contadores persistentes, con un límite configurado de cinco solicitudes POST de autenticación por ventana de 60 segundos. El control se ejecuta antes de validar las credenciales, por lo que también contabiliza solicitudes legítimas. En el ejercicio se observó un acceso exitoso inicial, cuatro fallos posteriores y una respuesta HTTP 429 al siguiente intento. Esto valida la limitación de solicitudes, no una garantía de bloqueo de todo ataque distribuido.

![Bloqueo mediante rate limiting](evidencias/check07/Check07_11_Bloqueo_Rate_Limiting_INC002.png)

Los registros se consultaron mediante:

```powershell
docker logs --timestamps securerequest-inc002 2>&1 | Select-String -Pattern "login_failed|login_rate_limited"
```

Se observaron eventos `login_failed` y `login_rate_limited` sin exposición de contraseñas o tokens en los registros revisados. Los eventos no autenticados mostraron `actor_id=None`; también se observó `request_id=None`, lo cual limita la correlación y constituye una oportunidad de mejora.

![Registros de seguridad](evidencias/check07/Check07_12_Logs_Seguridad_INC002.png)

### 11.3. Recuperación y cronología

Tras esperar más de 60 segundos se realizó una autenticación legítima y se verificó el acceso al panel Mis solicitudes. No fue necesario desactivar el control ni modificar producción.

![Recuperación del acceso](evidencias/check07/Check07_13_Recuperacion_Acceso_INC002.png)

| Hora de Panamá (UTC-5) | Evento observado |
|---|---|
| 16:26:21 | login_success inicial |
| 16:26:37 | login_failed |
| 16:26:41 | login_failed |
| 16:26:44 | login_failed |
| 16:26:47 | login_failed |
| 16:26:50 | login_rate_limited; HTTP 429 |
| 16:30:30 | login_success posterior |

![Registros de recuperación](evidencias/check07/Check07_14_Logs_Recuperacion_INC002.png)

El intervalo entre el primer fallo observado y la contención fue de 13 segundos. Entre la contención y el acceso legítimo verificado transcurrieron 3 minutos y 40 segundos; este intervalo no representa la duración exacta del bloqueo. Se registraron siete eventos en la secuencia revisada. No se identificó un compromiso de credenciales en este ejercicio.

### 11.4. Cierre

Se detuvo y eliminó el contenedor temporal y se verificó su ausencia. El ejercicio valida la limitación de intentos, la generación de registros y la recuperación del acceso legítimo en laboratorio. No demuestra alertas automáticas ante eventos de autenticación ni una prueba de ataque distribuido en producción.

## 12. Simulación controlada del incidente INC-003

### 12.1. Preparación del canal de notificaciones

Se configuraron las preferencias individuales de GitHub Actions para recibir notificaciones por correo de workflows fallidos. No se incorporaron credenciales SMTP ni un servicio externo de envío.

![Configuración de alertas por correo](evidencias/check07/Check07_15_Configuracion_Alertas_Email.png)

### 12.2. Diseño y alcance

| Campo | Resultado |
|---|---|
| Identificador | INC-003 |
| Fecha | 22 de diciembre de 2026 |
| Severidad | Alta, simulada |
| Escenario | Fallo intencional de un job de monitoreo |
| Rama | docs/check06-check07 |
| Commit | e2b468a |
| Causa | Código de salida 1 intencional |
| Estado | Cerrado técnicamente |

Se agregó a `monitoreo.yml` un parámetro booleano `simular_fallo`, desactivado por defecto, y un trabajo independiente sin permisos del token. Los tres controles reales permanecieron intactos. La modificación se publicó en la rama de trabajo y no se había fusionado con `main` al realizar las pruebas.

```yaml
  workflow_dispatch:
    inputs:
      simular_fallo:
        description: "Simular un fallo para validar las alertas por correo"
        required: false
        default: false
        type: boolean
```

El trabajo adicional se ejecuta únicamente bajo la condición:

```yaml
  simulacion:
    name: Simulacion controlada de incidente
    if: ${{ github.event_name == 'workflow_dispatch' && inputs.simular_fallo == true }}
    runs-on: ubuntu-latest
    permissions: {}
    steps:
      - name: Generar fallo controlado
        run: |
          echo "INC-003: Simulacion controlada de alerta."
          echo "Severidad simulada: ALTA"
          echo "Objetivo: Validar notificaciones por correo."
          echo "Impacto en produccion: NINGUNO"
          echo "::error title=INC-003::Fallo simulado para validar alertas de monitoreo."
          exit 1
```

### 12.3. Detección y notificación

En Monitoreo #7 se activó el parámetro manual. Los tres controles reales finalizaron exitosamente y el trabajo de simulación falló en tres segundos con código de salida 1. El workflow quedó en estado Failure.

![Ejecución simulada INC-003](evidencias/check07/Check07_18_Ejecucion_Simulada_INC003.png)

Se recibió una notificación de `notifications@github.com` el 22 de diciembre de 2026 a las 4:52 p. m. (hora mostrada en el correo), identificando el workflow, la rama y el commit. La notificación reportó disponibilidad exitosa (51 s), cabeceras exitosas (52 s), reescaneo exitoso (17 s) y simulación fallida (3 s).

![Alerta por correo del monitoreo](evidencias/check07/Check07_20_Alerta_Email_Monitoreo_INC003.png)

La recepción valida el canal nativo para la cuenta participante y la ejecución manual. No se dispone de marcas temporales suficientes para calcular la latencia exacta de entrega del correo.

### 12.4. Retorno a la operación normal

Se ejecutó Monitoreo #8 en la misma rama y commit con `simular_fallo` desactivado.

| Control | Resultado | Duración |
|---|---|---|
| Disponibilidad | Exitoso | 6 s |
| Cabeceras | Exitoso | 4 s |
| Reescaneo | Exitoso | 24 s |
| Simulación | Omitido | 0 s |
| Workflow | Success | 31 s |

![Monitoreo normal posterior a INC-003](evidencias/check07/Check07_21_Monitoreo_Normal_Post_INC003.png)

No se provocó una caída de Render ni se modificaron PostgreSQL, APP_URL o los secretos. Las comprobaciones de disponibilidad exitosas demuestran que producción respondió durante las verificaciones, no disponibilidad ininterrumpida durante todo el ejercicio.

### 12.5. Cierre y resultados consolidados

| Ejercicio | Detección | Contención o recuperación | Estado |
|---|---|---|---|
| INC-001 | 114 s desde primera comprobación del fallo | 135 s desde detección validada | Cerrado |
| INC-002 | 13 s desde primer fallo hasta limitación | 220 s hasta acceso legítimo verificado | Cerrado |
| INC-003 | Job fallido en 3 s | Monitoreo #8 exitoso en 31 s | Cerrado |

Los intervalos tienen puntos de inicio y fin diferentes; no deben promediarse como MTTD o MTTR. La ejecución programada y la entrega de alertas a todos los integrantes permanecen pendientes de validación. Se seleccionaron 18 capturas para el informe, conservando su numeración original.

## 13. Lecciones aprendidas

La ejecución del ejercicio permitió identificar las siguientes lecciones:

1. La validación del código HTTP permite identificar condiciones de indisponibilidad.
2. La comprobación del contenido de la respuesta complementa la validación del estado HTTP.
3. La separación entre mensajes informativos y códigos de resultado mejora la interpretación automatizada de las comprobaciones.
4. La identificación de la causa raíz facilita la aplicación de acciones correctivas específicas.
5. La validación de configuraciones antes de su aplicación reduce el riesgo de introducir nuevos fallos.
6. La ejecución de comprobaciones posteriores permite verificar el restablecimiento del servicio.
7. El aislamiento de los entornos facilita la realización de ejercicios sin modificar la infraestructura productiva.
8. La recopilación de evidencias y marcas temporales mejora la trazabilidad del incidente.
9. La detección técnica debe complementarse con procedimientos de comunicación, escalamiento y asignación de responsabilidades.
10. La seguridad operativa requiere revisiones periódicas y mejoras continuas.
11. El rate limiting y los registros permiten detectar y contener intentos repetidos de autenticación.
12. Las notificaciones nativas pueden alertar sobre fallos sin modificar producción; su cobertura depende de las preferencias de los destinatarios.
13. Las simulaciones deben estar desactivadas por defecto y separadas de los controles reales.

## 14. Riesgos residuales y recomendaciones

A pesar de los controles implementados, se identifican oportunidades de mejora.

| Riesgo o limitación | Impacto potencial | Recomendación | Prioridad propuesta |
|---|---|---|---|
| Monitoreo cada seis horas | Detección tardía de incidentes entre ejecuciones. | Incorporar monitoreo de disponibilidad con mayor frecuencia. | Alta |
| Notificaciones nativas individuales, sin escalamiento centralizado | Posible falta de cobertura o atención de alertas. | Validar destinatarios, ejecuciones programadas y canal grupal. | Alta |
| Ejecución programada no verificada | Incertidumbre sobre la operación periódica efectiva. | Revisar y documentar ejecuciones originadas por schedule. | Alta |
| Verificación exclusiva de presencia de cabeceras | Configuraciones incorrectas podrían pasar inadvertidas. | Validar valores y políticas de seguridad. | Media |
| Validación JSON mediante grep | Posibles resultados incorrectos ante cambios de formato. | Utilizar un analizador JSON como jq. | Media |
| Seguimiento de redirecciones | Posible validación de cabeceras pertenecientes a respuestas intermedias. | Verificar la respuesta final y su código HTTP. | Media |
| Exclusión de vulnerabilidades sin corrección | Riesgos conocidos podrían permanecer sin tratamiento. | Incorporar revisión complementaria y controles compensatorios. | Alta |
| Uso de etiqueta produccion modificable | Posible diferencia entre imagen analizada e imagen ejecutada. | Utilizar referencias por digest y verificar el artefacto desplegado. | Alta |
| Uso de Trivy 0.57.1 | Posible obsolescencia de la herramienta. | Establecer un proceso periódico de actualización controlada. | Media |
| Ausencia de monitoreo centralizado de registros | Menor capacidad de correlación de eventos. | Integrar registros de aplicación, infraestructura y seguridad. | Media |
| Ausencia de pruebas reales de recuperación de Render | Incertidumbre sobre los tiempos de recuperación productivos. | Realizar ejercicios autorizados en un entorno de pruebas. | Alta |
| Expiración de PostgreSQL gratuito | Riesgo de interrupción y pérdida de información. | Migrar a almacenamiento persistente y establecer respaldos. | Alta |
| Ausencia de pruebas de restauración | Incertidumbre sobre la recuperación de datos. | Definir y validar procedimientos de respaldo y restauración. | Alta |

### 14.1. Propuesta de evolución

Como parte de la mejora continua, se recomienda incorporar progresivamente:

- Monitoreo externo de disponibilidad.
- Alertas centralizadas ante fallos y eventos de autenticación, con escalamiento y confirmación de recepción.
- Centralización de registros.
- Indicadores de seguridad y disponibilidad.
- Gestión formal de vulnerabilidades.
- Verificación de integridad de imágenes mediante digest y firmas.
- Pruebas periódicas de respuesta a incidentes.
- Procedimientos de respaldo y recuperación.
- Definición de objetivos RTO y RPO.
- Revisión periódica de los procedimientos operativos.

Estas actividades corresponden a recomendaciones futuras y no se presentan como controles actualmente implementados.

## 15. Evaluación del cumplimiento técnico

| Control | Estado |
|---|---|
| Workflow de monitoreo implementado | Validado |
| Programación cada seis horas | Configurada |
| Ejecución manual del monitoreo | Validada |
| Ejecución programada del monitoreo | Pendiente de validación |
| Monitoreo de disponibilidad | Validado |
| Monitoreo de cabeceras de seguridad | Validado en cuanto a presencia |
| Reescaneo de vulnerabilidades | Validado según criterios configurados |
| Procedimiento de respuesta a incidentes | Documentado como propuesta |
| Clasificación y escalamiento | Documentados como propuesta |
| Simulación controlada de incidente | Ejecutada |
| Detección local del incidente | Validada |
| Análisis de causa raíz | Completado |
| Contención mediante aislamiento | Validada |
| Recuperación del servicio simulado | Validada |
| Disponibilidad posterior de producción | Validada |
| Notificaciones nativas por correo | Validadas en ejecución manual INC-003 |
| Escalamiento automatizado centralizado | No implementado |
| Rate limiting y registros de autenticación | Validados en laboratorio INC-002 |
| Retorno al monitoreo normal | Validado en Monitoreo #8 |
| Simulación manual optativa | Validada en rama de trabajo; integración pendiente |
| Recuperación real de infraestructura productiva | No evaluada |
| Evidencias del ejercicio | Recopiladas |

## 16. Conclusiones

La implementación del Check 7 permitió extender el enfoque DevSecOps de SecureRequest hacia la operación y el monitoreo de seguridad de la aplicación.

Mediante GitHub Actions se establecieron verificaciones automatizadas de disponibilidad, presencia de cabeceras HTTP de seguridad y análisis periódico de vulnerabilidades sobre la imagen etiquetada como producción.

La ejecución manual del workflow permitió comprobar el funcionamiento satisfactorio de los tres controles implementados.

Adicionalmente, la simulación controlada del incidente INC-001 permitió validar la lógica de detección de una condición de indisponibilidad, identificar su causa raíz, aplicar una acción correctiva y verificar la recuperación del servicio simulado.

El tiempo observado entre la detección validada y la recuperación fue de 2 minutos y 15 segundos. Posteriormente, se confirmó la disponibilidad del entorno real de SecureRequest mediante una respuesta HTTP 200.

El ejercicio se realizó en un entorno local aislado, sin modificar la infraestructura productiva, y finalizó con la eliminación del contenedor temporal.

Los resultados obtenidos demuestran la importancia de integrar actividades de monitoreo, gestión de vulnerabilidades y respuesta a incidentes dentro del ciclo de vida del software seguro.

INC-002 complementó la evaluación mediante la limitación de solicitudes de autenticación, la revisión de registros y la recuperación del acceso legítimo en laboratorio. INC-003 confirmó la detección de un fallo controlado del workflow, la recepción de correo y el retorno al monitoreo normal con los tres controles exitosos.

Finalmente, los controles constituyen una base para la seguridad operativa. Permanecen como mejoras la validación de ejecuciones programadas, el escalamiento centralizado, el monitoreo de mayor frecuencia, la correlación de registros y las pruebas de recuperación productiva. La simulación optativa fue validada en la rama de trabajo y su incorporación permanente requiere revisión del equipo.

## 17. Referencias técnicas

- NIST SP 800-61 Rev. 3 — Incident Response Recommendations and Considerations for Cybersecurity Risk Management: https://csrc.nist.gov/pubs/sp/800/61/r3/final
- NIST Cybersecurity Framework 2.0: https://www.nist.gov/cyberframework
- NIST SP 800-218 — Secure Software Development Framework: https://csrc.nist.gov/pubs/sp/800/218/final
- OWASP Application Security Verification Standard: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Secure Headers Project: https://owasp.org/www-project-secure-headers/
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html
- GitHub Actions: https://docs.github.com/en/actions
- Trivy: https://trivy.dev/
- Docker: https://docs.docker.com/
- Nginx: https://nginx.org/en/docs/
- Render: https://render.com/docs
