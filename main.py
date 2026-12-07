# This program is designed with MicroPython for the ESP32
import bluetooth
import network
import time
import gc
from micropython import const
from umqtt.simple import MQTTClient

# ==========================================================================
# CONFIGURATION
# ==========================================================================

WIFI_SSID = "(FILL WITH WIFI NAME)"
WIFI_PASSWORD = "*(FILL WITH WIFI PASSWORD)"

MQTT_BROKER = "192.168.0.151"
MQTT_PORT = 1883
MQTT_USER = "ESP32"
MQTT_PASSWORD = "FILL WITH MQTT USER PASSWORD"

MQTT_TOPIC = b"home/esp32/phone_presence"

PHONE_NAME = b"Martinn"

# ==========================================================================
# BLUETOOTH SETTINGS
# ==========================================================================

_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)

_COMPLETE_LOCAL_NAME = const(0x09)

ble = bluetooth.BLE()
ble.active(True)

last_seen = None
latest_rssi = None
new_reading = False
scan_finished = False
scan_active = False

rssi_readings = []
MAX_READINGS = 3

PRESENCE_TIMEOUT = 15000
ARRIVAL_COOLDOWN = 20000

last_arrival_announcement = 0

phone_present = False
arrival_announced = False
current_proximity = None
last_rssi = None
detection_count = 0

# ==========================================================================
# TIMERS
# ==========================================================================

WIFI_RETRY = 10000
MQTT_RETRY = 10000
MQTT_PING_INTERVAL = 30000
GC_INTERVAL = 60000

last_wifi_attempt = 0
last_mqtt_attempt = 0
last_mqtt_ping = 0
last_gc = time.ticks_ms()
last_scan_attempt = 0

# ==========================================================================
# ARRIVAL SETTINGS
# ==========================================================================

ARRIVAL_RSSI = -63

# ==========================================================================
# BLUETOOTH NAME READER
# ==========================================================================

def has_phone_name(adv_data):
    i = 0

    while i < len(adv_data):
        length = adv_data[i]

        if length == 0:
            break

        if i + length >= len(adv_data) + 1:
            break

        field_type = adv_data[i + 1]

        if field_type == _COMPLETE_LOCAL_NAME:
            name = adv_data[i + 2:i + 1 + length]
            return name == PHONE_NAME

        i += length + 1

    return False

# ==========================================================================
# PROXIMITY CLASSIFICATION
# ==========================================================================

def classify_proximity(rssi):
    if rssi >= -54:
        return "VERY CLOSE"
    elif rssi >= -64:
        return "NEARBY"
    elif rssi >= -74:
        return "FAR"
    else:
        return "VERY FAR"

# ==========================================================================
# WIFI
# ==========================================================================

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

def maintain_wifi():
    global last_wifi_attempt

    if wlan.isconnected():
        return True

    now = time.ticks_ms()

    if time.ticks_diff(now, last_wifi_attempt) >= WIFI_RETRY:
        last_wifi_attempt = now

        print("Wi-Fi disconnected. Reconnecting...")

        try:
            wlan.active(True)
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        except Exception as e:
            print("Wi-Fi reconnect error:", e)

    return False

# ==========================================================================
# MQTT
# ==========================================================================

client = None

def publish_presence(status):
    global client

    if client is None:
        return False

    try:
        client.publish(MQTT_TOPIC, status.encode())
        print("MQTT UPDATE:", status)
        return True

    except Exception as e:
        print("MQTT publish failed:", e)
        client = None
        return False

def maintain_mqtt():
    global client, last_mqtt_attempt, last_mqtt_ping

    if not wlan.isconnected():
        client = None
        return

    now = time.ticks_ms()

    if client is None:
        if time.ticks_diff(now, last_mqtt_attempt) < MQTT_RETRY:
            return

        last_mqtt_attempt = now

        print("Connecting to MQTT...")

        try:
            new_client = MQTTClient(
                "ESP32_Bluetooth",
                MQTT_BROKER,
                port=MQTT_PORT,
                user=MQTT_USER,
                password=MQTT_PASSWORD,
                keepalive=60
            )

            new_client.connect()

            client = new_client
            last_mqtt_ping = now

            print("MQTT connected!")

            status = "home" if arrival_announced else "away"
            publish_presence(status)

        except Exception as e:
            client = None
            print("MQTT connection failed:", e)

        return

    if time.ticks_diff(now, last_mqtt_ping) >= MQTT_PING_INTERVAL:
        try:
            client.ping()
            last_mqtt_ping = now

        except Exception as e:
            print("MQTT ping failed:", e)
            client = None

# ==========================================================================
# BLUETOOTH INTERRUPT
# ==========================================================================

def bt_irq(event, data):
    global last_seen, latest_rssi
    global new_reading, scan_finished, scan_active

    if event == _IRQ_SCAN_RESULT:
        addr_type, addr, adv_type, rssi, adv_data = data

        if has_phone_name(adv_data):
            last_seen = time.ticks_ms()
            latest_rssi = rssi
            new_reading = True

    elif event == _IRQ_SCAN_DONE:
        scan_active = False
        scan_finished = True

ble.irq(bt_irq)

# ==========================================================================
# START / RECOVER BLUETOOTH SCANNING
# ==========================================================================

def maintain_bluetooth():
    global scan_active, scan_finished, last_scan_attempt

    if scan_active:
        return

    now = time.ticks_ms()

    if time.ticks_diff(now, last_scan_attempt) < 5000:
        return

    last_scan_attempt = now

    try:
        print("Starting Bluetooth scan...")

        ble.gap_scan(0, 400000, 100000, True)

        scan_active = True
        scan_finished = False

    except Exception as e:
        print("Bluetooth scan error:", e)
        scan_active = False

# ==========================================================================
# INITIAL STARTUP
# ==========================================================================

print("ESP32 Bluetooth Proximity System")
print("--------------------------------")

print("Connecting to Wi-Fi...")

wlan.connect(WIFI_SSID, WIFI_PASSWORD)

last_wifi_attempt = time.ticks_ms()

# ==========================================================================
# MAIN PROGRAM
# ==========================================================================

while True:

    time.sleep_ms(300)

    now = time.ticks_ms()

    # Maintain connections
    wifi_ok = maintain_wifi()

    if wifi_ok:
        maintain_mqtt()

    # Maintain Bluetooth scanner
    maintain_bluetooth()

    # Process new Bluetooth readings
    if new_reading:

        new_reading = False

        rssi = latest_rssi
        detection_count += 1

        if not phone_present:
            print("\nPHONE DETECTED!")
            phone_present = True

        if last_rssi is not None:
            if rssi > last_rssi:
                print("Signal getting stronger")
            elif rssi < last_rssi:
                print("Signal getting weaker")
            else:
                print("Signal unchanged")

        rssi_readings.append(rssi)

        if len(rssi_readings) > MAX_READINGS:
            rssi_readings.pop(0)

        average_rssi = sum(rssi_readings) / len(rssi_readings)

        # Arrival detection - approximately 3 feet
# Arrival detection with cooldown
        if average_rssi >= ARRIVAL_RSSI:
            now = time.ticks_ms()

            if (not arrival_announced
                or time.ticks_diff(now, last_arrival_announcement) >= ARRIVAL_COOLDOWN):
                print("\nARRIVAL DISTANCE REACHED!")

                arrival_announced = True
                last_arrival_announcement = now
                publish_presence("home")
                
        # Proximity classification
        new_proximity = classify_proximity(average_rssi)

        if new_proximity != current_proximity:

            if current_proximity is None:
                print("PROXIMITY:", new_proximity)
            else:
                print("PROXIMITY CHANGED:", new_proximity)

            current_proximity = new_proximity

        print("Current RSSI:", rssi, "dBm")
        print("Average RSSI:", average_rssi, "dBm")
        print("Detection number:", detection_count)
        print("----------------------")

        last_rssi = rssi

# ======================================================================
# PHONE DEPARTURE DETECTION
# ======================================================================

    if phone_present and last_seen is not None:

        elapsed = time.ticks_diff(
            now, last_seen
        )

        if elapsed > PRESENCE_TIMEOUT:

            print("\nDEVICE IS GONE!")

            if arrival_announced:
                publish_presence("away")

            phone_present = False
            arrival_announced = False

            rssi_readings.clear()
            last_rssi = None
            current_proximity = None

            print("Phone presence reset.")

# ======================================================================
# MEMORY MAINTENANCE
# ======================================================================

    if time.ticks_diff(now, last_gc) >= GC_INTERVAL:

        gc.collect()
        last_gc = now

        print("Memory cleanup complete.")
        print("Free memory:", gc.mem_free())

