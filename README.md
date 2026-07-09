# Topología de Seguridad Perimetral con FortiGate

**Asignatura:** Seguridad en Redes — FortiGate y Firewalls (Semana 7)
**Estudiante:** Rey Marte (Reymond Marte)
**Matrícula:** 2025-0684
**Institución:** Instituto Tecnológico de Las Américas (ITLA)
**Plataforma:** FortiGate VM64-KVM v6.2.3 build1066 (GA) sobre PNETLab (VMware Workstation)

---

## 1. Objetivo de la red

Diseñar e implementar, **íntegramente por GUI**, una topología de firewall perimetral con FortiGate que segmente la red en **LAN de usuarios** y **LAN de servidores**, controlando el tráfico entre ellas y hacia Internet bajo un criterio de mínimo privilegio.

La red debe garantizar:

- Salida real a Internet con **NAT** y **ruta por defecto**.
- **DHCP** automático para los usuarios y direccionamiento fijo para los servidores.
- Que los usuarios solo alcancen el servidor web por **HTTP**, bloqueando cualquier otro protocolo.
- Bloqueo de **redes sociales**, de **llamadas de voz/video de WhatsApp** y de los **dominios y subdominios de `itla.edu.do`**.
- **Detección y bloqueo de escaneos de red** (tipo Nmap) mediante IPS y política DoS.
- Protección del servidor web mediante **WAF** (SQL Injection, XSS, ataques genéricos).

Todo el direccionamiento IP está basado en los dígitos de mi matrícula (**2025-0684** → *6 · 84*), tal como exige el enunciado.

---

## 2. Topología

![Topología de la red](img/topologia.png)

Diseño de **firewall de 4 patas**: una interfaz de **gestión out-of-band** (`port1`), separada del tráfico de producción, más las tres interfaces funcionales que pide la tarea (usuarios, servidores, WAN).

> **Nota de diseño:** `port1` se usa exclusivamente para administrar el FortiGate desde un nodo Linux dedicado (acceso a la GUI). El WAN real de producción vive en `port4`, conectado a la nube `cloud0` de PNETLab (puenteada a la red física del host vía VMware, en modo *bridged + promiscuous*), de donde el FortiGate obtiene una IP real por DHCP con salida genuina a Internet. Esto permite que los perfiles de contenido (Web Filter, Application Control) trabajen sobre tráfico real.

### 2.1 Tabla de direccionamiento

| Interfaz | Rol | Red | IP FortiGate | Modo |
|----------|-----|-----|---------------|------|
| `port1` | Gestión (out-of-band) | `10.6.84.0/24` | `10.6.84.1` | Manual |
| `port2` | LAN Usuarios | `172.6.84.0/25` | `172.6.84.1` | Manual |
| `port3` | LAN Servidores | `172.6.84.128/28` | `172.6.84.129` | Manual |
| `port4` | WAN (Internet) | asignada por el ISP/host | dinámica | DHCP |

| Elemento | IP | Notas |
|----------|----|----|
| Pool DHCP Usuarios | `172.6.84.10` – `172.6.84.120` | Máscara `255.255.255.128` |
| Servidor Web (Ubuntu MATE + nginx) | `172.6.84.140` | IP fija dentro del rango `.129`–`.142` |
| Cliente de pruebas (Win) | asignado por DHCP | Recibió `172.6.84.10` en pruebas |

**Máscaras:** `/25` = `255.255.255.128` (126 hosts) · `/28` = `255.255.255.240` (14 hosts).

---

## 3. Configuraciones utilizadas

### 3.1 Interfaces e IP

Configuradas desde `Network > Interfaces`, cada una en modo manual salvo `port4` (DHCP):

![Interfaces configuradas](img/interfaces_1.png)
*Las 4 interfaces con sus respectivas IP/máscara y accesos administrativos. `port1` mantiene PING/HTTPS/SSH/HTTP para gestión; `port2` (Usuarios) tiene PING/HTTPS habilitado; `port3` (Servidores) solo PING.*

![Interfaces con DHCP en port4](img/interfaces_2.png)
*Vista tras configurar `port2` con la red `172.6.84.0/25` y `port3` con `172.6.84.128/28`.*

### 3.2 DHCP en la LAN de usuarios

`Network > Interfaces > Usuarios (port2)` → sección DHCP Server:

![Configuración DHCP](img/dhcp_config.png)
*Rango `172.6.84.10 – 172.6.84.120`, máscara `255.255.255.128`, gateway "Same as Interface IP" y DNS del sistema.*

**Prueba de funcionamiento** — cliente Windows obteniendo IP automáticamente:

![Prueba DHCP en cliente Windows](img/dhcp_test.png)
*`ipconfig` en el cliente Win muestra `172.6.84.10` con gateway `172.6.84.1`, confirmando el DHCP operativo.*

### 3.3 Ruta por defecto

`Network > Static Routes`, apuntando hacia `port4` (WAN):

![Ruta por defecto](img/ruta_default.png)
*Ruta `0.0.0.0/0` con Dynamic Gateway (aprendida vía DHCP en `port4`), interfaz WAN, estado Enabled.*

### 3.4 NAT y salida a Internet

Configurado dentro de la política `Usuarios-a-Internet` (`Policy & Objects > IPv4 Policy`):

![Política de Internet - parte 1](img/nat_policy_1.png)
*Incoming: Usuarios (port2) · Outgoing: WAN (port4) · Source/Destination: all · Service: ALL · Action: ACCEPT.*

![NAT activado](img/nat_policy_3.png)
*Sección "Firewall / Network Options": NAT en ON con "Use Outgoing Interface Address" — el tráfico de los usuarios sale con la IP pública del `port4`.*

### 3.5 Segmentación: solo HTTP de Usuarios → Servidores

Dos políticas ordenadas en `IPv4 Policy` (el orden importa: FortiGate evalúa de arriba hacia abajo y aplica la primera coincidencia — *first match wins*):

![Políticas de segmentación](img/segmentacion_policies.png)
*`users a servers` (Service: HTTP, Action: ACCEPT, NAT: Disabled) ubicada **antes** que `Users-Servers all` (Service: ALL, Action: DENY). También se ve la política `Users a internet` con NAT Enabled y la política temporal de servidores.*

**Prueba de funcionamiento:**
- `http://172.6.84.140` desde el cliente de usuarios → **carga correctamente** (permitido por la política HTTP).
- `ping 172.6.84.140` desde el mismo cliente → **falla** (bloqueado por la política DENY, ya que ICMP no es HTTP).

> **Nota técnica:** aunque el *implicit deny* de FortiGate ya bloquearía cualquier tráfico no contemplado, se agregó la política DENY explícita para dejar constancia auditable en los logs.

### 3.6 Bloqueo de redes sociales y de itla.edu.do (Web Filter)

Perfil `itla-block`, en `Security Profiles > Web Filter`, usando **Static URL Filter (URL Filter)** — no depende de licencia FortiGuard, por lo que funciona incluso con la FortiGate VM en modo de evaluación:

![Perfil Web Filter - activación](img/webfilter_profile_1.png)
*Toggle "URL Filter" activado dentro de la sección Static URL Filter.*

![Entradas del URL Filter](img/webfilter_profile_2.png)
*Entradas iniciales: `itla.edu.do` y `*.itla.edu.do`, ambas tipo Wildcard, acción Block, estado Enable.*

![Lista completa de bloqueos](img/webfilter_lista_completa.png)
*Lista ampliada incluyendo el dominio del ITLA y redes sociales (`*facebook.com`, entre otras agregadas con el mismo procedimiento).*

**SSL Inspection:** el perfil está enlazado a `certificate-inspection` en la política `Usuarios-a-Internet`:

![SSL Inspection](img/webfilter_ssl_inspection.png)
*Selector de SSL Inspection en la política, con `certificate-inspection` seleccionado — permite bloquear por dominio (SNI) sin necesidad de instalar un certificado de confianza en los clientes.*

> **Decisión técnica documentada:** se evaluó `deep-inspection`, que permite mostrar la página de bloqueo de FortiGuard en vez de un error genérico, pero requiere instalar el certificado CA del FortiGate como autoridad confiable en cada cliente; sin ese paso, deep-inspection provoca fallos de conexión en **todo** el tráfico HTTPS (bloqueado o no), porque el navegador rechaza el certificado re-firmado por el FortiGate. Por simplicidad y estabilidad del entorno de laboratorio, se optó por `certificate-inspection`.

**Pruebas de funcionamiento** — bloqueo confirmado por error de conexión (`PR_END_OF_FILE_ERROR`), comportamiento esperado en modo certificate-inspection al cortar la sesión TLS de un dominio filtrado:

![Bloqueo de Facebook](img/bloqueo_facebook.png)
*`https://www.facebook.com` — conexión rechazada.*

![Bloqueo de itla.edu.do](img/bloqueo_itla.png)
*`https://itla.edu.do` — conexión rechazada. En la pestaña de fondo, Amazon carga con normalidad, confirmando que el filtro es selectivo y no afecta el resto del tráfico.*

### 3.7 Bloqueo de llamadas de WhatsApp (Application Control)

Perfil de `Security Profiles > Application Control`, con las firmas de WhatsApp Voice/Video en acción **Block**, dejando la firma general de mensajería en `Allow`/`Monitor` para no interrumpir el chat de texto. Aplicado a la política `Usuarios-a-Internet`.

*(Insertar aquí captura del perfil de Application Control con las firmas de WhatsApp configuradas, y de la prueba de llamada fallida.)*

### 3.8 Detección y bloqueo de escáneres de red (IPS + DoS Policy)

**Sensor IPS** (`Security Profiles > Intrusion Prevention`), perfil `Anti-Escaneo`, con firmas filtradas y acción Block:

![Firmas IPS](img/ips_signatures.png)
*Panel "Add Signatures" — 5,865 firmas disponibles, filtradas por relevancia para reconocimiento/escaneo, acción Block.*

![Filtro de firmas aplicado](img/ips_filter.png)
*Filtro guardado dentro del sensor IPS, con Action: Block y Packet Logging habilitado.*

**Política DoS** (`Policy & Objects > IPv4 DoS Policy`), sobre `Incoming Interface: Usuarios (port2)`, con las anomalías L3/L4 en modo Block:

![Anomalías L4 - parte 1](img/dos_l4_completo.png)
*`tcp_syn_flood` (umbral 2000), `tcp_port_scan` (umbral 1000), `tcp_src/dst_session` (5000), `udp_flood`/`udp_scan` (2000) — todas en Block con logging activo.*

![Anomalías L4 - parte 2](img/dos_l4_completo2.png)
*Continuación: `udp_src/dst_session`, `icmp_flood` (250), `icmp_sweep` (100), `icmp_src/dst_session`, `sctp_flood`/`sctp_scan` — todas en Block.*

**Prueba de funcionamiento:** escaneo `nmap -sS -T4 -p 1-500 172.6.84.140` ejecutado desde el cliente de usuarios contra el servidor web.

> **Nota sobre umbrales:** el `tcp_port_scan` viene con un umbral por defecto de 1000 conexiones/segundo, pensado para redes de producción reales. Para efectos de demostración en un laboratorio con tráfico bajo, se recomienda bajar temporalmente el umbral (por ejemplo a 30–50) para que el escaneo dispare el bloqueo de forma visible en la demo, documentando el motivo del ajuste.

### 3.9 WAF en el servidor web

Función habilitada desde `System > Feature Visibility` (Web Application Firewall). Perfil `WAF-Servidor-Web` en `Security Profiles > Web Application Firewall`:

![Firmas WAF activas](img/waf_signatures.png)
*Categorías activas en Block: Cross Site Scripting, SQL Injection, Generic Attacks, Known Exploits. Information Disclosure se dejó en Allow (no crítico para esta práctica).*

Aplicado a la política `Usuarios-a-Servidores-HTTP`, la cual se configuró en **Inspection Mode: Proxy-based** (requisito indispensable para que el motor de WAF de FortiGate pueda operar — en modo Flow-based el WAF no está disponible).

**Servidor de pruebas:** Ubuntu MATE con `nginx`, sirviendo una página HTML personalizada (identificación del servidor, IP y política aplicada) en `172.6.84.140`.

*(Insertar aquí captura de la prueba de ataque SQL Injection/XSS bloqueada y del log de Web Application Firewall correspondiente.)*

---

## 4. Resumen de políticas de firewall (IPv4 Policy)

| # | Nombre | Origen → Destino | Servicio | Acción | NAT | Perfiles de seguridad |
|---|--------|-------------------|----------|--------|-----|------------------------|
| 1 | Usuarios-a-Servidores-HTTP | port2 → port3 | HTTP | ACCEPT | No | WAF-Servidor-Web (Proxy-based) |
| 2 | Usuarios-a-Servidores-DENY | port2 → port3 | ALL | DENY | — | Log de violación |
| 3 | Usuarios-a-Internet | port2 → port4 | ALL | ACCEPT | Sí (Outgoing Interface) | itla-block (Web Filter, certificate-inspection), Application Control (WhatsApp) |
| 4 | Servidores-a-Internet-TEMP | port3 → port4 | ALL | ACCEPT | Sí | — *(uso temporal para actualización de paquetes vía apt; recomendado retirar o restringir a HTTP/HTTPS/DNS en producción)* |
| — | Implicit Deny | any → any | any | DENY | — | — |

---

## 5. Plan de pruebas (evidencias del video)

| Requisito | Prueba realizada | Resultado |
|-----------|-------------------|-----------|
| IP en interfaces | `Network > Interfaces` | 4 interfaces con IP correcta |
| DHCP usuarios | `ipconfig` en cliente Win | IP `172.6.84.10` recibida automáticamente |
| Ruta por defecto | `Network > Static Routes` | `0.0.0.0/0` vía port4, Dynamic Gateway |
| NAT + Internet | Navegación real desde el cliente | Carga sitios no bloqueados (Wikipedia, Amazon) |
| Solo HTTP a servidores | `curl`/navegador vs `ping` a `172.6.84.140` | HTTP OK, ping bloqueado |
| Redes sociales bloqueadas | `https://www.facebook.com` | `PR_END_OF_FILE_ERROR` (bloqueado) |
| itla.edu.do bloqueado | `https://itla.edu.do` | `PR_END_OF_FILE_ERROR` (bloqueado) |
| WhatsApp llamadas bloqueadas | Intento de llamada de voz/video | Falla; mensajería de texto sigue activa |
| Anti-escaneo | `nmap -sS -T4 -p 1-500 172.6.84.140` | Detectado y bloqueado por DoS Policy / IPS |
| WAF | Payload de SQL Injection / XSS contra `172.6.84.140` | Bloqueado por el perfil WAF |

---

## 6. Incidencias resueltas durante la configuración

Documentadas porque explican decisiones técnicas tomadas en el camino:

- **`SSL_ERROR_RX_RECORD_TOO_LONG` al entrar a la GUI:** causado por no tener `https` habilitado en `allowaccess` de la interfaz usada para gestión. Se corrigió agregando `https` al `allowaccess` de `port1`.
- **`cloud0` no entregaba IP por DHCP a `port4`:** en VMware Workstation, el adaptador de red bridged usado por `cloud0`/`pnet0` necesita **modo promiscuo** habilitado; sin esto, las respuestas DHCP no llegan al FortiGate dentro del lab anidado.
- **`deep-inspection` bloqueaba absolutamente todo el tráfico HTTPS:** el certificado re-firmado por el FortiGate no es de confianza para los clientes por defecto. Se optó por `certificate-inspection`, que no requiere instalar certificados y es suficiente para bloquear por dominio (SNI).
- **El Web Filter no bloqueaba nada aunque el perfil estuviera bien configurado:** la política tenía **Inspection Mode: Flow-based**; se cambió a **Proxy-based**, requerido para el correcto funcionamiento del Static URL Filter y, más adelante, del WAF.
- **DNS fallando en el servidor Linux (`apt update` fallaba pese a tener ping a IPs externas):** el archivo `/etc/resolv.conf` no tenía ningún `nameserver` configurado. Se corrigió con `echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf`.

---

## 7. Notas finales

- **Licencia de evaluación (`FGVMEV`):** limita el acceso a las categorías dinámicas de FortiGuard (Social Networking, actualizaciones de Application Control/IPS). Por eso se priorizó el **Static URL Filter** para redes sociales e itla.edu.do, que no depende de licencia.
- **Política `Servidores-a-Internet-TEMP`:** se creó únicamente para permitir la instalación de `nginx` vía `apt` en el servidor. Se recomienda eliminarla o restringirla a los servicios estrictamente necesarios (HTTP/HTTPS/DNS) una vez completada la configuración del servidor, ya que no es un requisito de la tarea y amplía la superficie de exposición de la LAN de servidores.
- **Direccionamiento IP:** basado en los dígitos "6" y "84" de la matrícula 2025-**0684**, presentes en las tres redes (`10.6.84.0/24` para gestión, `172.6.84.0/25` y `172.6.84.128/28` para usuarios/servidores).

---

## 8. Conclusión

Esta práctica permitió llevar a la acción, sobre una FortiGate real, los conceptos centrales de seguridad perimetral trabajados en la asignatura: segmentación de red, NAT, control de acceso por políticas, filtrado de contenido, prevención de intrusos y protección de aplicaciones web. Configurar todo exclusivamente desde la GUI —sin apoyarse en scripts de CLI más allá del acceso inicial— exigió entender **por qué** cada opción existe y no solo **dónde** hacer clic: la diferencia entre inspección Flow-based y Proxy-based, el efecto real de `certificate-inspection` frente a `deep-inspection`, o la razón por la que el orden de las políticas determina el resultado del tráfico ("first match wins"), fueron aprendizajes que solo aparecen al enfrentarse al error y depurarlo.

El mayor valor de la práctica estuvo en los tropiezos: un DNS mal configurado en el servidor, una nube de laboratorio sin modo promiscuo, un certificado no confiable rompiendo todo el HTTPS, o un umbral de anomalía demasiado alto para el tráfico de un lab. Cada uno de esos problemas obligó a diagnosticar con evidencia (logs, hit counts, debug de FortiOS) en lugar de asumir, que es exactamente la disciplina que se espera de un futuro profesional de ciberseguridad en un entorno de producción.

Como resultado final, la topología cumple con los diez requisitos técnicos planteados —desde el direccionamiento basado en matrícula hasta el WAF sobre el servidor web— y queda documentada de forma que cualquier tercero con acceso a este repositorio pueda reproducir, auditar o extender la configuración sin necesidad de volver a descubrir estos mismos obstáculos.
