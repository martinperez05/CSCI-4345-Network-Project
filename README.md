
# CSCI 4345 – ESP32 Bluetooth Proximity Detection & Home Automation

## Project Overview

This project uses an ESP32 microcontroller to detect a smartphone's proximity through Bluetooth Low Energy (BLE) and communicate its presence status to Home Assistant over Wi-Fi using MQTT.

When the smartphone comes within a configured Bluetooth signal-strength threshold, the ESP32 publishes a `home` status message. When the smartphone is no longer detected for a specified period, it publishes an `away` status message.

Home Assistant receives these MQTT messages and can use them to trigger automated actions, including spoken announcements through a Google Home Mini.

The project demonstrates practical applications of wireless networking, Bluetooth communication, MQTT messaging, IoT devices, and home automation.

## Hardware

| Component | Purpose |
|---|---|
| ESP32-WROOM-32 | Bluetooth scanning and MQTT communication |
| Samsung Galaxy S23 | Bluetooth Low Energy advertising device |
| HP Laptop | Runs Home Assistant |
| Google Home Mini | Plays automated voice announcements |
| Wi-Fi Network | Connects the ESP32 to Home Assistant and the MQTT broker |

## Software & Technologies

| Software / Technology | Purpose |
|---|---|
| MicroPython | Programming language and firmware for the ESP32 |
| Thonny IDE | Writing, uploading, and testing ESP32 programs |
| nRF Connect | Configuring and broadcasting BLE advertisements from the smartphone |
| Home Assistant | IoT automation and device management |
| MQTT | Communication between the ESP32 and Home Assistant |
| Google Cast Integration | Connects Google Home Mini to Home Assistant |
| Google Translate TTS | Converts announcement text into speech |


## System Architecture

The project uses Bluetooth for proximity detection and Wi-Fi/MQTT for communication with the home automation server.

```text
       Samsung Galaxy S23
        (nRF Connect App)
                |
                | BLE Advertisement
                | Device Name: Martinn
                v
          ESP32-WROOM-32
        (MicroPython / Thonny)
                |
                | RSSI Measurement
                | Proximity Detection
                |
                | Wi-Fi
                | MQTT Message
                v
          MQTT Broker
                |
                v
           Home Assistant
            (HP Laptop)
                |
                | Google Cast
                | Google Translate TTS
                v
          Google Home Mini
          Voice Announcements
```

## How It Works

### 1. Bluetooth Low Energy Detection

The Samsung Galaxy S23 broadcasts a Bluetooth Low Energy advertisement using the nRF Connect application.

The advertisement includes the device name `Martinn`.

The ESP32 continuously scans for nearby Bluetooth devices and checks incoming advertisements for the matching device name.

### 2. Signal Strength Measurement

When the ESP32 detects the smartphone, it measures its Received Signal Strength Indicator (RSSI).

RSSI is measured in dBm and is used to estimate the smartphone's proximity to the ESP32.

The program maintains a rolling average of the last three RSSI readings to reduce fluctuations and improve detection consistency.

### 3. Proximity Detection

The ESP32 compares the averaged RSSI value against a configurable arrival threshold.

Current configuration:

- Arrival threshold: -63 dBm
- RSSI averaging: 3 readings
- Departure timeout: 15 seconds

When the signal reaches the configured threshold, the ESP32 identifies the phone as being within the arrival range.

If the phone is no longer detected for 15 seconds, the ESP32 considers the device absent and resets its presence state.

### 4. MQTT Communication

After determining the smartphone's presence, the ESP32 sends a message to the MQTT broker over Wi-Fi.

MQTT topic:

`home/esp32/phone_presence`

Possible messages:

| Payload | Meaning |
|---|---|
| `home` | Smartphone detected within the configured arrival range |
| `away` | Smartphone has not been detected within the departure timeout |

The ESP32 uses the `umqtt.simple` library to establish its MQTT connection and publish messages.

### 5. Home Assistant Integration

Home Assistant receives the MQTT messages and uses them to manage automation events.

The system can trigger different actions based on whether the smartphone is detected or has left the detection area.

### 6. Google Home Announcements

Home Assistant integrates with the Google Home Mini through the Google Cast integration.

Google Translate text-to-speech converts announcement messages into spoken audio.

This allows Home Assistant to send voice announcements through the Google Home Mini when an automation is triggered.

## ESP32 Program Features

The MicroPython program includes:

- Continuous Bluetooth Low Energy scanning.
- Bluetooth advertisement name identification.
- RSSI measurement and rolling averages.
- Configurable proximity thresholds.
- Smartphone presence and departure detection.
- Wi-Fi connection monitoring and reconnection.
- MQTT connection management.
- MQTT message publishing.
- MQTT connection keepalive using periodic pings.
- Automatic Bluetooth scanner recovery.
- Periodic garbage collection for memory management.

## Network Configuration

The ESP32 communicates with the MQTT broker using the following configuration:

| Setting | Value |
|---|---|
| Wi-Fi SSID | Configured locally |
| MQTT Broker | `192.168.0.151` |
| MQTT Port | `1883` |
| MQTT Username | `ESP32` |
| MQTT Topic | `home/esp32/phone_presence` |

**Security Note:** Network passwords and other private credentials are intentionally excluded from this repository. They should be configured locally in the ESP32 program rather than committed to GitHub.

## Development Environment

The ESP32 was programmed using MicroPython through Thonny IDE on a Windows computer.

The firmware was installed on the ESP32-WROOM-32, allowing the program to use MicroPython's Bluetooth, networking, timing, and memory-management libraries.

Home Assistant runs separately on an HP laptop and handles MQTT communication, integrations, and automation.

## Project Goals

The main goals of this project are to:

1. Implement Bluetooth Low Energy device detection.
2. Measure and interpret wireless signal strength.
3. Establish Wi-Fi communication between an ESP32 and a network-based server.
4. Implement MQTT messaging for IoT communication.
5. Integrate an embedded device with Home Assistant.
6. Demonstrate how wireless networking can be used to build an automated smart home system.

## Future Improvements

Potential improvements include:

- A dedicated smartphone application for BLE advertising.
- More accurate proximity detection and RSSI filtering.
- Additional Bluetooth devices and presence sensors.
- Expanded Home Assistant automations.
- Improved MQTT security and connection reliability.
- Expand to vehicle arrival

