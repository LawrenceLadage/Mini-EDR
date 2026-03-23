from flask import Flask, jsonify
from flask_cors import CORS
import psutil
import platform
import socket
import time
import os

app = Flask(__name__)
CORS(app)

# Known suspicious ports
SUSPICIOUS_PORTS = {4444, 1337, 6666, 31337, 9001, 9030, 12345, 54321}
REMOTE_ACCESS_PORTS = {5900, 5901, 3389}  # VNC, RDP
DB_PORTS = {3306, 5432, 27017, 6379}      # MySQL, Postgres, Mongo, Redis
COMMON_PORTS = {80, 443, 22, 53, 8080, 8443}

SERVICE_NAMES = {
    22: 'SSH', 80: 'HTTP', 443: 'HTTPS', 3306: 'MYSQL',
    5432: 'POSTGRES', 5900: 'VNC', 5901: 'VNC-1', 3389: 'RDP',
    8080: 'HTTP-ALT', 8443: 'HTTPS-ALT', 27017: 'MONGODB',
    6379: 'REDIS', 4444: 'UNKNOWN', 1337: 'UNKNOWN', 53: 'DNS',
    67: 'DHCP', 68: 'DHCP', 9001: 'TOR', 9030: 'TOR'
}


def get_connections():
    conns = psutil.net_connections(kind='inet')
    results = []

    for c in conns:
        try:
            local_ip = c.laddr.ip if c.laddr else ""
            local_port = c.laddr.port if c.laddr else ""
            remote_ip = c.raddr.ip if c.raddr else ""
            remote_port = c.raddr.port if c.raddr else ""

            results.append({
                "local_ip": local_ip,
                "local_port": local_port,
                "remote_ip": remote_ip,
                "remote_port": remote_port,
                "status": c.status,
                "pid": c.pid
            })
        except Exception:
            continue

    return results


def get_listening_ports():
    """Return all ports currently in LISTEN state with service info and risk."""
    ports = []
    seen = set()

    try:
        conns = psutil.net_connections(kind='inet')
        for c in conns:
            if c.status == 'LISTEN' and c.laddr:
                port = c.laddr.port
                if port in seen:
                    continue
                seen.add(port)

                svc = SERVICE_NAMES.get(port, 'UNKNOWN')

                if port in SUSPICIOUS_PORTS:
                    risk = 'critical'
                    desc = 'Suspicious — possible backdoor'
                elif port in REMOTE_ACCESS_PORTS:
                    risk = 'critical'
                    desc = 'Remote access exposed'
                elif port == 22:
                    risk = 'critical'
                    desc = 'SSH exposed'
                elif port in DB_PORTS:
                    risk = 'medium'
                    desc = 'Database port exposed'
                elif port == 80:
                    risk = 'medium'
                    desc = 'Unencrypted HTTP'
                elif port == 443:
                    risk = 'low'
                    desc = 'Expected HTTPS'
                elif port == 53:
                    risk = 'low'
                    desc = 'DNS resolver'
                elif port >= 49152:
                    risk = 'info'
                    desc = 'Ephemeral / dynamic'
                else:
                    risk = 'medium'
                    desc = 'Non-standard service'

                label_map = {
                    'critical': 'CRITICAL',
                    'medium': 'REVIEW',
                    'low': 'SAFE',
                    'info': 'INFO'
                }

                ports.append({
                    'num': str(port),
                    'svc': svc,
                    'risk': risk,
                    'label': label_map[risk],
                    'desc': desc
                })
    except Exception:
        pass

    # Sort: critical first, then medium, then low
    priority = {'critical': 0, 'medium': 1, 'low': 2, 'info': 3}
    ports.sort(key=lambda p: priority.get(p['risk'], 4))
    return ports


def generate_alerts(ports, connections):
    """Derive real alerts from live port and connection data."""
    alerts = []
    now_ts = int(time.time())

    # Check for suspicious ports
    for p in ports:
        if p['risk'] == 'critical':
            port_num = p['num']
            if port_num == '22':
                alerts.append({
                    'stripe': 'high',
                    'title': f'Port 22 (SSH) is listening',
                    'detail': 'Consider key-only auth, fail2ban, and IP allowlist',
                    'time': 'now'
                })
            elif p['svc'] == 'VNC' or port_num in ('5900', '5901'):
                alerts.append({
                    'stripe': 'crit',
                    'title': f'Port {port_num} (VNC) exposed — remote access risk',
                    'detail': 'Remote desktop access enabled. Restrict to localhost or VPN.',
                    'time': 'now'
                })
            elif port_num == '3389':
                alerts.append({
                    'stripe': 'crit',
                    'title': 'Port 3389 (RDP) open — remote access risk',
                    'detail': 'Windows Remote Desktop exposed. Restrict to known IPs.',
                    'time': 'now'
                })
            elif p['svc'] == 'UNKNOWN':
                alerts.append({
                    'stripe': 'crit',
                    'title': f'Port {port_num} open — unrecognized service',
                    'detail': f'No known service on port {port_num}. Possible backdoor or RAT.',
                    'time': 'now'
                })

    # Check for suspicious outbound connections
    for c in connections:
        rip = c.get('remote_ip', '')
        rport = c.get('remote_port', 0)
        if not rip:
            continue
        if rport in SUSPICIOUS_PORTS:
            alerts.append({
                'stripe': 'crit',
                'title': f'Outbound connection on suspicious port {rport}',
                'detail': f'Destination: {rip}:{rport} · TCP · Status: {c.get("status", "?")}',
                'time': 'now'
            })

    # Warn about DB ports
    for p in ports:
        if int(p['num']) in DB_PORTS:
            alerts.append({
                'stripe': 'med',
                'title': f'Port {p["num"]} ({p["svc"]}) is accessible',
                'detail': f'Database port should not be publicly reachable',
                'time': 'now'
            })

    if not alerts:
        alerts.append({
            'stripe': 'low',
            'title': 'No high-severity alerts detected',
            'detail': 'System appears normal. Monitoring continues.',
            'time': 'now'
        })

    return alerts


def get_sysinfo():
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = '127.0.0.1'

    os_name = platform.system()
    os_version = platform.version()
    os_release = platform.release()

    if os_name == 'Darwin':
        try:
            import subprocess
            result = subprocess.run(['sw_vers', '-productVersion'], capture_output=True, text=True)
            mac_ver = result.stdout.strip()
            display_os = f'macOS {mac_ver}'
        except Exception:
            display_os = f'macOS {os_release}'
    elif os_name == 'Windows':
        display_os = f'Windows {os_release}'
    else:
        display_os = f'{os_name} {os_release}'

    return {
        'hostname': hostname,
        'local_ip': local_ip,
        'os': display_os,
        'platform': os_name
    }


@app.route("/api/connections")
def connections():
    return jsonify(get_connections())


@app.route("/api/process/<int:pid>")
def process(pid):
    try:
        p = psutil.Process(pid)
        return jsonify({
            "name": p.name(),
            "exe": p.exe()
        })
    except Exception:
        return jsonify({"name": "unknown"})


@app.route("/api/ports")
def ports():
    return jsonify(get_listening_ports())


@app.route("/api/alerts")
def alerts():
    conns = get_connections()
    open_ports = get_listening_ports()
    return jsonify(generate_alerts(open_ports, conns))


@app.route("/api/sysinfo")
def sysinfo():
    return jsonify(get_sysinfo())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
