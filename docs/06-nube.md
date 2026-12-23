# Check 6 — Despliegue seguro de SecureRequest

## 1. Objetivo

Implementar un proceso de despliegue seguro, automatizado y trazable para SecureRequest, integrando controles de seguridad en la construcción, publicación y ejecución de la aplicación en un entorno de producción.

El despliegue busca garantizar la confidencialidad, integridad y disponibilidad de la información mediante la gestión segura de secretos, el análisis de vulnerabilidades, el aislamiento de la base de datos y la protección de las comunicaciones.

## 2. Arquitectura de despliegue

La arquitectura implementada integra herramientas de automatización, seguridad y servicios en la nube bajo un enfoque DevSecOps.

| Componente | Tecnología | Función |
|---|---|---|
| Control de versiones | GitHub | Gestión y trazabilidad del código fuente. |
| Automatización | GitHub Actions | Ejecución del pipeline CI/CD. |
| Análisis estático | SonarCloud | Identificación de vulnerabilidades en el código. |
| Detección de secretos | Gitleaks | Identificación de credenciales expuestas. |
| Análisis de dependencias | pip-audit | Detección de vulnerabilidades conocidas. |
| Contenedores | Docker | Empaquetado y ejecución de la aplicación. |
| Escaneo de imágenes | Trivy | Identificación de vulnerabilidades en contenedores. |
| Registro de imágenes | GHCR | Almacenamiento y distribución de imágenes Docker. |
| Inventario de componentes | SBOM | Identificación de componentes de software. |
| Plataforma de producción | Render | Alojamiento y ejecución de la aplicación. |
| Servidor de aplicaciones | Gunicorn | Ejecución de la aplicación Flask. |
| Base de datos | PostgreSQL | Persistencia de información. |

### 2.1. Flujo de despliegue

```mermaid
flowchart TD
    A[Repositorio GitHub] --> B[GitHub Actions]
    B --> C[SonarCloud - SAST]
    B --> D[Gitleaks]
    B --> E[pip-audit]
    C --> F[Construccion Docker]
    D --> F
    E --> F
    F --> G[Escaneo Trivy]
    G --> H{Controles aprobados}
    H -->|No| I[Bloquear publicacion]
    H -->|Si| J[Publicar imagen en GHCR]
    J --> K[Generar SBOM]
    K --> L[Render Deploy Hook]
    L --> M[SecureRequest en produccion]
    M -->|Red privada| N[PostgreSQL]
    O[Usuario] -->|HTTPS| M
```

La publicación de la imagen y la solicitud de despliegue dependen de la ejecución satisfactoria de los controles de seguridad establecidos en el pipeline.

## 3. Seguridad de contenedores

La aplicación se distribuye mediante una imagen Docker, lo que permite mantener un entorno de ejecución consistente entre las etapas de desarrollo y producción.

Durante la implementación se aplicaron los siguientes controles:

- Construcción automatizada de la imagen.
- Actualización de la imagen base durante la construcción.
- Instalación controlada de dependencias.
- Análisis de vulnerabilidades mediante Trivy.
- Bloqueo de la publicación ante vulnerabilidades que incumplan los criterios configurados.
- Identificación de imágenes mediante el SHA del commit.
- Separación de las credenciales respecto al código fuente.

El análisis de imágenes se realiza mediante Trivy, configurado para detectar vulnerabilidades de severidad HIGH y CRITICAL que cuentan con corrección disponible.

```bash
trivy image --exit-code 1 \
  --severity CRITICAL,HIGH \
  --ignore-unfixed \
  app:${GITHUB_SHA}
```

El parámetro `--exit-code 1` permite bloquear la continuidad del pipeline cuando se identifican vulnerabilidades que cumplen los criterios establecidos.

El parámetro `--ignore-unfixed` constituye una limitación del análisis, debido a que excluye vulnerabilidades para las cuales todavía no existe una corrección disponible.

Por tanto, un resultado satisfactorio no implica la ausencia absoluta de vulnerabilidades.

## 4. Publicación segura de artefactos

Las imágenes Docker se publican en GitHub Container Registry (GHCR), utilizando el SHA del commit como etiqueta para facilitar la trazabilidad entre el código fuente y el artefacto desplegado.

Registro utilizado:

```text
ghcr.io/mellys17/securerequest
```

Imagen correspondiente al despliegue validado:

```text
ghcr.io/mellys17/securerequest:c98f6419f06046d6a7b2b93de5766df27f657829
```

Adicionalmente, se utiliza la etiqueta `produccion` para identificar la imagen destinada al entorno productivo y facilitar su análisis periódico.

La publicación se realiza mediante los permisos asignados al workflow de GitHub Actions.

### 4.1. Software Bill of Materials (SBOM)

Como parte del proceso de publicación, se genera un inventario de componentes de software mediante la herramienta Anchore SBOM Action.

El inventario utiliza el formato SPDX JSON y se almacena como artefacto del pipeline.

```text
sbom.spdx.json
```

La generación del SBOM permite:

- Identificar componentes y dependencias.
- Facilitar auditorías de seguridad.
- Mejorar la trazabilidad de la cadena de suministro.
- Apoyar la identificación de componentes afectados por nuevas vulnerabilidades.
- Facilitar actividades posteriores de respuesta a incidentes.

### Evidencia 6.1 — Publicación de imagen y generación del SBOM

![Publicación en GHCR y generación del SBOM](evidencias/check06/Check06_Publicacion_GHCR_SBOM_Exitoso.png)

## 5. Despliegue automatizado en Render

La aplicación se encuentra desplegada en la plataforma Render mediante una imagen Docker publicada previamente en GHCR.

URL del entorno de producción:

https://securerequest.onrender.com

El proceso de despliegue se integra con GitHub Actions mediante un Deploy Hook almacenado como secreto del repositorio.

El flujo implementado comprende las siguientes etapas:

1. Integración de cambios en la rama `main`.
2. Ejecución de los controles de seguridad.
3. Construcción y análisis de la imagen Docker.
4. Publicación de la imagen en GHCR.
5. Generación del SBOM.
6. Invocación del Deploy Hook de Render.
7. Descarga y ejecución de la imagen correspondiente al SHA del commit.
8. Verificación de la disponibilidad del servicio.

La ejecución satisfactoria del Deploy Hook confirma la aceptación de la solicitud de despliegue. La disponibilidad efectiva de la aplicación se verificó posteriormente mediante Render y solicitudes HTTP al entorno productivo.

### 5.1. Corrección de problemas durante el despliegue

Durante las primeras ejecuciones se identificaron dependencias requeridas por la aplicación que no estaban declaradas correctamente para el entorno de producción.

Entre las dependencias incorporadas se encontraron:

- Flask-WTF.
- WTForms.
- Flask-SQLAlchemy.
- SQLAlchemy.
- argon2-cffi.
- psycopg.
- Gunicorn.

También se identificaron configuraciones obligatorias relacionadas con la clave secreta de la aplicación y la conexión a PostgreSQL.

Las incidencias fueron corregidas mediante la actualización de las dependencias, la configuración de variables de entorno y la integración de los cambios mediante Pull Requests.

Posteriormente, se obtuvo una ejecución satisfactoria del pipeline y se verificó el despliegue automático en Render.

### Evidencia 6.2 — Despliegue automático exitoso

![Despliegue automático mediante Render Deploy Hook](evidencias/check06/Check06_Render_Despliegue_Automatico_Exitoso.png)

## 6. Gestión segura de secretos

Las credenciales y configuraciones sensibles se administran mediante mecanismos externos al código fuente.

### 6.1. Secretos de GitHub Actions

| Secreto | Propósito |
|---|---|
| `SONAR_TOKEN` | Autenticación con la plataforma de análisis estático. |
| `RENDER_DEPLOY_HOOK` | Activación del despliegue automatizado en Render. |

Los valores de estos secretos no se incluyen en el repositorio ni en la presente documentación.
### Evidencia 6.11 — Secretos de GitHub Actions

La configuración de secretos del repositorio permite gestionar las credenciales utilizadas por el pipeline CI/CD sin incorporar sus valores al código fuente.

![Secretos configurados en GitHub Actions](evidencias/check06/Check06_11_GitHub_Actions_Secrets.png)

### 6.2. Variables de entorno de Render

| Variable | Propósito |
|---|---|
| `SECRET_KEY` | Protección criptográfica de las sesiones y otros mecanismos de seguridad de Flask. |
| `DATABASE_URL` | Configuración de la conexión con PostgreSQL. |

La clave secreta se configura externamente y debe cumplir los requisitos de longitud establecidos por la aplicación.

La cadena de conexión a PostgreSQL se almacena como variable de entorno y no debe incorporarse al código fuente, imágenes, registros de ejecución o documentación pública.

### Evidencia 6.10 — Variables de entorno de Render

Se verificó la configuración de las variables DATABASE_URL y SECRET_KEY en el entorno de producción, manteniendo sus valores ocultos para proteger la información sensible.

![Variables de entorno configuradas en Render](evidencias/check06/Check06_10_Render_Variables_Entorno.png)

### 6.3. Controles aplicados

- Separación de secretos y código fuente.
- Almacenamiento de credenciales en mecanismos especializados.
- Detección automatizada de secretos mediante Gitleaks.
- Restricción de permisos del pipeline.
- Exclusión de valores sensibles de la documentación.

Ante una exposición de credenciales, se deberá realizar su revocación o rotación y analizar el posible impacto sobre los sistemas asociados.

## 7. Seguridad de la base de datos

Para el entorno de producción se configuró una instancia PostgreSQL administrada mediante Render.

La aplicación y la base de datos se encuentran ubicadas en la misma región, permitiendo utilizar la conectividad interna de la plataforma.

### Evidencia 6.8 — Disponibilidad de PostgreSQL

Se verificó que la aplicación SecureRequest y la instancia PostgreSQL 18 se encuentran operativas en la región Oregon, dentro del entorno Production de Render.

![Disponibilidad de PostgreSQL en Render](evidencias/check06/Check06_08_PostgreSQL_Disponible.png)

### 7.1. Aislamiento de red

Se eliminó la regla de acceso externo correspondiente al rango:

```text
0.0.0.0/0
```

La configuración resultante no permite rangos IP externos autorizados para acceder a la base de datos.

Este control reduce la superficie de exposición y limita el acceso directo desde Internet.

### Evidencia 6.9 — Aislamiento de red de PostgreSQL

La configuración de PostgreSQL establece cero rangos IP externos autorizados. La plataforma Render confirma que todo el tráfico entrante desde Internet se encuentra bloqueado mediante las reglas específicas de PostgreSQL.

![Restricciones de acceso externo a PostgreSQL](evidencias/check06/Check06_09_PostgreSQL_Aislamiento_Red.png)

### 7.2. Conexión interna

SecureRequest utiliza la URL interna de PostgreSQL mediante la variable de entorno `DATABASE_URL`.

La arquitectura evita la necesidad de exponer públicamente el servicio de base de datos para permitir la comunicación con la aplicación.

### 7.3. Controles de seguridad

| Control | Estado |
|---|---|
| Base de datos independiente de la aplicación | Implementado |
| Conexión mediante red interna | Implementado |
| Bloqueo de acceso externo mediante reglas de red | Configurado |
| Credenciales mediante variables de entorno | Implementado |
| Inicialización de la base de datos | Verificada |

La configuración de aislamiento fue revisada en la plataforma Render. No se realizó una prueba independiente de penetración contra la infraestructura de base de datos.

## 8. Validación del entorno de producción

Una vez completado el despliegue, se realizaron verificaciones funcionales y de seguridad sobre el entorno productivo.

### 8.1. Verificación de disponibilidad

Se utilizó el endpoint `/health` para comprobar que la aplicación respondiera correctamente.

Comando ejecutado mediante PowerShell:

```powershell
Invoke-WebRequest `
-Uri "https://securerequest.onrender.com/health" `
-UseBasicParsing `
-TimeoutSec 120
```

Resultado obtenido:

```text
HTTP Status: 200 OK
```

```json
{"status":"ok"}
```

El resultado confirma que la aplicación se encontraba disponible en el momento de la verificación.

### Evidencia 6.3 — Health Check de producción

![Health Check HTTP 200](evidencias/check06/Check06_Render_Health_200.png)

### Evidencia 6.4 — Validación posterior al despliegue automatizado

![Validación del endpoint de producción](evidencias/check06/Check06_Validacion_Health_Produccion.png)

### 8.2. Protección de las comunicaciones

El acceso público a SecureRequest se realiza mediante HTTPS, utilizando la infraestructura de Render para la protección de las comunicaciones entre el cliente y la aplicación.

Adicionalmente, se verificó la presencia de la cabecera HTTP Strict Transport Security (HSTS).

### 8.3. Cabeceras de seguridad HTTP

Se verificaron las siguientes cabeceras en el entorno de producción:

| Cabecera | Valor observado | Propósito |
|---|---|---|
| Content-Security-Policy | Política restrictiva basada en `default-src 'none'` | Reducir el riesgo de ejecución de contenido no autorizado. |
| Strict-Transport-Security | `max-age=31536000` | Promover el uso obligatorio de HTTPS. |
| X-Content-Type-Options | `nosniff` | Evitar la interpretación incorrecta de tipos MIME. |
| X-Frame-Options | `DENY` | Mitigar ataques de clickjacking. |
| Referrer-Policy | `same-origin` | Evitar la divulgación de referencias HTTP hacia dominios externos y mantener la compatibilidad con la validación CSRF mediante HTTPS. |
| Permissions-Policy | `camera=(), microphone=(), geolocation=()` | Restringir funcionalidades innecesarias del navegador. |
| Cache-Control | `no-store` | Evitar el almacenamiento en caché de las respuestas verificadas. |

La política Content Security Policy observada fue:

```text
default-src 'none';
style-src 'self';
img-src 'self';
font-src 'self';
form-action 'self';
frame-ancestors 'none';
base-uri 'none'
```

Estas configuraciones contribuyen a reducir riesgos asociados con ataques XSS, clickjacking, divulgación de información y uso de funcionalidades innecesarias del navegador.

### Evidencia 6.5 — Cabeceras de seguridad

![Cabeceras HTTP verificadas en producción](evidencias/check06/Check06_Render_Security_Headers.png)

## 9. Pruebas de seguridad y cobertura

Como parte de las actividades previas al despliegue, se ejecutaron pruebas automatizadas de seguridad utilizando Pytest dentro de un contenedor Docker local.

Las pruebas incluyeron controles relacionados con:

- Autenticación.
- Almacenamiento seguro de contraseñas mediante Argon2id.
- Gestión y expiración de sesiones.
- Protección CSRF.
- Control de acceso basado en roles (RBAC).
- Prevención de referencias directas inseguras a objetos (IDOR).
- Protección frente a XSS.
- Limitación de solicitudes.
- Validación de entradas.
- Cabeceras de seguridad.
- Configuración del entorno de producción.

### 9.1. Resultados obtenidos

| Indicador | Resultado |
|---|---|
| Pruebas ejecutadas | 25 |
| Pruebas exitosas | 25 |
| Pruebas fallidas | 0 |
| Tasa de éxito | 100% |
| Cobertura de código | 91% |
| Sentencias analizadas | 436 |
| Sentencias cubiertas | 396 |
| Sentencias no cubiertas | 40 |

Estos resultados corresponden a una versión local evaluada durante la preparación del despliegue. No deben interpretarse como una medición actualizada de la cobertura del commit final desplegado.

### Evidencia 6.6 — Pruebas de seguridad exitosas

![Resultado de las 25 pruebas automatizadas](evidencias/check06/check06-pruebas-seguridad-25-passed.png)

### Evidencia 6.7 — Cobertura de código

![Cobertura local del 91 por ciento](evidencias/check06/check06-cobertura-pruebas-91.png)

## 10. Resultados de los controles de seguridad

| Control | Resultado observado |
|---|---|
| Análisis estático SAST | Exitoso |
| Quality Gate de SonarCloud | Aprobado |
| Detección de secretos mediante Gitleaks | Sin hallazgos en la ejecución validada |
| Análisis de dependencias mediante pip-audit | Exitoso |
| Construcción de imagen Docker | Exitosa |
| Análisis de imagen mediante Trivy | Exitoso según criterios configurados |
| Publicación en GHCR | Exitosa |
| Generación del SBOM | Exitosa |
| Activación del Deploy Hook | Exitosa |
| Despliegue en Render | Verificado |
| Disponibilidad HTTP | 200 OK |
| Comunicación HTTPS | Verificada |
| Cabeceras de seguridad | Verificadas |
| Aislamiento de PostgreSQL | Configurado |

Los resultados corresponden a las ejecuciones y verificaciones realizadas durante la implementación del proyecto.

## 11. Modelo de responsabilidad compartida

El despliegue de SecureRequest en Render se fundamenta en un modelo de responsabilidad compartida, mediante el cual el proveedor de servicios en la nube y el equipo de desarrollo asumen diferentes responsabilidades relacionadas con la seguridad.

Render administra la infraestructura subyacente y los servicios de alojamiento y PostgreSQL administrado. El equipo de SecureRequest es responsable de la seguridad de la aplicación, los datos, las credenciales, las configuraciones y el proceso de despliegue.

### 11.1. Matriz de responsabilidad compartida

| Componente o control | Render (proveedor de nube) | Equipo SecureRequest (cliente) |
|---|---|---|
| Seguridad física | Protección de la infraestructura física. | No aplica directamente. |
| Infraestructura y virtualización | Administración y mantenimiento de la plataforma subyacente. | Selección y configuración de los servicios. |
| Sistema operativo y contenedores | Administración del entorno de ejecución subyacente. | Actualización y análisis de la imagen base Docker. |
| Seguridad de la aplicación | Proporcionar el entorno de alojamiento. | Desarrollo seguro, SAST y corrección de vulnerabilidades. |
| Dependencias de software | No administra las dependencias de la aplicación. | Auditoría mediante pip-audit, Dependabot y Trivy. |
| Identidades y accesos | Proporcionar mecanismos de acceso a la plataforma. | Gestionar usuarios, roles, permisos y autenticación. |
| Gestión de secretos | Proporcionar mecanismos de almacenamiento de variables de entorno. | Proteger, rotar y eliminar credenciales innecesarias. |
| Cifrado en tránsito | Proporcionar HTTPS y soporte TLS. | Configurar conexiones seguras, cookies y cabeceras HTTP. |
| Seguridad de PostgreSQL | Administrar la infraestructura y el motor de base de datos. | Proteger credenciales, configurar accesos y controlar los datos. |
| Seguridad de red | Proporcionar mecanismos de conectividad y aislamiento. | Restringir el acceso externo a PostgreSQL. |
| Pipeline CI/CD | Proporcionar mecanismos de integración para el despliegue. | Configurar GitHub Actions y ejecutar controles de seguridad. |
| Despliegue de contenedores | Ejecutar las imágenes y administrar el alojamiento. | Publicar imágenes verificadas mediante digest SHA-256. |
| Monitoreo y registros | Proporcionar registros y métricas de la plataforma. | Monitorear disponibilidad, seguridad y actividades sospechosas. |
| Respuesta a incidentes | Gestionar incidentes de la infraestructura del proveedor. | Identificar, contener, corregir y documentar incidentes de la aplicación. |
| Respaldo y recuperación | Proporcionar capacidades según el plan contratado. | Definir políticas de respaldo, retención y recuperación. |
| Privacidad y cumplimiento | Cumplir las obligaciones aplicables al proveedor. | Proteger los datos y cumplir las obligaciones de la aplicación. |

### 11.2. Controles implementados por SecureRequest

Como parte de las responsabilidades asumidas por el equipo de desarrollo, se implementaron los siguientes controles:

- Análisis estático mediante SonarQube Cloud.
- Detección de secretos mediante Gitleaks.
- Auditoría de dependencias mediante pip-audit.
- Análisis de imágenes Docker mediante Trivy.
- Ejecución del contenedor con un usuario sin privilegios de administrador.
- Restricción del acceso externo a PostgreSQL.
- Gestión segura de secretos en GitHub Actions y Render.
- Despliegue automatizado mediante la API REST de Render.
- Referencias inmutables de imágenes mediante digest SHA-256.
- Protección de comunicaciones mediante HTTPS y TLS.
- Cabeceras de seguridad HTTP y cookies seguras.
- Control de acceso basado en roles.
- Monitoreo automatizado de disponibilidad y seguridad.
- Simulación y documentación de incidentes de seguridad.

### 11.3. Consideraciones del modelo

El uso de servicios administrados no elimina las responsabilidades de seguridad del equipo de desarrollo. La protección de la aplicación, sus usuarios, sus credenciales y los datos procesados continúa siendo responsabilidad de SecureRequest.

Las capacidades de disponibilidad, respaldo y recuperación dependen del plan contratado en Render. No se presupone la existencia de garantías de alta disponibilidad ni de mecanismos de recuperación que no hayan sido verificados.

La restricción explícita del entorno production de GitHub a la rama main permanece pendiente de configuración por parte de un administrador del repositorio. Actualmente, el workflow limita la publicación y el despliegue a eventos push sobre main.

Este modelo permite delimitar las responsabilidades de ambas partes y fortalecer la gestión de riesgos asociados al despliegue de SecureRequest en la nube.

## 12. Limitaciones y riesgos residuales

A pesar de los controles implementados, se identifican las siguientes limitaciones:

| Riesgo o limitación | Impacto potencial | Recomendación |
|---|---|---|
| Uso del plan gratuito de Render | Suspensión por inactividad y tiempos de inicio elevados. | Utilizar un plan adecuado para cargas productivas. |
| Expiración de PostgreSQL gratuito | Pérdida de disponibilidad y posible pérdida de información. | Migrar a un servicio persistente y establecer respaldos. |
| Vulnerabilidades sin corrección disponible | Exposición a vulnerabilidades excluidas por la configuración de Trivy. | Revisar periódicamente los riesgos y aplicar controles compensatorios. |
| Ausencia de alta disponibilidad | Interrupción del servicio ante fallos de infraestructura. | Implementar redundancia según los requisitos del sistema. |
| Registro público de imágenes | Exposición de componentes distribuidos dentro de la imagen. | Evaluar un registro privado según la sensibilidad del software. |
| Etiquetas de imágenes modificables | Riesgo de sustitución del artefacto asociado a una etiqueta. | Utilizar referencias por digest y mecanismos de firma de imágenes. |
| Recuperación ante desastres no validada | Incertidumbre sobre los tiempos efectivos de recuperación. | Ejecutar pruebas de respaldo y restauración. |
| Validación de despliegue posterior al pipeline | Una solicitud exitosa al Deploy Hook no garantiza disponibilidad inmediata. | Incorporar verificaciones automáticas posteriores al despliegue. |

La instancia gratuita de PostgreSQL presenta una fecha de expiración indicada por Render para el 20 de enero de 2027. Esta condición debe considerarse para garantizar la continuidad del entorno académico.

## 13. Conclusiones

La implementación del Check 6 permitió establecer un proceso de despliegue automatizado que integra controles de seguridad desde la construcción del software hasta su ejecución en un entorno accesible mediante HTTPS.

La integración de GitHub Actions, SonarCloud, Gitleaks, pip-audit, Docker, Trivy, GHCR y Render fortalece la seguridad de la cadena de suministro y mejora la trazabilidad de los artefactos desplegados.

La gestión externa de secretos, el aislamiento de PostgreSQL y la configuración de cabeceras HTTP contribuyen a reducir la superficie de ataque de SecureRequest.

Las verificaciones realizadas demostraron la disponibilidad de la aplicación, el funcionamiento del despliegue automatizado y la aplicación de los controles de seguridad documentados.

Finalmente, se reconoce que la seguridad constituye un proceso continuo. Los riesgos residuales identificados requieren actividades periódicas de monitoreo, actualización de componentes, gestión de vulnerabilidades y respuesta a incidentes, las cuales se desarrollan en el Check 7.

## 14. Referencias técnicas

- OWASP Application Security Verification Standard (ASVS): https://owasp.org/www-project-application-security-verification-standard/
- NIST Secure Software Development Framework (SSDF): https://csrc.nist.gov/pubs/sp/800/218/final
- GitHub Actions: https://docs.github.com/en/actions
- Docker: https://docs.docker.com/
- Trivy: https://trivy.dev/
- Render: https://render.com/docs
- SPDX: https://spdx.dev/
- PostgreSQL: https://www.postgresql.org/docs/
