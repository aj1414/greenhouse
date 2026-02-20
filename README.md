# Greenhouse Monitor

A Python application to record temperature and humidity data from Govee H5103 BLE thermometer/hygrometer.

## Features

- Monitors Govee H5103 via Bluetooth Low Energy (BLE)
- Records temperature and humidity readings
- Stores data locally for analysis

## Requirements

- Python 3.8+
- Bluetooth adapter
- Govee H5103 thermometer/hygrometer

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python monitor.py
```

## Data Storage

Temperature and humidity readings are stored in `data/readings.csv`
