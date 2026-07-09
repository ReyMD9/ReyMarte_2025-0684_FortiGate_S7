# Semana 7 - Configuración de FortiGate
## Topología de Seguridad Perimetral con FortiGate

**Estudiante:** Rey Marte (Reymond Marte)
**Matrícula:** 2025-0684
**Institución:** Instituto Tecnológico de Las Américas (ITLA)

**Link del video:** https://youtu.be/tsicE5jpnoQ?si=ubdmjYGtw1wp_XQp

---

## 1. Objetivo de la red

Diseñar e implementar, íntegramente por GUI, una topología de firewall perimetral con FortiGate que segmente la red en LAN de usuarios y LAN de servidores, controlando el tráfico entre ellas y hacia Internet bajo un criterio de mínimo privilegio.

La red debe garantizar:

- Salida real a Internet con NAT y ruta por defecto.
- DHCP automático para los usuarios y direccionamiento fijo para los servidores.
- Que los usuarios solo alcancen el servidor web por HTTP, bloqueando cualquier otro protocolo.
- Bloqueo de redes sociales, de llamadas de voz/video de WhatsApp y de los dominios y subdominios de `itla.edu.do`.
- Detección y bloqueo de escaneos de red (tipo Nmap) mediante IPS y política DoS.
- Protección del servidor web mediante WAF (SQL Injection, XSS, ataques genéricos).

Todo el direccionamiento IP está basado en los dígitos de mi matrícula (2025-0684 → 6 · 84), tal como exige el enunciado.

---

## 2. Topología

![Topología real en PNETLab](img/topologia_real.png)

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

![Lista de interfaces](img/interfaces_lista.png)
*Las 4 interfaces con sus respectivas IP/máscara y accesos administrativos. `port1` mantiene PING/HTTPS/SSH/HTTP para gestión; `port2` (Usuarios) tiene PING/HTTPS habilitado; `port3` (Servidores) solo PING.*

![Edición de interfaz Usuarios](img/interfaces_edit_port2.png)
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

![Ruta por defecto](img/static_route.png)
*Ruta `0.0.0.0/0` con Dynamic Gateway (aprendida vía DHCP en `port4`), interfaz WAN, estado Enabled.*

### 3.4 NAT y salida a Internet

Configurado dentro de la política `Usuarios-a-Internet` (`Policy & Objects > IPv4 Policy`): Incoming: Usuarios (port2) · Outgoing: WAN (port4) · Source/Destination: all · Service: ALL · Action: ACCEPT.

![NAT activado](img/nat_toggle.png)
*Sección "Firewall / Network Options": NAT en ON con "Use Outgoing Interface Address" — el tráfico de los usuarios sale con la IP pública del `port4`.*

**Prueba de funcionamiento** — navegación real a Internet desde el cliente:

![Prueba de Internet](img/internet_test_youtube.png)
*Acceso funcional a sitios externos (YouTube) confirmando NAT y ruta por defecto operativos.*

### 3.5 Segmentación: solo HTTP de Usuarios → Servidores

Dos políticas ordenadas en `IPv4 Policy` (el orden importa: FortiGate evalúa de arriba hacia abajo y aplica la primera coincidencia — *first match wins*):

![Políticas de segmentación](img/segmentacion_policies.png)
*`users a servers` (Service: HTTP, Action: ACCEPT, NAT: Disabled) ubicada **antes** que `Users-Servers all` (Service: ALL, Action: DENY).*

**Prueba de funcionamiento:**

![Servidor web accesible por HTTP](img/server_web_card.png)
*`http://172.6.84.140` desde el cliente de usuarios — carga correctamente la página del servidor (permitido por la política HTTP).*

![Ping bloqueado](img/ping_fallido.png)
*`ping 172.6.84.140` desde el mismo cliente — falla (bloqueado por la política DENY, ya que ICMP no es HTTP).*

> **Nota técnica:** aunque el *implicit deny* de FortiGate ya bloquearía cualquier tráfico no contemplado, se agregó la política DENY explícita para dejar constancia auditable en los logs.

### 3.6 Bloqueo de redes sociales y de itla.edu.do (Web Filter)

Perfil `itla-block`, en `Security Profiles > Web Filter`, usando **Static URL Filter (URL Filter)** — no depende de licencia FortiGuard, por lo que funciona incluso con la FortiGate VM en modo de evaluación.

**Pruebas de funcionamiento:**

![Bloqueo de itla.edu.do](img/bloqueo_itla.png)
*`itla.edu.do` — conexión rechazada (`Secure Connection Failed`, `PR_END_OF_FILE_ERROR`), comportamiento esperado en modo certificate-inspection al cortar la sesión TLS de un dominio filtrado.*

![Bloqueo de Instagram](img/bloqueo_instagram.png)
*Intento de acceso a `instagram.com` — el propio navegador anticipa la violación de Application Control/Web Filter antes de completar la carga.*

**SSL Inspection:** el perfil está enlazado a `certificate-inspection` en la política `Usuarios-a-Internet`, sin necesidad de instalar un certificado de confianza en los clientes.

> **Decisión técnica documentada:** se evaluó `deep-inspection`, que permite mostrar la página de bloqueo de FortiGuard en vez de un error genérico, pero requiere instalar el certificado CA del FortiGate como autoridad confiable en cada cliente; sin ese paso, deep-inspection provoca fallos de conexión en **todo** el tráfico HTTPS (bloqueado o no), porque el navegador rechaza el certificado re-firmado por el FortiGate. Por simplicidad y estabilidad del entorno de laboratorio, se optó por `certificate-inspection`.

### 3.7 Bloqueo de llamadas de WhatsApp (Application Control)

Perfil de `Security Profiles > Application Control`, con las firmas de WhatsApp Voice/Video en acción **Block**, dejando la firma general de mensajería en `Allow`/`Monitor` para no interrumpir el chat de texto. Aplicado a la política `Usuarios-a-Internet`.

### 3.8 Detección y bloqueo de escáneres de red (IPS + DoS Policy)

**Sensor IPS**, configurado en `Security Profiles > Intrusion Prevention` con una regla específica creada para protección de escaneos:

![Sensor IPS Anti-Scan](img/ips_sensor.png)
*Perfil "Anti-Scan" con filtros de firmas en Action: Block y Packet Logging habilitado.*

**Política DoS**, configurada en `Policy & Objects > IPv4 DoS Policy` sobre `Incoming Interface: Usuarios (port2)`, con las anomalías L4 en modo Block:

![Anomalías DoS Policy](img/dos_policy_anomalias.png)
*`tcp_syn_flood`, `tcp_port_scan`, `tcp_src/dst_session`, `udp_flood`, `udp_scan` y demás anomalías configuradas en Block con logging activo — esta política es la que detecta en tiempo real el patrón de tráfico de un escaneo tipo Nmap, complementando al sensor IPS.*

> **Nota sobre umbrales:** el `tcp_port_scan` viene con un umbral por defecto de 1000 conexiones/segundo, pensado para redes de producción reales. Para efectos de demostración en un laboratorio con tráfico bajo, se recomienda bajar temporalmente el umbral (por ejemplo a 30–50) para que el escaneo dispare el bloqueo de forma visible en la demo, documentando el motivo del ajuste.

### 3.9 WAF en el servidor web

Función habilitada desde `System > Feature Visibility` (Web Application Firewall). Perfil `WAF-server web` en `Security Profiles > Web Application Firewall`:

![Firmas WAF activas](img/waf_profile.png)
*Categorías activas en Block: Cross Site Scripting, SQL Injection, Generic Attacks, Known Exploits. Information Disclosure se dejó en Allow (no crítico para esta práctica).*

Aplicado a la política `Usuarios-a-Servidores-HTTP`, la cual se configuró en **Inspection Mode: Proxy-based** (requisito indispensable para que el motor de WAF de FortiGate pueda operar — en modo Flow-based el WAF no está disponible).

**Servidor de pruebas:** Ubuntu MATE con `nginx`, sirviendo una página HTML personalizada (identificación del servidor, IP y política aplicada) en `172.6.84.140`.

**Prueba de funcionamiento** — ataque XSS bloqueado en tiempo real:

![WAF bloqueando XSS](img/waf_xss_bloqueado.png)
*Intento de inyección `http://172.6.84.140/<script>Alert(1)</script>` — el WAF intercepta la petición antes de que llegue al servidor: "The transfer has triggered a Web Application Firewall", con Event ID `10000057` y Event Type `signature`.*

---

## 4. Resumen de políticas de firewall (IPv4 Policy)

| # | Nombre | Origen → Destino | Servicio | Acción | NAT | Perfiles de seguridad |
|---|--------|-------------------|----------|--------|-----|------------------------|
| 1 | Usuarios-a-Servidores-HTTP | port2 → port3 | HTTP | ACCEPT | No | WAF-server web (Proxy-based) |
| 2 | Usuarios-a-Servidores-DENY | port2 → port3 | ALL | DENY | — | Log de violación |
| 3 | Usuarios-a-Internet | port2 → port4 | ALL | ACCEPT | Sí (Outgoing Interface) | itla-block (Web Filter, certificate-inspection), Application Control (WhatsApp) |
| 4 | Servidores-a-Internet-TEMP | port3 → port4 | ALL | ACCEPT | Sí | — *(uso temporal para actualización de paquetes vía apt)* |
| — | Implicit Deny | any → any | any | DENY | — | — |

---

## 5. Incidencias resueltas durante la configuración

Documentadas porque explican decisiones técnicas tomadas en el camino:

- **`SSL_ERROR_RX_RECORD_TOO_LONG` al entrar a la GUI:** causado por no tener `https` habilitado en `allowaccess` de la interfaz usada para gestión. Se corrigió agregando `https` al `allowaccess` de `port1`.
- **`cloud0` no entregaba IP por DHCP a `port4`:** en VMware Workstation, el adaptador de red bridged usado por `cloud0`/`pnet0` necesita **modo promiscuo** habilitado; sin esto, las respuestas DHCP no llegan al FortiGate dentro del lab anidado.
- **`deep-inspection` bloqueaba absolutamente todo el tráfico HTTPS:** el certificado re-firmado por el FortiGate no es de confianza para los clientes por defecto. Se optó por `certificate-inspection`, que no requiere instalar certificados y es suficiente para bloquear por dominio (SNI).
- **El Web Filter no bloqueaba nada aunque el perfil estuviera bien configurado:** la política tenía **Inspection Mode: Flow-based**; se cambió a **Proxy-based**, requerido para el correcto funcionamiento del Static URL Filter y, más adelante, del WAF.
- **DNS fallando en el servidor Linux (`apt update` fallaba pese a tener ping a IPs externas):** el archivo `/etc/resolv.conf` no tenía ningún `nameserver` configurado. Se corrigió con `echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf`.

---

## 6. Conclusión

Esta práctica permitió llevar a la acción, sobre una FortiGate real, los conceptos centrales de seguridad perimetral trabajados en la asignatura: segmentación de red, NAT, control de acceso por políticas, filtrado de contenido, prevención de intrusos y protección de aplicaciones web. Configurar todo exclusivamente desde la GUI —sin apoyarse en scripts de CLI más allá del acceso inicial— exigió entender **por qué** cada opción existe y no solo **dónde** hacer clic: la diferencia entre inspección Flow-based y Proxy-based, el efecto real de `certificate-inspection` frente a `deep-inspection`, o la razón por la que el orden de las políticas determina el resultado del tráfico ("first match wins"), fueron aprendizajes que solo aparecen al enfrentarse al error y depurarlo.

El mayor valor de la práctica estuvo en los tropiezos: un DNS mal configurado en el servidor, una nube de laboratorio sin modo promiscuo, un certificado no confiable rompiendo todo el HTTPS, o un umbral de anomalía demasiado alto para el tráfico de un lab. Cada uno de esos problemas obligó a diagnosticar con evidencia (logs, hit counts, debug de FortiOS) en lugar de asumir, que es exactamente la disciplina que se espera de un futuro profesional de ciberseguridad en un entorno de producción.
