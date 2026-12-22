# CHECK 5 — IMPLEMENTACIÓN DE PIPELINE CI/CD SEGURO

**Módulo relacionado:** M5  
**Proyecto:** SecureRequest  
**Repositorio:** mellys17/SecureRequest  
**Rama principal:** `main`  
**Herramienta de automatización:** GitHub Actions  
**Registro de imágenes:** GitHub Container Registry (GHCR)

## 1. Objetivo

Implementar un proceso de integración y despliegue continuo (CI/CD) que permita validar los cambios del proyecto SecureRequest mediante controles automatizados de seguridad antes de publicar una imagen de la aplicación.

El objetivo principal fue evitar que modificaciones que no hayan superado las verificaciones de seguridad y calidad continúen hacia la etapa de publicación.

Para cumplirlo, se implementaron diferentes etapas dentro de GitHub Actions, incluyendo análisis estático, detección de secretos, auditoría de dependencias, construcción y análisis de imágenes Docker, publicación en GHCR y generación de un inventario SBOM.

También se trabajó en la protección de la rama `main`, la revisión de cambios mediante pull requests, la configuración de CODEOWNERS y el uso de un entorno de producción protegido.

## 2. Implementación del pipeline de GitHub Actions

Se configuró el workflow principal en:

`.github/workflows/pipeline.yml`

El pipeline se ejecuta ante cambios en la rama `main` y mediante solicitudes de integración (pull requests).

Se definieron permisos específicos para el workflow, comenzando con permisos de lectura del contenido del repositorio:

```yaml
permissions:
  contents: read
```

Posteriormente, se organizaron las actividades en jobs independientes para separar los controles y facilitar la identificación de errores durante las ejecuciones.

Los principales jobs implementados fueron:

- `sast`: análisis estático con SonarQube Cloud.
- `secretos`: detección de secretos mediante Gitleaks.
- `dependencias`: auditoría de paquetes con pip-audit.
- `imagen`: construcción y análisis de la imagen Docker.
- `publicar`: publicación de la imagen en GHCR y generación del SBOM.

Esta organización permitió establecer un flujo automatizado en el que los controles principales se ejecutan antes de la publicación de la imagen.

## 3. Análisis estático de seguridad (SAST)

Se integró SonarQube Cloud como parte del pipeline para analizar el código fuente del proyecto.

El job `sast` realiza la preparación del entorno, ejecuta las pruebas automatizadas, genera el informe de cobertura y envía los resultados a SonarQube Cloud.

También se configuró la espera del Quality Gate para que el resultado del análisis sea considerado antes de finalizar el job.

Esta etapa permite detectar problemas de seguridad y calidad antes de continuar con la construcción de la imagen.

La integración se realiza mediante el secreto `SONAR_TOKEN`, evitando exponer credenciales directamente en el workflow.

## 4. Detección de secretos con Gitleaks

Se incorporó Gitleaks mediante el job `secretos`.

Esta herramienta analiza el contenido del repositorio para identificar posibles credenciales y secretos expuestos accidentalmente.

Se configuró como una etapa independiente del pipeline para que los resultados de la detección de secretos puedan revisarse antes de continuar con la construcción de la imagen.

Durante la ejecución final se generó el artefacto:

`gitleaks-results.sarif`

Este archivo contiene los resultados del análisis y permite conservar evidencia de la revisión realizada.

## 5. Auditoría de dependencias con pip-audit

Se implementó el job `dependencias` utilizando pip-audit para revisar las bibliotecas utilizadas por la aplicación.

La auditoría permite identificar paquetes que presentan vulnerabilidades de seguridad conocidas y conocer las versiones que contienen correcciones disponibles.

Durante el desarrollo se encontraron vulnerabilidades en dependencias del proyecto, por lo que se revisaron las versiones afectadas y se trabajó en su actualización.

También se mejoró el control de las dependencias mediante archivos de bloqueo y versiones definidas.

Esta etapa permite detectar riesgos asociados a las bibliotecas de terceros antes de construir y publicar la imagen.

## 6. Gestión de actualizaciones mediante Dependabot

Se trabajó en la configuración de Dependabot para automatizar la revisión de las dependencias del proyecto.

El archivo de configuración se ubicó en:

`.github/dependabot.yml`

Se corrigió su ubicación porque inicialmente se había colocado dentro de `.github/workflows`, cuando corresponde utilizarlo directamente dentro de `.github`.

La finalidad de esta configuración es facilitar la detección de actualizaciones disponibles y generar solicitudes de actualización para mantener las dependencias controladas.

Con esto se complementa la auditoría de pip-audit mediante un mecanismo de seguimiento de las actualizaciones de los paquetes utilizados.

## 7. Construcción segura de la imagen Docker

Se configuró el job `imagen` para construir la imagen Docker de SecureRequest.

Se trabajó en el Dockerfile para utilizar un usuario sin privilegios de administrador, con UID `10001`.

Esta configuración evita ejecutar la aplicación como usuario root dentro del contenedor y reduce los privilegios disponibles durante su ejecución.

También se estableció la identificación de la imagen mediante el SHA del commit que origina la construcción.

De esta manera, cada imagen puede asociarse con una versión específica del código fuente.

## 8. Análisis de vulnerabilidades con Trivy

Después de construir la imagen, se incorporó Trivy para analizar sus componentes y detectar vulnerabilidades conocidas.

Se configuró el análisis para identificar vulnerabilidades críticas y altas:

```bash
trivy image \
  --exit-code 1 \
  --severity CRITICAL,HIGH \
  --ignore-unfixed \
  app:${GITHUB_SHA}
```

La configuración establece que el proceso devuelva un error cuando se detecten vulnerabilidades de severidad `CRITICAL` o `HIGH` que tengan una corrección disponible.

Se utiliza `--ignore-unfixed` para excluir del bloqueo las vulnerabilidades que todavía no cuentan con una corrección disponible.

Después del análisis, la imagen se conserva como artefacto de GitHub Actions para utilizarla en la etapa de publicación.

## 9. Protección de la rama principal mediante Ruleset

Se trabajó en la protección de la rama `main` mediante las reglas del repositorio.

El objetivo fue establecer condiciones para controlar la incorporación de cambios a la rama principal.

Se contemplaron medidas como:

- Exigir que los cambios se incorporen mediante pull requests.
- Requerir la aprobación de otro integrante del equipo.
- Utilizar las comprobaciones del pipeline como controles previos a la integración.
- Evitar que se incorporen cambios sin cumplir las condiciones establecidas.

La configuración del ruleset se conserva como evidencia mediante una captura dentro del directorio:

`docs/evidencias/`

Esta evidencia permite demostrar la configuración aplicada a la rama principal.

## 10. Revisión de cambios mediante Pull Request

Se utilizó un pull request para incorporar los cambios del proyecto a la rama principal.

La solicitud fue revisada y aprobada por otro integrante del equipo, identificado en GitHub como `rickross507`.

El pull request número 1 corresponde a la incorporación del documento `04-sast.md`.

Durante el proceso se registró la aprobación del revisor y posteriormente se realizó la integración de los cambios a `main`.

GitHub muestra que el pull request fue fusionado y que las seis comprobaciones asociadas finalizaron correctamente.

Esta actividad permite demostrar que los cambios no se incorporaron únicamente mediante modificaciones directas, sino que pasaron por un proceso de revisión y aprobación.

## 11. Configuración de CODEOWNERS

Se incorporó el archivo:

`.github/CODEOWNERS`

Su finalidad es establecer responsables de revisión para determinados archivos del repositorio.

Se trabajó en la asignación de responsables para los archivos relacionados con la configuración del proyecto, especialmente los workflows y configuraciones de GitHub.

Esto permite identificar quién debe participar en la revisión de cambios que afectan componentes importantes del proceso CI/CD.

El archivo complementa las reglas de protección de la rama principal y el proceso de revisión mediante pull requests.

## 12. Entorno production y aprobación

Se trabajó en la configuración del entorno `production` de GitHub para separar la etapa de publicación de las etapas de análisis y construcción.

Este entorno permite establecer reglas de protección, como la aprobación requerida antes de ejecutar las acciones de publicación.

También se configuró el secreto `RENDER_DEPLOY_HOOK` para utilizarlo en la integración de despliegue cuando corresponda.

Las credenciales se mantienen como secretos de GitHub y no se incluyen directamente en el código del workflow.

El job `publicar` se ejecuta después de completar los controles previos y está condicionado a los eventos de publicación en la rama `main`.

La evidencia de aprobación del entorno debe conservarse junto con los detalles de la ejecución correspondiente cuando se utilicen las reglas de protección.

## 13. Fijación de acciones externas por SHA

Se revisaron las acciones externas utilizadas en los workflows y se fijaron mediante identificadores completos de commit SHA.

Entre las acciones utilizadas se encuentran:

- `actions/checkout`
- `actions/setup-python`
- `SonarSource/sonarqube-scan-action`
- `docker/login-action`
- `gitleaks/gitleaks-action`
- `anchore/sbom-action`

La fijación por SHA permite utilizar una revisión específica de cada acción, evitando depender únicamente de etiquetas que pueden cambiar con el tiempo.

Esta medida contribuye a mejorar la trazabilidad y el control sobre las dependencias externas utilizadas por GitHub Actions.

## 14. Publicación de la imagen en GitHub Container Registry

Se configuró el job `publicar` para publicar la imagen Docker en GitHub Container Registry.

La imagen se identifica utilizando el nombre del repositorio y el SHA del commit correspondiente.

El registro utilizado es:

`ghcr.io/mellys17/securerequest`

La autenticación se realiza mediante `GITHUB_TOKEN`, con los permisos necesarios para publicar paquetes.

Se verificó la publicación del paquete en GHCR, donde se encuentran disponibles las versiones de la imagen asociadas a los commits del proyecto.

Esto permite disponer de imágenes almacenadas en un registro de contenedores y mantener su trazabilidad con el código fuente.

## 15. Generación del SBOM

Se incorporó la generación de un inventario de componentes de software mediante la acción de Anchore SBOM.

El documento generado utiliza el formato SPDX:

`sbom.spdx.json`

Este archivo contiene información sobre los componentes incluidos en la imagen Docker.

En la ejecución final del pipeline se generó correctamente el artefacto `sbom.spdx.json`, que quedó disponible entre los artefactos de GitHub Actions.

Esto permite conservar un inventario de los componentes de la imagen publicada y facilita la revisión de las dependencias que forman parte de ella.

## 16. Resultado de la ejecución final del pipeline

Se verificó una ejecución del workflow en la rama principal `main`.

La ejecución identificada corresponde al run:

`50911575032`

GitHub muestra el estado general:

**Status: Success**

La ejecución tuvo una duración aproximada de 3 minutos y 28 segundos.

Los jobs mostrados en el resumen de GitHub Actions fueron:

| Job | Actividad | Resultado |
|---|---|---|
| Analisis SAST - SonarQube Cloud | Análisis estático | Correcto |
| Deteccion de secretos - Gitleaks | Análisis de secretos | Correcto |
| Auditoria de dependencias - pip-audit | Revisión de dependencias | Correcto |
| Construccion y escaneo de imagen | Construcción y análisis de imagen | Correcto |
| Publicar imagen en GHCR | Publicación de imagen | Correcto |

La ejecución también generó tres artefactos:

| Artefacto | Contenido |
|---|---|
| `gitleaks-results.sarif` | Resultados del análisis de secretos. |
| `imagen` | Imagen Docker construida. |
| `sbom.spdx.json` | Inventario de componentes de software en formato SPDX. |

El job `publicar` finalizó correctamente, lo que demuestra que la imagen pudo publicarse en GHCR después de completar las etapas anteriores.

## 17. Evidencias de cumplimiento del CHECK 5

### Evidencia 1. Ejecución del pipeline en verde en main

Se cuenta con una ejecución satisfactoria del workflow principal, en la cual los jobs de análisis, detección de secretos, auditoría de dependencias, construcción de imagen y publicación finalizaron correctamente.

**Enlace:**

https://github.com/mellys17/SecureRequest/actions/runs/50911575032

### Evidencia 2. Pull request aprobado por otro integrante

Se cuenta con el pull request número 1, correspondiente a la incorporación del documento `04-sast.md`.

La solicitud fue aprobada por `rickross507` y posteriormente fusionada en la rama `main`.

GitHub registra seis comprobaciones aprobadas en el proceso de integración.

**Enlace:**

https://github.com/mellys17/SecureRequest/pull/1

### Evidencia 3. Paquete publicado en GHCR

Se verificó el paquete `securerequest` en GitHub Container Registry.

El registro contiene imágenes asociadas a los commits del proyecto y permite consultar sus versiones disponibles.

**Enlace:**

https://github.com/mellys17/SecureRequest/pkgs/container/securerequest

### Evidencia 4. Ruleset

Se debe incluir la captura de las reglas de protección configuradas para la rama `main` dentro de:

`docs/evidencias/`

Esta captura respalda la configuración de protección de la rama principal.

## 18. Conclusión

La implementación del pipeline CI/CD seguro permitió establecer un proceso automatizado de validación y publicación para SecureRequest.

Se incorporaron controles para analizar el código fuente, detectar secretos expuestos, auditar dependencias y examinar la imagen Docker antes de su publicación.

También se trabajó en la ejecución del contenedor con un usuario sin privilegios de administrador, la protección de la rama principal, la revisión de cambios mediante pull requests, la configuración de CODEOWNERS y la fijación de acciones externas por SHA.

Como resultado, se obtuvo una ejecución satisfactoria del pipeline en `main`, con el job de publicación finalizado correctamente. Además, se generaron los artefactos de Gitleaks, la imagen Docker y el SBOM en formato SPDX.

Se verificó también la aprobación del pull request por otro integrante y la disponibilidad del paquete de SecureRequest en GHCR.

Con estas implementaciones se estableció un flujo de CI/CD que integra controles de seguridad y trazabilidad antes de publicar la imagen de la aplicación.

---

## 19. Enlaces de entrega

| Evidencia solicitada | Enlace |
|---|---|
| Pipeline en verde en `main`, con `publicar` aprobado | https://github.com/mellys17/SecureRequest/actions/runs/50911575032 |
| Pull request aprobado por otro integrante | https://github.com/mellys17/SecureRequest/pull/1 |
| Paquete de SecureRequest en GHCR | https://github.com/mellys17/SecureRequest/pkgs/container/securerequest |
| Captura del Ruleset | `docs/evidencias/` |

