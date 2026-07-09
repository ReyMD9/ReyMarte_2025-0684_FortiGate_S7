#!/usr/bin/env python3
"""Diagrama de topologia FortiGate - Rey Marte / ITLA - 2025-0684"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D

C_BG    = "#0f172a"
C_FW    = "#dc2626"
C_WAN   = "#0ea5e9"
C_MGMT  = "#a855f7"
C_USER  = "#22c55e"
C_SRV   = "#f59e0b"
C_TXT   = "#e2e8f0"
C_LINE  = "#64748b"
C_CARD  = "#1e293b"

fig, ax = plt.subplots(figsize=(13, 9), dpi=170)
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)
ax.set_xlim(0, 13)
ax.set_ylim(0, 10)
ax.axis("off")

def box(x, y, w, h, color, title, lines, tcolor="#ffffff"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12",
                       linewidth=2, edgecolor=color, facecolor=C_CARD, zorder=3)
    ax.add_patch(p)
    ax.text(x + w/2, y + h - 0.30, title, ha="center", va="top",
            fontsize=11.5, fontweight="bold", color=tcolor, zorder=4)
    for i, ln in enumerate(lines):
        ax.text(x + w/2, y + h - 0.62 - i*0.28, ln, ha="center", va="top",
                fontsize=8.3, color=C_TXT, family="monospace", zorder=4)

def line(x1, y1, x2, y2, color=C_LINE, lw=2.4):
    ax.add_line(Line2D([x1, x2], [y1, y2], color=color, linewidth=lw, zorder=1))

ax.text(6.5, 9.68, "Topología FortiGate — Seguridad Perimetral", ha="center",
        fontsize=16, fontweight="bold", color=C_TXT)
ax.text(6.5, 9.30, "Rey Marte (Reymond Marte)  ·  Matrícula: 2025-0684  ·  ITLA  ·  Semana 7",
        ha="center", fontsize=9.5, color="#94a3b8")

# Internet real (cloud0 -> LAN fisica del host)
from matplotlib.patches import Circle
cloud = Circle((9.5, 8.15), 0.55, facecolor=C_WAN, edgecolor="white", linewidth=1.5, zorder=3)
ax.add_patch(cloud)
ax.text(9.5, 8.15, "INTERNET", ha="center", va="center", fontsize=8, fontweight="bold", color="white", zorder=4)

# Nodo Linux de gestion
box(1.3, 7.5, 3.0, 1.1, C_MGMT, "Linux (Gestión)",
    ["Consola GUI FortiGate", "Red: 10.6.84.0/24"])

line(2.8, 7.5, 2.8, 6.9, color=C_MGMT, lw=2.4)
line(9.5, 7.60, 9.5, 6.9, color=C_WAN, lw=2.8)

# FortiGate
box(4.3, 5.55, 4.4, 1.35, C_FW, "FortiGate VM64-KVM (Rey0684)",
    ["port1 Gestión → 10.6.84.1/24",
     "port2 LAN Usuarios → 172.6.84.1/25",
     "port3 LAN Servidores → 172.6.84.129/28",
     "port4 WAN (DHCP) → Internet real"])

line(2.8, 6.9, 4.3, 6.2, color=C_MGMT, lw=2.2)
line(9.5, 6.9, 8.7, 6.2, color=C_WAN, lw=2.6)

line(6.5, 5.55, 6.5, 5.05, color=C_LINE, lw=2.4)
line(3.3, 5.05, 9.7, 5.05, color=C_LINE, lw=2.4)
line(3.3, 5.05, 3.3, 4.55, color=C_USER, lw=2.6)
line(9.7, 5.05, 9.7, 4.55, color=C_SRV, lw=2.6)

ax.text(3.5, 4.80, "port2", ha="left", fontsize=8, color=C_USER, family="monospace")
ax.text(9.9, 4.80, "port3", ha="left", fontsize=8, color=C_SRV, family="monospace")

box(1.3, 2.9, 4.0, 1.5, C_USER, "LAN Usuarios (/25)",
    ["Red: 172.6.84.0/25",
     "GW: 172.6.84.1  ·  DHCP",
     "Pool: .10 – .120",
     "Clientes: Win, Docker(opc.)"])

box(7.7, 2.9, 4.0, 1.5, C_SRV, "LAN Servidores (/28)",
    ["Red: 172.6.84.128/28",
     "GW: 172.6.84.129",
     "Web Srv: 172.6.84.140",
     "Ubuntu MATE + nginx"])

for i, x in enumerate([1.9, 2.9, 3.9]):
    c = Circle((x, 2.15), 0.24, facecolor=C_CARD, edgecolor=C_USER, linewidth=1.6, zorder=3)
    ax.add_patch(c)
    ax.text(x, 2.15, "PC", ha="center", va="center", fontsize=7.5, color=C_USER, zorder=4)
    line(x, 2.9, x, 2.39, color=C_USER, lw=1.5)

c = Circle((9.7, 2.15), 0.30, facecolor=C_CARD, edgecolor=C_SRV, linewidth=1.8, zorder=3)
ax.add_patch(c)
ax.text(9.7, 2.15, "WEB", ha="center", va="center", fontsize=7.5, fontweight="bold", color=C_SRV, zorder=4)
line(9.7, 2.9, 9.7, 2.45, color=C_SRV, lw=1.6)

box(0.5, 0.15, 12.0, 1.35, "#8b5cf6", "Perfiles de seguridad aplicados",
    ["Web Filter (redes sociales + *.itla.edu.do) — SSL Inspection: certificate-inspection",
     "Application Control (WhatsApp Voice/Video bloqueado, mensajería permitida)",
     "IPS Sensor + IPv4 DoS Policy (tcp_port_scan, icmp_sweep, udp_scan, syn_flood → Block)",
     "WAF (SQL Injection, XSS, Generic Attacks, Known Exploits → Block) — Inspection Mode: Proxy-based"])

plt.tight_layout()
plt.savefig("/home/claude/fortigate2/img/topologia.png", facecolor=C_BG, bbox_inches="tight", pad_inches=0.2)
print("OK")
