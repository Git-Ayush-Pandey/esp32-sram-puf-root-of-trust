# Authentication Software Build & Environment Setup Guide

This document outlines the setup, environment configuration, dependencies, and build instructions for the **Authentication Software** subsystem.

---

## 1. Directory Structure

```text
Authentication_Software/
├── BTP3_BUILD.md      # Build & setup documentation
└── .venv/             # Python virtual environment
```

---

## 2. Prerequisites

- **Python**: Version `3.10+` (Tested on `Python 3.14.3`)
- **Package Manager**: `pip` (bundled with Python)
- **Operating System**: macOS / Linux / Windows

---

## 3. Environment Setup

### 3.1. Create Virtual Environment

Initialize an isolated virtual environment named `.venv`:

```bash
python3 -m venv .venv
```

### 3.2. Activate the Virtual Environment

- **macOS / Linux (bash/zsh):**
  ```bash
  source .venv/bin/activate
  ```
- **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```

---

## 4. Installed Dependencies

Install the core dependencies:

```bash
pip install flask cryptography requests pyserial
```

### Dependency Summary

| Package | Version | Purpose |
| :--- | :--- | :--- |
| **Flask** | `3.1.3` | Lightweight WSGI web application framework and REST API server |
| **cryptography** | `50.0.2` | Cryptographic primitives, hashing, encryption/decryption, and security protocols |
| **requests** | `2.34.2` | HTTP client library for interacting with remote services and APIs |
| **pyserial** | `3.5` | Serial port communication library for interfacing with hardware devices/microcontrollers |

### Direct & Sub-Dependencies Installed

```text
blinker==1.9.0
certifi==2026.10.23
cffi==2.1.1
charset-normalizer==3.5.2
click==8.5.1
cryptography==50.0.2
Flask==3.1.3
idna==3.20
itsdangerous==2.2.0
Jinja2==3.1.6
MarkupSafe==3.0.4
pycparser==3.12
pyserial==3.5
requests==2.34.2
urllib3==2.8.0
Werkzeug==3.1.9
```

---

## 5. Verification

To verify that the virtual environment and all packages are correctly installed, run:

```bash
python3 -c "import flask, cryptography, requests, serial; print('All dependencies imported successfully!')"
```

Or using the virtual environment interpreter directly:

```bash
.venv/bin/python -c "import flask, cryptography, requests, serial; print('All dependencies imported successfully!')"
```

---

## 6. Deactivating the Virtual Environment

When finished working, exit the virtual environment by running:

```bash
deactivate
```
