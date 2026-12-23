# Informe final — SecureRequest

**Proyecto Integrador · Aplicaciones Seguras — Universidad Tecnológica de Panamá**
Equipo: Jeremy Sánchez · Melly Santo · Lucía Tapia · Ricardo Rosales · Diciembre 2026

- **Aplicación en producción:** https://securerequest.onrender.com
- **Repositorio:** https://github.com/mellys17/SecureRequest

Este documento resume el proyecto completo. Cada check cuenta con su documentación detallada en la carpeta [`docs/`](.).

---

## 1. Resumen de la aplicación

SecureRequest es una aplicación web interna para registrar y resolver **solicitudes de cambios de software**. Los trabajadores crean y consultan sus solicitudes, y un administrador las aprueba o rechaza dejando una observación. Todas las acciones y decisiones quedan registradas.

- **Roles:** *trabajador* (crea y consulta sus solicitudes) y *administrador* (revisa, aprueba o rechaza con observación). Los permisos se validan siempre en el servidor.
- **Datos que merecen protección:** cuentas y roles, hashes de contraseña, sesiones, solicitudes y decisiones.
- **Tecnologías:** Python + Flask · SQLAlchemy + PostgreSQL · Argon2id · Docker · Gunicorn · despliegue en Render.

El proyecto aplicó un enfoque **DevSecOps**: la seguridad se incorporó en cada etapa del ciclo de vida, desde el diseño hasta la operación, y no como un añadido al final.

| Check | Tema | Documento |
|---|---|---|
| 1 | Modelo de amenazas (activos, DFD, STRIDE) | [`01-modelo-de-amenazas.md`](01-modelo-de-amenazas.md) |
| 2 | Análisis de vulnerabilidades (OWASP, CWE, CVSS) | [`02-analisis-de-vulnerabilidades.md`](02-analisis-de-vulnerabilidades.md) |
| 3 | Desarrollo seguro (controles y verificación) | [`03-controles.md`](03-controles.md) |
| 4 | Análisis estático SAST (SonarQube) | [`04-sast.md`](04-sast.md) |
| 5 | Pipeline CI/CD seguro | [`05-ci-cd-seguro.md`](05-%20CI-CD%20seguro.md) |
| 6 | Despliegue seguro en la nube | [`06-nube.md`](06-nube.md) |
| 7 | Monitoreo y respuesta a incidentes | [`07-incidente.md`](07-incidente.md) |

El uso de inteligencia artificial durante el desarrollo se documenta en [`USO_DE_IA.md`](../USO_DE_IA.md).

---

## 2. Decisiones de seguridad más importantes

**Diseño y análisis de riesgo**

- Se elaboró un **modelo de amenazas STRIDE** (11 activos, un DFD con 3 fronteras de confianza y 12 amenazas, al menos una por categoría). Las mitigaciones de esa matriz se convirtieron en la lista de controles a implementar.
- Se revisaron las diez categorías del **OWASP Top 10:2025** y se documentaron **8 hallazgos** con su CWE y vector **CVSS v4.0**. La prioridad no siguió solo el puntaje: por tratarse de un repositorio público, se atendieron primero los secretos, luego la autenticación y las sesiones, y después el control de acceso y la inyección.

**Construcción segura (controles en la aplicación)**

- **Contraseñas con Argon2id** y verificación en el inicio de sesión.
- **Sesiones gestionadas en el servidor**, con cookie `HttpOnly`/`SameSite`/`Secure`, expiración e invalidación al cerrar sesión.
- **Control de acceso por rol y por objeto (RBAC)**, que evita el acceso a solicitudes ajenas (IDOR) al manipular el identificador en la URL.
- **Protección CSRF global** (Flask-WTF) y **limitación de intentos** en el login (5 por minuto por cuenta y origen).
- **Validación de entradas y ORM parametrizado** (SQLAlchemy), sin construir sentencias SQL manualmente.
- **Mensajes de error genéricos y `debug` desactivado**; secretos fuera del código, en variables de entorno.
- Verificación con **25 pruebas automatizadas (100 % exitosas, 91 % de cobertura)** y una tabla que enlaza cada control con las líneas exactas del código.

**Cadena de suministro y pipeline**

- **Pipeline CI/CD que bloquea**: análisis estático con SonarQube Cloud (**Quality Gate aprobado**, 100 % de *Security Hotspots* revisados), detección de secretos con **Gitleaks**, auditoría de dependencias con **pip-audit**/Dependabot y escaneo de la imagen con **Trivy** (severidad HIGH/CRITICAL).
- **Rama `main` protegida** con *ruleset* y CODEOWNERS: todo cambio entra por **Pull Request**, revisado y aprobado por **otro integrante**.
- Imagen publicada en **GHCR** con trazabilidad por **SHA del commit** y generación de un **SBOM** en formato SPDX.

**Despliegue y operación**

- Producción accesible **solo por HTTPS** (con HSTS), **`debug` desactivado** y **cabeceras de seguridad** (CSP `default-src 'none'`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control`).
- **PostgreSQL aislado**: se eliminó la regla `0.0.0.0/0` y la aplicación se conecta por la **red interna** (`DATABASE_URL`).
- **Gestión de secretos** mediante los mecanismos de GitHub Actions y Render, nunca en el código.
- Se documentó la **matriz de responsabilidad compartida** entre Render (infraestructura, sistema operativo, red, motor PostgreSQL y terminación TLS) y el equipo (código, imagen, cabeceras, datos, identidades, secretos y monitoreo).
- **Monitoreo continuo** cada 6 horas (disponibilidad vía `/health`, cabeceras y reescaneo de la imagen con Trivy), con alertas por correo, y un procedimiento de **respuesta a incidentes** validado con tres simulaciones controladas (INC-001 a INC-003).

---

## 3. Riesgos abiertos y cómo atenderlos

La seguridad es un proceso continuo. Se reconocen los siguientes riesgos residuales, con la mejora propuesta para cada uno:

| Riesgo o limitación | Impacto | Cómo atenderlo |
|---|---|---|
| Uso del plan gratuito de Render | Suspensión por inactividad y arranques lentos | Migrar a un plan adecuado para cargas productivas |
| PostgreSQL gratuito (expira el **20 de enero de 2027**) | Pérdida de disponibilidad y de datos | Migrar a un servicio persistente y establecer respaldos |
| Vulnerabilidades sin corrección disponible (excluidas por `--ignore-unfixed` en Trivy) | Exposición no visible en el análisis | Revisión periódica de riesgos y controles compensatorios |
| Ausencia de alta disponibilidad | Interrupción ante fallos de infraestructura | Implementar redundancia según los requisitos |
| Registro público de imágenes en GHCR | Exposición de los componentes distribuidos | Evaluar un registro privado según la sensibilidad |
| Etiquetas de imagen modificables | Riesgo de sustitución del artefacto | Referencias por **digest** y firma de imágenes |
| Monitoreo cada 6 horas | Detección tardía entre ejecuciones | Mayor frecuencia o un monitor externo |
| Alertas individuales por correo | Posible falta de cobertura del aviso | Canal grupal con escalamiento |
| Recuperación ante desastres no validada | Incertidumbre sobre los tiempos de recuperación | Ejecutar pruebas de respaldo y restauración |
| Restricción del entorno *production* a `main` pendiente de un administrador | Publicación o despliegue desde un origen no previsto | Configurar la restricción en el repositorio |

---

## 4. Lecciones aprendidas del uso de IA

- **Para qué se usó.** La IA apoyó la implementación de controles (Argon2id, sesiones, CSRF, limitación de intentos), la redacción de pruebas automatizadas y la documentación de los checks.
- **Qué se verificó.** Se confirmó que cada paquete sugerido **existe y es el oficial**, para evitar la instalación de dependencias inventadas o maliciosas (*slopsquatting*). Todo el código generado pasó por el **mismo SAST, el pipeline y la revisión por Pull Request** que el resto del proyecto.
- **Qué hubo que corregir.** Faltaban dependencias necesarias para el entorno de producción (Flask-WTF, WTForms, Flask-SQLAlchemy, SQLAlchemy, argon2-cffi, psycopg, Gunicorn), hubo ajustes de configuración (clave secreta y conexión a PostgreSQL) y se cambió el almacenamiento de sesiones para gestionarlas **en el servidor**, no solo en una cookie firmada.
- **Responsabilidad del equipo.** La IA aceleró el trabajo, pero **cada integrante responde por el código**: las decisiones de seguridad, su verificación y su documentación son del equipo. El detalle se encuentra en `USO_DE_IA.md`.

---

## 5. Conclusión

SecureRequest se llevó por el ciclo completo de desarrollo seguro: del modelo de amenazas al monitoreo en producción. Se implementaron y verificaron controles en la aplicación, se automatizó un pipeline que **bloquea** los cambios inseguros, se desplegó con HTTPS y aislamiento de la base de datos, y se estableció un proceso de monitoreo y respuesta a incidentes. Los riesgos residuales identificados son, en su mayoría, propios del entorno académico gratuito y cuentan con una ruta de mejora definida. El resultado es una aplicación funcional cuya seguridad está documentada, es trazable y puede mantenerse en el tiempo.
