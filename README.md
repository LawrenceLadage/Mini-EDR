# SENTINEL — Desktop Security Monitor

A local Endpoint Detection & Response (EDR) tool for personal laptops. SENTINEL monitors live network connections, open ports, and provides AI-powered breach checking — all using real system data via `psutil`.

---

## Features

- **Live network connections** — shows all active TCP connections with process names, ports, and threat classification
- **Open port scanning** — detects all listening ports on the machine and assigns risk levels (Critical / Review / Safe)
- **Real-time alerts** — derived from actual port and connection state; no hardcoded data
- **Sparkline chart** — tracks real connection count over time (last 60 polls)
- **Threat level indicator** — topbar pill updates to NORMAL / ELEVATED / DANGER based on live data
- **AI-powered breach checker** — enter any email to get breach risk analysis via Claude AI (note: AI-inferred, not from a live breach database — always verify at haveibeenpwned.com)
- **System info display** — shows real hostname, local IP, and OS version

---

## Architecture

```
sentinel/
├── backend/
│   ├── agent.py          # Flask API server using psutil for real system data
│   └── requirements.txt  # Python dependencies
├── electron/
│   └── main.js           # Electron shell — launches backend + frontend window
├── frontend/
│   └── index.html        # Single-file UI (HTML + CSS + JS)
├── package.json          # Node/Electron config
└── README.md
```

---

## Prerequisites

- **Python 3.8+** — must be on your `PATH` as `python3` or `python`
- **Node.js 18+** and **npm**

---

## Setup & Running

### 1. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Install Node dependencies

```bash
npm install
```

### 3. Run

**Option A — Full Electron app:**
```bash
npm start
```


> **Note:** On macOS/Linux, `psutil.net_connections()` requires running as root (or with elevated permissions) to see all connections including their PIDs:
> ```bash
> sudo python backend/agent.py
> ```
> Without sudo, connections will still appear but process names may show as `unknown`.

---

## API Endpoints

The backend runs at `http://127.0.0.1:5000`.

| Endpoint | Description |
|---|---|
| `GET /api/connections` | All active TCP connections (ip, port, status, pid) |
| `GET /api/process/<pid>` | Process name and executable path for a given PID |
| `GET /api/ports` | All ports in LISTEN state with service names and risk levels |
| `GET /api/alerts` | Derived security alerts based on current port/connection state |
| `GET /api/sysinfo` | Hostname, local IP, and OS version |

---

## Threat Classification

### Connections
| Flag | Condition |
|---|---|
| ⚠ Flagged | Remote connection on a known suspicious port (4444, 1337, 6666, 31337, 9001, 9030) |
| ? Review | Connected to a remote IP with a non-ESTABLISHED status |
| ✓ Clean | Normal established connection |

### Ports
| Risk | Ports |
|---|---|
| Critical | 4444, 1337, 6666, 31337 (suspicious), 5900/5901 (VNC), 3389 (RDP), 22 (SSH) |
| Medium | 3306 (MySQL), 5432 (Postgres), 27017 (MongoDB), 6379 (Redis), 80 (HTTP), 8080 |
| Safe | 443 (HTTPS), 53 (DNS) |
| Info | Ephemeral ports ≥49152 |

---

## Breach Checker

The breach checker uses Claude AI to assess risk for a given email address based on the domain's known breach history and common patterns. It is not a direct lookup against a live breach database.

## Dependencies

**Python:**
- `flask` — HTTP API server
- `flask-cors` — CORS for Electron/browser access
- `psutil` — cross-platform system and network data

**Node:**
- `electron` — desktop app shell
- `electron-builder` — optional packaging for distribution
