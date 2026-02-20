#!/usr/bin/env python3
"""
Simple BLE scanner to see all nearby devices with manufacturer data
"""
import asyncio
from bleak import BleakScanner

async def scan():
    print("Scanning for BLE devices for 10 seconds...")
    print("Looking for Govee H5103 thermometer...")
    print("-" * 80)

    def detection_callback(device, advertisement_data):
        name = device.name or "Unknown"
        print(f"\nDevice: {name}")
        print(f"Address: {device.address}")

        if advertisement_data.manufacturer_data:
            print("Manufacturer Data:")
            for company_id, data in advertisement_data.manufacturer_data.items():
                print(f"  Company ID: 0x{company_id:04x} ({company_id})")
                print(f"  Data: {data.hex()} ({len(data)} bytes)")

                # Govee uses company ID 0xEC88 (60552)
                if company_id == 60552 or company_id == 0xEC88:
                    print("  *** This looks like a GOVEE device! ***")

        if advertisement_data.service_data:
            print("Service Data:")
            for uuid, data in advertisement_data.service_data.items():
                print(f"  UUID: {uuid}")
                print(f"  Data: {data.hex()}")

        print("-" * 80)

    scanner = BleakScanner(detection_callback=detection_callback)
    await scanner.start()
    await asyncio.sleep(10.0)
    await scanner.stop()

    print("\nScan complete!")

if __name__ == "__main__":
    asyncio.run(scan())
