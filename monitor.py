#!/usr/bin/env python3
"""
Greenhouse Monitor - Records temperature and humidity from Govee H5103 BLE sensor
"""
import asyncio
import csv
import logging
from datetime import datetime
from pathlib import Path

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from home_assistant_bluetooth import BluetoothServiceInfo
from govee_ble import GoveeBluetoothDeviceData

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Data directory
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
CSV_FILE = DATA_DIR / "readings.csv"


def init_csv():
    """Initialize CSV file with headers if it doesn't exist"""
    if not CSV_FILE.exists():
        with open(CSV_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'device_name', 'temperature_c', 'humidity_percent', 'battery_percent'])
        logger.info(f"Created CSV file: {CSV_FILE}")


def save_reading(device_name: str, temp: float, humidity: float, battery: int):
    """Save sensor reading to CSV"""
    timestamp = datetime.now().isoformat()

    with open(CSV_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp,
            device_name,
            temp,
            humidity,
            battery
        ])

    logger.info(f"Saved: {device_name} | Temp: {temp}°C | Humidity: {humidity}% | Battery: {battery}%")


async def scan_and_monitor():
    """Scan for Govee H5103 devices and monitor readings"""
    logger.info("Starting Govee H5103 monitor...")
    logger.info("Scanning for BLE devices...")

    govee_device = GoveeBluetoothDeviceData()
    seen_devices = {}
    SAVE_INTERVAL_SECONDS = 60  # Only save once per minute per device

    def detection_callback(device: BLEDevice, advertisement_data: AdvertisementData):
        """Called when a BLE advertisement is detected"""
        # Skip devices without manufacturer data
        if not advertisement_data.manufacturer_data:
            return

        try:
            # Create BluetoothServiceInfo object (what govee-ble expects)
            service_info = BluetoothServiceInfo(
                name=device.name or f"Unknown_{device.address}",
                address=device.address,
                rssi=advertisement_data.rssi,
                manufacturer_data=advertisement_data.manufacturer_data,
                service_data=advertisement_data.service_data,
                service_uuids=advertisement_data.service_uuids,
                source="local"
            )

            # Try to parse with govee-ble (it will return None if not a Govee device)
            sensor_data = govee_device.update(service_info)

            if sensor_data:
                # This is a Govee device! Log the detection
                device_name = device.name or f"Govee_{device.address}"

                # Debug: Show what we got
                logger.debug(f"Sensor data type: {type(sensor_data)}")
                logger.debug(f"Sensor data: {sensor_data}")

                # Extract from entity_values (this is where sensor-state-data puts the measurements)
                temp = None
                humidity = None
                battery = None

                if hasattr(sensor_data, 'entity_values') and sensor_data.entity_values:
                    entity_vals = sensor_data.entity_values
                    logger.debug(f"Entity values: {entity_vals}")

                    # Look for temperature, humidity, and battery in entity_values
                    for key, value in entity_vals.items():
                        key_lower = str(key).lower()
                        # Extract native_value from SensorValue objects
                        actual_value = value.native_value if hasattr(value, 'native_value') else value

                        if 'temperature' in key_lower:
                            temp = actual_value
                        elif 'humidity' in key_lower:
                            humidity = actual_value
                        elif 'battery' in key_lower:
                            battery = actual_value

                logger.debug(f"Extracted - Temp: {temp}, Humidity: {humidity}, Battery: {battery}")

                if temp is not None or humidity is not None:
                    # Check if enough time has passed since last save for this device
                    now = datetime.now()
                    last_save = seen_devices.get(device.address)

                    if last_save is None or (now - last_save).total_seconds() >= SAVE_INTERVAL_SECONDS:
                        logger.info(f"Saved: {device_name} | Temp: {temp}°C | Humidity: {humidity}% | Battery: {battery or 0}%")
                        save_reading(device_name, temp, humidity, battery or 0)
                        seen_devices[device.address] = now
                    else:
                        logger.debug(f"Skipping duplicate reading from {device_name} (last saved {(now - last_save).total_seconds():.0f}s ago)")
                else:
                    logger.debug(f"No temp/humidity data for {device_name}")

        except Exception as e:
            # Only log errors for potential Govee devices (Company ID 0xEC88 = 60552)
            for company_id in advertisement_data.manufacturer_data.keys():
                if company_id == 60552 or company_id == 0xEC88:
                    logger.error(f"Error processing Govee device {device.address}: {e}")

    # Start scanning
    scanner = BleakScanner(detection_callback=detection_callback)

    logger.info("Monitoring for Govee H5103 devices (Press Ctrl+C to stop)...")
    await scanner.start()

    try:
        # Keep scanning indefinitely
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("\nStopping monitor...")
    finally:
        await scanner.stop()


def main():
    """Main entry point"""
    init_csv()

    try:
        asyncio.run(scan_and_monitor())
    except KeyboardInterrupt:
        logger.info("Shutdown complete")


if __name__ == "__main__":
    main()
