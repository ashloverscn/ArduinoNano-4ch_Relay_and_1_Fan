# ESP32 / ESP8266 Master & ATmega328P Slave Hybrid Home Automation Controller

![ESP32/ESP8266](https://img.shields.io/badge/Master-ESP32%2FESP8266-blue?logo=espressif)
![ATmega328P](https://img.shields.io/badge/Slave-ATmega328P-orange?logo=arduino)
![C++](https://img.shields.io/badge/C%2B%2B-Arduino-green?logo=arduino)
![MQTT](https://img.shields.io/badge/MQTT-TLS%2FSSL-success?logo=mqtt)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

A feature-rich hybrid home automation firmware suite built around a
**Master-Slave architecture**. An **ESP32 or ESP8266 microcontroller**
acts as the intelligent master node, hosting the web dashboard, login
authentication, OTA firmware update interface, mDNS local hostname
resolution, and secure cloud MQTT bridge. An **ATmega328P
microcontroller (Arduino Nano)** operates as the real-time slave,
managing four relay channels, one fan dimmer, physical wall switches,
and infrared remote controls.

------------------------------------------------------------------------

## 📞 Contact & Support

- **WhatsApp:** [+917278963247](https://wa.me/917278963247)
- **Phone:** `+917278963247`

------------------------------------------------------------------------

## ⚡ High-Voltage Safety Warning

> **DANGER: AC MAINS VOLTAGE (110V / 220V / 230V) IS PRESENT ON THIS
> BOARD!**
>
> - Working with live AC mains carries a severe risk of electric shock,
>   electrocution, fire, and fatal injury.
> - Always disconnect the main power supply (turn off the circuit
>   breaker / MCB) before touching, wiring, inspecting, or installing
>   components connected to relays, TRIAC dimmers, optocouplers, or AC
>   terminals.
> - Ensure proper electrical isolation, enclosure housing, fusing, and
>   grounding according to local electrical codes before applying live
>   power.
> - Never service the hardware while it is connected to mains power.
> - If you are not qualified to work with mains voltage, have the
>   installation inspected and completed by a qualified electrician.

------------------------------------------------------------------------

## 📚 Prerequisites & Library Installation

Install the required board packages and libraries **before compiling or
uploading any firmware**. Missing libraries or selecting the wrong board
package can cause compilation errors.

### 1. Arduino IDE and Board Packages

1.  Install Arduino IDE 2.x.
2.  Open **File → Preferences**.
3.  Add the board-package URL for the controller you intend to use.
4.  Open **Tools → Board → Boards Manager**.
5.  Install the appropriate board package.

| Controller       | Board package                  |
|:-----------------|:-------------------------------|
| ESP32 master     | `esp32` by Espressif Systems   |
| ESP8266 master   | `esp8266` by ESP8266 Community |
| ATmega328P slave | `Arduino AVR Boards`           |

Use the board package appropriate to your hardware. The ESP32 and
ESP8266 firmware are separate builds; do not compile one against the
other board package.

### 2. ATmega328P / Arduino Nano Slave Libraries

Install the third-party libraries through **Sketch → Include Library →
Manage Libraries** where available.

| Header / library                                            | Installation                                                                                      |
|:------------------------------------------------------------|:--------------------------------------------------------------------------------------------------|
| `EEPROM.h`                                                  | Included with Arduino AVR Boards                                                                  |
| `IRremote.hpp` or `IRremote.h`                              | Install IRremote by Armin Joachimsmeyer; use the header matching the installed version and sketch |
| `AceButton.h`                                               | Install AceButton by Brian T. Park                                                                |
| `arduino-timer.h`                                           | Install Arduino-Timer by Michael Contreras                                                        |
| `atmega328_16mhz_ac_phase_control.h` and its implementation | Install the project AC phase-control library from the repository below                            |

**AC phase-control library:**  
https://github.com/ashloverscn/atmega328-16mhz-ac-phase-control

Download or clone the repository and install it in the Arduino libraries
directory, following the repository’s installation instructions. The
library’s header and implementation files must both be available to the
compiler.

**IRremote note:** Some versions and sketches use
`#include <IRremote.hpp>`, while older versions use
`#include <IRremote.h>`. Match the include directive and API used by the
actual slave sketch; do not change the header blindly.

### 3. ESP32 Master Libraries

The following headers are used by the ESP32 firmware.

| Header                                | Installation                                                                                            |
|:--------------------------------------|:--------------------------------------------------------------------------------------------------------|
| `Arduino.h`                           | Included with the ESP32 board package                                                                   |
| `WiFi.h`                              | Included with the ESP32 board package                                                                   |
| `WebServer.h`                         | Included with the ESP32 board package                                                                   |
| `WebSocketsServer.h`                  | Install WebSockets by Markus Sattler                                                                    |
| `ArduinoJson.h`                       | Install ArduinoJson by Benoit Blanchon                                                                  |
| `WiFiClientSecure.h`                  | Included with the ESP32 board package                                                                   |
| `PubSubClient.h`                      | Install PubSubClient by Nick O’Leary                                                                    |
| `Preferences.h`                       | Included with the ESP32 board package                                                                   |
| `Update.h`                            | Included with the ESP32 board package                                                                   |
| `ESPmDNS.h`                           | Included with the ESP32 board package                                                                   |
| `map`                                 | Standard C++ library; no separate installation                                                          |
| `SinricPro.h`                         | Install SinricPro using the Arduino Library Manager or the official SinricPro installation instructions |
| `SinricProSwitch.h`                   | Provided by the SinricPro library                                                                       |
| `Capabilities/PowerStateController.h` | Provided by the SinricPro library                                                                       |
| `Capabilities/RangeController.h`      | Provided by the SinricPro library                                                                       |
| `Capabilities/PowerLevelController.h` | Provided by the SinricPro library                                                                       |

The SinricPro capability headers are part of the SinricPro library; they
are not separate libraries to install.

### 4. ESP8266 Master Libraries

The following headers are used by the ESP8266 firmware.

| Header               | Installation                            |
|:---------------------|:----------------------------------------|
| `Arduino.h`          | Included with the ESP8266 board package |
| `ESP8266WiFi.h`      | Included with the ESP8266 board package |
| `WiFiUdp.h`          | Included with the ESP8266 board package |
| `ESP8266WebServer.h` | Included with the ESP8266 board package |
| `WebSocketsServer.h` | Install WebSockets by Markus Sattler    |
| `ArduinoJson.h`      | Install ArduinoJson by Benoit Blanchon  |
| `WiFiClientSecure.h` | Included with the ESP8266 board package |
| `PubSubClient.h`     | Install PubSubClient by Nick O’Leary    |
| `EEPROM.h`           | Included with the ESP8266 board package |
| `ESP8266mDNS.h`      | Included with the ESP8266 board package |

### 5. Library Installation Checklist

Before compiling, verify the following:

- [ ] The correct board package is installed for the selected master.
- [ ] The Arduino AVR board package is installed for the ATmega328P /
  Nano slave.
- [ ] The ATmega328P libraries are installed.
- [ ] The AC phase-control library header and implementation are
  installed.
- [ ] The shared third-party ESP libraries (WebSockets, ArduinoJson, and
  PubSubClient) are installed.
- [ ] SinricPro is installed if compiling the ESP32 firmware that
  includes SinricPro.
- [ ] The firmware’s `#include` statements match the installed library
  versions.
- [ ] The correct board, processor, and upload-port settings are
  selected in Arduino IDE.

**Important installation notes:**

- Do not install ESP32-specific core libraries into the ESP8266 build or
  vice versa. Core headers such as Wi-Fi, web server, mDNS, secure
  client, and storage/update headers are supplied by the selected board
  package.
- Install third-party libraries through Library Manager where possible,
  or follow the library author’s official installation instructions.
- Restart Arduino IDE if a newly installed library is not detected.
- Do not install separate copies of headers that are already included
  with the selected board package.
- Only install and compile the libraries actually referenced by the
  firmware variant you are building.

### 6. Recommended Build and Upload Order

1.  Install Arduino IDE, board packages, and required libraries.
2.  Select **Arduino Nano / ATmega328P** and compile/upload the slave
    firmware.
3.  Select either the **ESP32** or **ESP8266** board and compile/upload
    the corresponding master firmware.
4.  Connect the master and slave UART lines with a common ground and the
    appropriate logic-level compatibility.
5.  Power up the system and verify serial communication at `115200`
    baud.
6.  Configure Wi-Fi and MQTT settings through the web configuration
    interface.

Choose either ESP32 or ESP8266 as the master controller. Their firmware
uses different board-specific headers and must be compiled
independently.

------------------------------------------------------------------------

## 💡 Project Overview: 4-Channel Relay Board with Leading-Edge AC Dimmer

The project uses an Arduino Nano (ATmega328P) running a dedicated
leading-edge AC phase-control library to govern four relay channels and
one fan-speed regulator. The Nano communicates bidirectionally with an
ESP32 or ESP8266 master module.

### Related Reference & Inspiration

- **Related blog post by Tech StudyCell:** [Arduino IoT Project with
  Google Assistant &
  Alexa](https://iotcircuithub.com/arduino-iot-project-with-google-assistant-alexa/)

------------------------------------------------------------------------

## 🛠️ Hardware PCBs & Schematics

Custom printed circuit-board layouts and hardware schematics are
available in these repositories:

- [4ch Relay & 1 Fan Arduino Nano
  PCB](https://github.com/ashloverscn/4ch-relay-1fan-arduino-nano-pcb)
- [4ch SPDT Relay & 1 Fan Arduino Nano
  PCB](https://github.com/ashloverscn/4ch-spdt-relay-1fan-arduino-nano-pcb)
- [4ch Relay & 1 Fan
  PCB](https://github.com/ashloverscn/4ch-relay-1fan-pcb)
- [4ch SPDT Relay & 1 Fan
  PCB](https://github.com/ashloverscn/4ch-spdt-relay-1fan-pcb)
- [Dimmer PCB](https://github.com/ashloverscn/dimmer-pcb)
- [4ch Relay PCB](https://github.com/ashloverscn/4ch-relay-pcb)
- [4ch SPDT Relay
  PCB](https://github.com/ashloverscn/4ch-spdt-relay-1fan-pcb)

------------------------------------------------------------------------

## 🚀 Key Features

### 1. Master-Slave Distributed Architecture

- **Intelligent offloading:** The ESP master handles high-level
  connectivity, including Wi-Fi, WebSockets/AJAX web services, HTTP
  login authentication, and TLS-secured MQTT telemetry. The ATmega328P
  slave handles time-critical, deterministic hardware operations.
- **Serial UART bridge:** Bidirectional command and telemetry exchange
  over UART at `115200` baud, using JSON payload formatting and serial
  command buffering.

### 2. Multi-Channel Relay & AC Phase-Cut Fan Dimmer

- **Appliance switching:** Controls four independent relay channels for
  lights and auxiliary loads.
- **AC phase-cut fan dimmer:** Provides ten dimmer levels (`0–9`) using
  zero-cross detection (`INT0`) and hardware timer control to trigger a
  TRIAC gate driver at controlled phase delays.
- **EEPROM state persistence:** Stores relay states and dimmer values in
  the ATmega328P’s internal EEPROM so settings can survive power cycles.

### 3. Multi-Modal Input & Control Interfaces

- **Embedded web dashboard:** Responsive web interface with state
  synchronization, live feedback, and a serial debugging console. Where
  enabled by the firmware, access is protected by HTTP authentication.
  The documented default credentials are username `admin` and password
  `admin1234S`; change default credentials before deployment.
- **mDNS hostname support:** Supports a local hostname, with the default
  documented hostname `homeautomationcontroller.local`, for access
  without manually entering the device IP address. Availability depends
  on network and firmware mode.
- **Wall switch support:** Supports the switch type implemented by the
  selected slave firmware, such as latching SPDT switches or momentary
  push-buttons. Software debouncing may be provided by the firmware and
  AceButton.
- **Infrared remote control:** Supports NEC-protocol IR commands for
  individual relay control, fan-speed adjustment, and all-on/all-off
  actions.
- **Client applications:** Includes a Python Tkinter desktop utility
  (`arduino_controller.py`) and an Android application
  (`HomeAutomationController.apk`) for local Wi-Fi and cloud MQTT
  control, when supplied with the project release.

### 4. Cloud Integration & Secure MQTT Telemetry

- **TLS-secured MQTT:** Supports secure MQTT connections using
  `WiFiClientSecure`, commonly on port `8883`, depending on broker
  configuration.
- **Smart-home integration:** MQTT command and state topics can be
  integrated with platforms such as Home Assistant and Node-RED.
- **SinricPro integration:** ESP32 firmware variants that include the
  SinricPro libraries can integrate supported devices and capabilities
  with SinricPro.

### 5. Configuration, OTA Updates & Fallback Management

- **Web login protection:** The dashboard and configuration interface
  can be protected using HTTP authentication. Credentials are stored
  using the platform’s non-volatile storage mechanism.
- **OTA firmware updates:** Firmware variants with OTA support allow a
  compiled `.bin` file to be uploaded through the web configuration
  interface.
- **Soft-AP configuration portal:** The master can provide a Wi-Fi
  access point for initial setup or recovery.
- **GPIO0 button controls:** The documented firmware behavior is:
  - **3-second long press:** Enter AP configuration mode.
  - **10-second very long press:** Trigger a factory reset and restore
    default configuration.
  - **Automatic fallback:** If Wi-Fi remains disconnected for the
    configured 10-minute timeout, the device can enter AP configuration
    mode.

AP SSID, password, portal address, mDNS availability, and button timing
are firmware configuration details. Confirm the values in the specific
firmware source before deployment; do not assume that every ESP32 and
ESP8266 build uses identical defaults.

------------------------------------------------------------------------

## 📌 Hardware Pin Mapping & Reference

### ATmega328P / Arduino Nano Slave Pinout

| Function / Peripheral |      Arduino pin | ATmega328P physical pin (DIP-28) | Description                                  |
|:----------------------|-----------------:|---------------------------------:|:---------------------------------------------|
| Relay 1               |        Digital 5 |                     Pin 11 (PD5) | Active-LOW trigger for Light 1               |
| Relay 2               |        Digital 6 |                     Pin 12 (PD6) | Active-LOW trigger for Light 2               |
| Relay 3               |        Digital 7 |                     Pin 13 (PD7) | Active-LOW trigger for Light 3               |
| Relay 4               |        Digital 8 |                     Pin 14 (PB0) | Active-LOW trigger for auxiliary Relay 4     |
| TRIAC gate            |        Digital 9 |                     Pin 15 (PB1) | AC phase-dimmer optocoupler trigger          |
| Zero-cross detect     |        Digital 2 |                      Pin 4 (PD2) | AC zero-cross optocoupler interrupt (`INT0`) |
| IR receiver           |        Digital 3 |                      Pin 5 (PD3) | TSOP1838 / VS1838B IR input                  |
| Buzzer                |        Digital 4 |                      Pin 6 (PD4) | Audible feedback                             |
| Switch 1              |  Analog 0 (`A0`) |                     Pin 23 (PC0) | Wall switch 1                                |
| Switch 2              |  Analog 1 (`A1`) |                     Pin 24 (PC1) | Wall switch 2                                |
| Switch 3              |  Analog 2 (`A2`) |                     Pin 25 (PC2) | Wall switch 3                                |
| Switch 4              |  Analog 3 (`A3`) |                     Pin 26 (PC3) | Wall switch 4                                |
| Switch 5 / Fan Down   |  Analog 4 (`A4`) |                     Pin 27 (PC4) | Fan dimmer decrease / switch 5 input         |
| Switch 6 / Fan Up     |  Analog 5 (`A5`) |                     Pin 28 (PC5) | Fan dimmer increase / switch 6 input         |
| UART RX               | Digital 0 (`RX`) |                      Pin 2 (PD0) | Connect to master TX                         |
| UART TX               | Digital 1 (`TX`) |                      Pin 3 (PD1) | Connect to master RX                         |

**UART wiring:** Connect master TX to slave RX, master RX to slave TX,
and connect grounds together. Check voltage levels and board-specific
electrical requirements before connecting. Do not connect 5 V UART
signals directly to a 3.3 V-only ESP input; use an appropriate level
shifter or divider.

------------------------------------------------------------------------

## 🔌 Serial Command & Protocol Reference

- **UART baud rate:** `115200`
- **Communication:** Bidirectional master-to-slave commands and
  slave-to-master state reporting.

### Master → Slave Commands

| Action                | Example                                |
|:----------------------|:---------------------------------------|
| Turn relay on         | `POWER1 ON`                            |
| Turn relay off        | `POWER1 OFF`                           |
| Control other relays  | `POWER2 ON`, `POWER3 OFF`, `POWER4 ON` |
| Set dimmer level      | `DIMMER:0` through `DIMMER:9`          |
| Increase dimmer       | `DIMM_UP`                              |
| Decrease dimmer       | `DIMM_DN`                              |
| Turn all channels on  | `ALL_ON`                               |
| Turn all channels off | `ALL_OFF`                              |
| Request current state | `STATUS`                               |

The exact command framing and line termination must match the master and
slave firmware versions.

### Slave → Master State Packet

The slave reports relay and dimmer state using JSON. Example:

``` json
{
  "POWER1": "ON",
  "POWER2": "OFF",
  "POWER3": "OFF",
  "POWER4": "OFF",
  "Dimmer": 5
}
```

The dimmer value ranges from `0` (off) to `9` (maximum). The master can
use the received state to update the web dashboard and publish MQTT
state.

------------------------------------------------------------------------

## 🧰 Troubleshooting

| Problem                                      | What to check                                                                                                         |
|:---------------------------------------------|:----------------------------------------------------------------------------------------------------------------------|
| `No such file or directory` for a header     | Install the library or board package that provides the header; verify the selected board                              |
| ESP32 Wi-Fi or web-server header not found   | Select an ESP32 board and install/update the Espressif ESP32 board package                                            |
| ESP8266 Wi-Fi or web-server header not found | Select an ESP8266 board and install/update the ESP8266 board package                                                  |
| `WebSocketsServer.h` not found               | Install the WebSockets library by Markus Sattler                                                                      |
| `ArduinoJson.h` not found                    | Install ArduinoJson by Benoit Blanchon                                                                                |
| `PubSubClient.h` not found                   | Install PubSubClient by Nick O’Leary                                                                                  |
| SinricPro capability header not found        | Install/update SinricPro and verify the include path and library version                                              |
| Slave and master do not communicate          | Check crossed TX/RX wiring, common ground, voltage compatibility, baud rate, and command framing                      |
| MQTT does not connect                        | Verify Wi-Fi, broker hostname, port, credentials, TLS configuration, and topic settings                               |
| Web page cannot be opened                    | Check the device IP, network connection, authentication, and whether the selected firmware has started its web server |

------------------------------------------------------------------------

## 📄 License

This project is distributed under the license specified by the
repository. The badge at the top identifies the intended license;
consult the repository’s `LICENSE` file for the complete terms.
