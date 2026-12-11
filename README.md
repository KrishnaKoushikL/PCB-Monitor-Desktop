# PCB Monitor Desktop

A standalone Windows desktop application for real-time PCB monitoring, bidirectional UART communication, binary protocol decoding, device simulation and persistent data logging.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-41CD52?style=flat-square&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-blue?style=flat-square)
![Release](https://img.shields.io/github/v/release/KrishnaKoushikL/PCB-Monitor-Desktop)

## Overview

PCB Monitor Desktop is a Python-based desktop application developed to demonstrate communication between computers and embedded hardware through UART serial interfaces.

The application provides a centralized dashboard for monitoring PCB parameters, decoding binary communication frames, visualizing live readings and maintaining historical records.

It supports virtual serial communication, physical UART interfaces and an internal device simulator.

The application is packaged as a Windows executable, eliminating the need for end users to install Python or development tools separately.

## Key Features

- Real-time PCB monitoring dashboard
- Automatic COM port detection
- Bidirectional UART communication
- Physical and virtual serial port support
- Internal PCB device simulator
- Monitoring support for four PCB boards
- Current and voltage visualization
- HEX, decimal and binary data representation
- Binary protocol encoding and decoding
- Simulator-based GET and SET commands
- Configurable byte order and CRC settings
- SQLite database for persistent storage
- Historical data and CSV export
- Standalone Windows executable distribution

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| PySide6 | Desktop graphical user interface |
| PySerial | UART serial communication |
| SQLite | Local database management |
| PyInstaller | Windows executable packaging |
| com0com | Virtual serial port testing |
| Docklight | Serial communication testing |
| Git and GitHub | Version control and release management |

## System Architecture

```mermaid
flowchart TD
    A[Physical PCB] <--> B[UART Interface]
    C[Virtual Serial Device] <--> B
    B <--> D[Communication Module]
    E[Internal Simulator] <--> F[Protocol Engine]
    D <--> F
    F <--> G[Desktop Dashboard]
    F --> H[SQLite Database]
    H --> I[Historical Records and CSV Export]
    G --> J[Command Handler]
    J --> F
```

## Project Structure

```text
PCB-Monitor-Desktop/
├── main.py
├── dashboard.py
├── communication.py
├── protocol.py
├── commands.py
├── simulator.py
├── storage.py
├── tests/
├── requirements.txt
├── PCB_Monitor.spec
├── build_exe.bat
├── run_app.bat
├── .gitignore
└── README.md
```

## Module Responsibilities

| Module | Responsibility |
|---|---|
| main.py | Application initialization |
| dashboard.py | Graphical interface and user interaction |
| communication.py | Serial connection and data transfer |
| protocol.py | Binary frame parsing and decoding |
| commands.py | GET and SET command generation |
| simulator.py | Virtual PCB behavior |
| storage.py | Database and historical records |
| tests/ | Automated application testing |

The modular architecture separates communication, protocol processing, user interface and database operations to simplify maintenance and future enhancements.

## Communication Protocol

The demonstration protocol uses structured binary frames.

```text
SOH | Board ID | CMD | Count | Length | Payload | Optional CRC | EOP
```

Example HEX frame:

```text
66 01 01 04 08 04 D2 12 C0 00 00 00 00 99
```

Expected decoded values:

| Parameter | Value |
|---|---|
| Board ID | 01 |
| Current | 12.34 A |
| Voltage | 48.00 V |
| Parameter 3 | 0 |
| Parameter 4 | 0 |

The application converts raw binary data into readable engineering parameters.

## Download Windows Application

Download the latest standalone executable:

[Download PCB Monitor Desktop](https://github.com/KrishnaKoushikL/PCB-Monitor-Desktop/releases/latest/download/PCB_Monitor.exe)

[View All Releases](https://github.com/KrishnaKoushikL/PCB-Monitor-Desktop/releases)

### End-User Instructions

1. Download PCB_Monitor.exe.
2. Double-click the executable.
3. Select the internal simulator or an available COM port.
4. Configure the serial communication settings.
5. Connect and start monitoring.

No separate Python, VS Code or Git installation is required.

A compatible USB-to-UART driver may be required for physical communication.

## Running from Source

### Prerequisites

- Windows operating system
- Python
- Git

### Clone the Repository

```bash
git clone https://github.com/KrishnaKoushikL/PCB-Monitor-Desktop.git
cd PCB-Monitor-Desktop
```

### Create a Virtual Environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Application

```bash
python main.py
```

Alternatively, execute:

```cmd
run_app.bat
```

## Building the Windows Executable

Execute the automated build script:

```cmd
build_exe.bat
```

The generated executable is available in:

```text
dist/PCB_Monitor.exe
```

## Testing

The application supports three testing environments:

### Internal Simulator

Test monitoring, protocol decoding and simulator-based commands without physical hardware.

### Virtual Serial Communication

Use com0com to create a virtual COM port pair and Docklight to transmit and receive serial data.

Example configuration:

| Application | Configuration |
|---|---|
| Docklight | COM20 |
| PCB Monitor | COM21 |
| Baud Rate | 9600 |
| Data Bits | 8 |
| Parity | None |
| Stop Bits | 1 |

### Physical UART Communication

Connect compatible embedded hardware through a USB-to-UART adapter.

Physical hardware compatibility depends on electrical interface requirements and firmware protocol specifications.

### Automated Tests

Run the included tests using:

```bash
python -m unittest discover -s tests
```

## Screenshots

## Application Screenshots

### Main Dashboard
![Dashboard](screenshots/dashboard.png)

### Internal Simulator
![Simulator](screenshots/simulator.png)

### Serial Communication
![Communication](screenshots/communication.png)

### GET and SET Commands
![Commands](screenshots/commands.png)

### Historical Data
![History](screenshots/history.png)

## Current Limitations

- Physical hardware validation is pending.
- Physical GET and SET commands require firmware confirmation.
- The current database is stored locally.
- Automatic software updates are not implemented.

## Future Enhancements

- Automatic software update notifications
- Configurable communication protocols
- Advanced historical data visualization
- Real-time alerts and notifications
- Remote device monitoring
- Automated Windows builds using GitHub Actions
- Additional hardware integration

## Learning Outcomes

This project demonstrates practical experience in:

- Object-oriented Python development
- Desktop application engineering
- UART and serial communication
- Binary data processing
- Embedded systems integration
- Modular software architecture
- Database management
- Software testing and debugging
- Executable packaging and distribution
- Git-based version control

## Author

**Krishna Koushik Lanka**

Computer Science | Python Development | Software Engineering | AI/ML

[GitHub Profile](https://github.com/KrishnaKoushikL)

---

Developed as a personal learning and reference project for desktop application development and serial communication.
