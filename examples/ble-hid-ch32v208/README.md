How to build PlatformIO based project
=====================================

1. [Install PlatformIO Core](https://docs.platformio.org/page/core.html)
2. Download [development platform with examples](https://github.com/Community-PIO-CH32V/platform-ch32v/archive/develop.zip)
3. Extract ZIP archive
4. Run these commands:

```shell
# Change directory to example
$ cd platform-ch32v/examples/ble-hid-ch32v208

# Build project
$ pio run

# Upload firmware
$ pio run --target upload

# Upload firmware for the specific environment
$ pio run -e genericCH32V208WBU6 --target upload

# Clean build files
$ pio run --target clean
```

Based on WCH's [CH32V20x EVT](https://github.com/openwch/ch32v20x/tree/b375bbb/EVT/EXAM/BLE) V2.5 (`HID_Keyboard`, `HAL` and `LIB`, BLE library `CH32V20x_BLE_LIB_V1.4`). PlatformIO-specific changes: `CONFIG.h` includes spelled `config.h` (the file's real name), `ch32v20x_it.h` moved to `include/` so the HAL in `lib/` gets `debug.h`, and `ble_task_scheduler.S` built as an object (`libArchive: false`) so its handlers replace the startup file's weak ones.
